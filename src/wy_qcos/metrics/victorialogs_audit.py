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

import asyncio
import logging
import time
from datetime import datetime

import httpx
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from wy_qcos.common.config import Config
from wy_qcos.metrics import get_metrics_collector


logger = logging.getLogger(__name__)


def build_logsql(window_seconds):
    """Build the QCOS low-level log aggregation query."""
    return (
        f'{{job="qcos"}} _time:{window_seconds}s '
        "level:in(DEBUG,TRACE,NOTSET) "
        "| stats by (tag, module, level) count() as debug_logs"
    )


def parse_stats_response(payload):
    """Convert a Prometheus-compatible vector response to log samples."""
    if not isinstance(payload, dict) or payload.get("status") != "success":
        raise ValueError("VictoriaLogs returned an unsuccessful response")

    data = payload.get("data")
    if not isinstance(data, dict) or data.get("resultType") != "vector":
        raise ValueError("VictoriaLogs returned a non-vector response")
    result = data.get("result")
    if not isinstance(result, list):
        raise ValueError("VictoriaLogs returned an invalid result list")

    samples = []
    for item in result:
        try:
            labels = item["metric"]
            count = float(item["value"][1])
            samples.append({
                "component": labels.get("tag") or "unknown",
                "logger": labels.get("module") or "unknown",
                "level": labels.get("level") or "unknown",
                "count": count,
            })
        except (KeyError, IndexError, TypeError, ValueError) as error:
            raise ValueError(
                "VictoriaLogs returned an invalid vector sample"
            ) from error
    return samples


class VictoriaLogsAuditScheduler:
    """Periodically export DEBUG-and-lower log counts from VictoriaLogs."""

    QUERY_PATH = "/select/logsql/stats_query"
    FAILURE_LOG_INTERVAL_SECONDS = 600
    WINDOW_OVERLAP_SECONDS = 60

    def __init__(
        self,
        base_url=None,
        interval_seconds=None,
        timeout_seconds=None,
    ) -> None:
        if base_url is None:
            base_url = Config.PROXY.VICTORIALOGS_BASE_URL
        if interval_seconds is None:
            interval_seconds = (
                Config.METRICS_SERVER.VICTORIALOGS_AUDIT_INTERVAL_SECONDS
            )
        if timeout_seconds is None:
            timeout_seconds = (
                Config.METRICS_SERVER.VICTORIALOGS_AUDIT_QUERY_TIMEOUT_SECONDS
            )

        self._base_url = base_url.strip().rstrip("/")
        self._interval = interval_seconds
        self._timeout = timeout_seconds
        self._scheduler = AsyncIOScheduler(daemon=True)
        self._client = None
        self._running = False
        self._last_successful_query = None
        self._last_query_succeeded = None
        self._last_failure_log = 0.0

    @property
    def enabled(self):
        """Return whether a VictoriaLogs endpoint is configured."""
        return bool(self._base_url)

    def _query_window_seconds(self, now):
        """Use an overlapping window and bounded catch-up after recovery."""
        normal_window = self._interval + self.WINDOW_OVERLAP_SECONDS
        if self._last_successful_query is None:
            return normal_window

        elapsed = max(0, now - self._last_successful_query)
        catch_up_window = elapsed + self.WINDOW_OVERLAP_SECONDS
        max_window = self._interval * 2
        return int(min(max(normal_window, catch_up_window), max_window))

    @staticmethod
    def _error_detail(error):
        """Return a diagnostic without leaking endpoint credentials."""
        if isinstance(error, httpx.HTTPStatusError):
            return f"HTTP {error.response.status_code}"
        if isinstance(error, ValueError):
            return str(error)
        return type(error).__name__

    def _log_query_failure(self, error, now):
        """Rate-limit repeated connection failure messages."""
        should_log = (
            self._last_query_succeeded is not False
            or now - self._last_failure_log
            >= self.FAILURE_LOG_INTERVAL_SECONDS
        )
        if should_log:
            logger.warning(
                "VictoriaLogs audit query failed: %s",
                self._error_detail(error),
            )
            self._last_failure_log = now
        self._last_query_succeeded = False

    async def update_metrics(self):
        """Query VictoriaLogs once and update only audit-related metrics."""
        metrics = get_metrics_collector().victorialogs_metrics
        started_at = time.time()
        try:
            if self._client is None:
                raise RuntimeError(
                    "VictoriaLogs audit client is not initialized"
                )
            window = self._query_window_seconds(started_at)
            response = await self._client.get(
                self.QUERY_PATH,
                params={"query": build_logsql(window)},
            )
            response.raise_for_status()
            samples = parse_stats_response(response.json())
        except asyncio.CancelledError:
            raise
        except Exception as error:
            metrics.update_failure(time.time() - started_at)
            self._log_query_failure(error, time.time())
            return

        metrics.update_success(
            samples,
            time.time() - started_at,
            started_at,
        )
        self._last_successful_query = started_at
        if self._last_query_succeeded is False:
            logger.info("VictoriaLogs audit query recovered")
        self._last_query_succeeded = True
        self._last_failure_log = 0.0

    async def _job(self):
        """Run one scheduled query without affecting other metric jobs."""
        if not self._running:
            return
        try:
            await self.update_metrics()
        except asyncio.CancelledError:
            logger.debug("VictoriaLogs audit query cancelled during shutdown")
        except Exception:
            logger.error("Unexpected VictoriaLogs audit error", exc_info=True)

    async def start(self):
        """Start the independent audit scheduler when explicitly configured."""
        metrics = get_metrics_collector().victorialogs_metrics
        metrics.set_enabled(self.enabled)
        if not self.enabled:
            logger.info(
                "VictoriaLogs log audit is disabled (no URL configured)"
            )
            return
        if self._running:
            logger.debug("VictoriaLogs audit scheduler is already running")
            return

        self._running = True
        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            timeout=httpx.Timeout(self._timeout),
            follow_redirects=False,
        )
        try:
            self._scheduler.start()
            self._scheduler.add_job(
                self._job,
                trigger="interval",
                seconds=self._interval,
                next_run_time=datetime.now(),
                coalesce=True,
                max_instances=1,
                id="victorialogs_log_audit",
                replace_existing=True,
            )
        except Exception:
            self._running = False
            await self._client.aclose()
            self._client = None
            raise

        logger.info(
            "Starting VictoriaLogs log audit scheduler (interval: %ss)",
            self._interval,
        )

    async def stop(self):
        """Stop scheduling and close the audit HTTP client."""
        self._running = False
        if self._scheduler.running:
            self._scheduler.shutdown(wait=True)
        if self._client is not None:
            await self._client.aclose()
            self._client = None
