#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ----------------------------------------------------------------------
# Copyright© 2024-2026 China Mobile (SuZhou) Software Technology Co.,Ltd.
#
# qcos is licensed under Mulan PSL v2.
# You can use this software according to the terms and conditions
# of the Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
#         http://license.coscl.org.cn/MulanPSL2
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS,
#     WITHOUT WARRANTIES OF ANY KIND,
# EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
# MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
# See the Mulan PSL v2 for more details.
# ----------------------------------------------------------------------


import logging
import asyncio
from contextlib import asynccontextmanager
from typing import Protocol

import fastapi_jsonrpc as jsonrpc
import httpx

from wy_qcos.common.config import Config
from wy_qcos.metrics import init_metrics_collector
from wy_qcos.metrics.metrics_server import MetricsServer
from wy_qcos.metrics.metrics_scheduler import MetricsScheduler
from wy_qcos.metrics.metrics_task import set_app, init_metrics
from wy_qcos.metrics.victorialogs_audit import VictoriaLogsAuditScheduler
from wy_qcos.metrics.device_availability_collector import (
    DeviceAvailabilityCollector,
)
from wy_qcos.metrics.device_availability_scheduler import (
    DeviceAvailabilityScheduler,
)
from wy_qcos.metrics.device_availability_task import (
    set_app as set_availability_app,
)
from wy_qcos.api.posiq.routes_jsonrpc.device import set_availability_collector
from wy_qcos.task_manager.gc_cleaner import GcCleaner
from wy_qcos.task_manager.job_cleaner import JobCleaner

logger = logging.getLogger(__name__)


class StoppableService(Protocol):
    """Protocol for services that can be started and stopped."""

    async def start(self) -> None:
        """Start the service."""
        ...

    async def stop(self) -> None:
        """Stop the service gracefully."""
        ...


class BackgroundServiceManager:
    """Manages the lifecycle of background services."""

    def __init__(self) -> None:
        """Initialize the service manager."""
        self._services: list[StoppableService] = []
        self._tasks: list[asyncio.Task] = []

    def add_service(self, service: StoppableService) -> None:
        """Add a background service to the manager.

        Args:
            service: A service object with start() and stop() methods.
        """
        self._services.append(service)

    async def start_all(self) -> None:
        """Start all registered background services."""
        if not self._services:
            return

        logger.info(f"Starting {len(self._services)} background service(s)...")

        for service in self._services:
            task = asyncio.create_task(service.start())
            self._tasks.append(task)

        logger.info("All background services started")

    async def stop_all(self) -> None:
        """Stop all background services gracefully."""
        if not self._services:
            return

        logger.info(f"Stopping {len(self._services)} background service(s)...")

        # Call stop() on all services
        stop_coroutines = [service.stop() for service in self._services]
        await asyncio.gather(*stop_coroutines, return_exceptions=True)

        # Wait for all tasks to complete
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)

        logger.info("All background services stopped")


@asynccontextmanager
async def app_lifespan(app: jsonrpc.API):
    """FastAPI lifespan manager for background services.

    Args:
        app: FastAPI application instance

    Yields:
        None
    """
    # Pass app instance to metrics_task for accessing app.state._db_engine
    set_app(app)
    # Pass app instance to device_availability_task as well
    set_availability_app(app)

    # Initialize the MetricsCollector singleton explicitly. Importing
    # wy_qcos.metrics no longer creates it at import time, so the
    # collector must be initialized here before any middleware /
    # background task records metrics.
    init_metrics_collector()

    # Initialize metrics module (verify app and db engine available)
    init_metrics()

    manager = BackgroundServiceManager()

    # Register metrics schedule
    metrics_schedule = MetricsScheduler()
    manager.add_service(metrics_schedule)

    # Register the independent VictoriaLogs log audit schedule
    victorialogs_audit = VictoriaLogsAuditScheduler()
    manager.add_service(victorialogs_audit)

    # Register metrics server
    metrics_server = MetricsServer()
    manager.add_service(metrics_server)

    # Register device availability collector (Redis subscription thread)
    # and the hourly aggregation scheduler.
    availability_collector = DeviceAvailabilityCollector()
    availability_collector.configure(Config.REDIS.REDIS_URL)
    availability_collector.start()
    # expose the collector to the device routes so get-device can
    # return the current-hour real-time availability rate
    set_availability_collector(availability_collector)
    availability_schedule = DeviceAvailabilityScheduler()
    manager.add_service(availability_schedule)

    # Register job cleaner
    job_cleaner = JobCleaner(
        app_db_engine=app.state._db_engine,
        task_manager=app.state._task_manager,
    )
    manager.add_service(job_cleaner)

    # Register periodic GC cleaner (gc.collect + malloc_trim)
    gc_cleaner = GcCleaner()
    manager.add_service(gc_cleaner)

    # Start all background services
    await manager.start_all()

    # Initialize MCP server lifespan (MCP 2.x requires task group
    # init). Skip when the MCP endpoint is disabled via config.
    mcp_lifespan_ctx = None

    if Config.is_ai_mcp_server_enabled():
        try:
            from wy_qcos.api.mcp.mcp_server import init_mcp_lifespan

            mcp_lifespan_ctx = await init_mcp_lifespan()
        except Exception as e:
            logger.warning(f"Failed to initialize MCP server: {e}")
    else:
        logger.info(
            "MCP server lifespan skipped "
            "([AI].ENABLED or [AI.MCP_SERVER].ENABLED is false)"
        )

    # Shared httpx.AsyncClient used by reverse-proxy sub-apps mounted
    # under /v1/proxy/<service>. Storing on app.state avoids creating
    # a new connection pool per request. Closed in the finally block.
    app.state.http_client = httpx.AsyncClient(
        timeout=httpx.Timeout(connect=5.0, read=60.0, write=30.0, pool=5.0),
        follow_redirects=False,
    )

    try:
        yield
    finally:
        # Cleanup MCP server lifespan
        from wy_qcos.api.mcp.mcp_server import cleanup_mcp_lifespan

        await cleanup_mcp_lifespan(mcp_lifespan_ctx)
        # Close shared HTTP client used by reverse-proxy sub-apps
        http_client = getattr(app.state, "http_client", None)
        if http_client is not None:
            try:
                await http_client.aclose()
            except Exception as e:
                logger.warning(f"Error closing shared http_client: {e}")
            app.state.http_client = None
        # Stop all background services
        await manager.stop_all()
