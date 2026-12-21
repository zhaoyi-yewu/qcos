#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ----------------------------------------------------------------------
# Copyright© 2024-2026 China Mobile (SuZhou) Software Technology Co.,Ltd.
#
# qcos is licensed under Mulan PSL v2.
# You can use this software according to the terms and conditions
# of the Mulan PSL v2.
# You can obtain a copy of Mulan PSL v2 at:
#         http://license.coscl.org.cn/MulanPSL2
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS,
#     WITHOUT WARRANTIES OF ANY KIND,
# EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
# MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
# See the Mulan PSL v2 for more details.
# ----------------------------------------------------------------------

import bisect
import logging
import threading
from datetime import (
    datetime,
    timedelta,
)

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

from wy_qcos.common.constant import Constant
from wy_qcos.metrics.resource_metrics import ResourceMetrics
from wy_qcos.metrics.victorialogs_metrics import VictoriaLogsMetrics

logger = logging.getLogger(__name__)


class JobMetrics:
    """for job_metrics management."""

    class JobMetricsData:
        """job metrics data."""

        __slots__ = (
            "total",
            "completed",
            "failed",
            "consecutive_failed",
            "running",
            "queued",
            "cancelling",
            "cancelled",
            "deleting",
            "deleted",
            "unknown",
            "submitted_job_rate_min",
            "completed_job_rate_min",
        )

        def __init__(
            self,
            total: int = 0,
            completed: int = 0,
            failed: int = 0,
            consecutive_failed: int = 0,
            running: int = 0,
            queued: int = 0,
            cancelling: int = 0,
            cancelled: int = 0,
            deleting: int = 0,
            deleted: int = 0,
            unknown: int = 0,
            submitted_job_rate_min: float = 0.0,
            completed_job_rate_min: float = 0.0,
        ):
            self.total = total
            self.completed = completed
            self.failed = failed
            self.consecutive_failed = consecutive_failed
            self.running = running
            self.queued = queued
            self.cancelling = cancelling
            self.cancelled = cancelled
            self.deleting = deleting
            self.deleted = deleted
            self.unknown = unknown
            self.submitted_job_rate_min = submitted_job_rate_min
            self.completed_job_rate_min = completed_job_rate_min

        def __repr__(self):
            return (
                f"JobMetricsData(total={self.total}, "
                f"completed={self.completed}, "
                f"failed={self.failed}, "
                f"consecutive_failed={self.consecutive_failed}, "
                f"running={self.running}, "
                f"queued={self.queued}, "
                f"cancelled={self.cancelled}, "
                f"deleting={self.deleting}, "
                f"deleted={self.deleted}, "
                f"unknown={self.unknown}, "
                f"submitted_job_rate_min={self.submitted_job_rate_min}, "
                f"completed_job_rate_min={self.completed_job_rate_min})"
            )

    def __init__(self) -> None:
        # Prometheus gauge with status label for job metrics

        self.job_gauge = Gauge(
            Constant.JOB_METRICS_PROMETHEUS_NAME,
            "Total number of jobs by status",
            ["status"],
        )

        # Lock to ensure atomicity of update operations
        self._lock = threading.Lock()

        # Internal tracking of current values for quick access
        self._current_values = self.JobMetricsData()

    def update(self, data: JobMetricsData):
        """Update Prometheus metrics by status."""
        with self._lock:
            self._current_values = data

            self.job_gauge.labels(
                status=Constant.JOB_METRICS_FIELD_COMPLETED
            ).set(data.completed)
            self.job_gauge.labels(
                status=Constant.JOB_METRICS_FIELD_FAILED
            ).set(data.failed)
            self.job_gauge.labels(
                status=Constant.JOB_METRICS_FIELD_CONSECUTIVE_FAILED
            ).set(data.consecutive_failed)
            self.job_gauge.labels(
                status=Constant.JOB_METRICS_FIELD_RUNNING
            ).set(data.running)
            self.job_gauge.labels(
                status=Constant.JOB_METRICS_FIELD_QUEUED
            ).set(data.queued)
            self.job_gauge.labels(
                status=Constant.JOB_METRICS_FIELD_CANCELLING
            ).set(data.cancelling)
            self.job_gauge.labels(
                status=Constant.JOB_METRICS_FIELD_CANCELLED
            ).set(data.cancelled)
            self.job_gauge.labels(
                status=Constant.JOB_METRICS_FIELD_DELETING
            ).set(data.deleting)
            self.job_gauge.labels(
                status=Constant.JOB_METRICS_FIELD_DELETED
            ).set(data.deleted)
            self.job_gauge.labels(
                status=Constant.JOB_METRICS_FIELD_UNKNOWN
            ).set(data.unknown)
            self.job_gauge.labels(status=Constant.JOB_METRICS_FIELD_TOTAL).set(
                data.total
            )
            self.job_gauge.labels(
                status=Constant.JOB_METRICS_FIELD_SUBMITTED_JOB_RATE_MIN
            ).set(data.submitted_job_rate_min)
            self.job_gauge.labels(
                status=Constant.JOB_METRICS_FIELD_COMPLETED_JOB_RATE_MIN
            ).set(data.completed_job_rate_min)

        logger.debug(f"Job metrics updated: {data}")

    def get_values(self) -> JobMetricsData:
        """Get current values of all job metrics.

        This method returns the internally tracked values, which is faster
        than collecting from Prometheus metrics.

        Returns:
            JobMetricsData object with current metric values
        """
        with self._lock:
            return self._current_values


class SystemHealthMetrics:
    """System health metrics."""

    class SystemHealthMetricsData:
        """System health metrics data."""

        __slots__ = (
            "overall_healthy",
            "heartbeat_timestamp",
            "worker_healthy",
            "prefect_healthy",
            "fastapi_healthy",
            "redis_healthy",
        )

        def __init__(
            self,
            heartbeat_timestamp: int = 0,
            worker_healthy: bool = False,
            prefect_healthy: bool = False,
            fastapi_healthy: bool = False,
            redis_healthy: bool = False,
        ) -> None:
            self.heartbeat_timestamp = heartbeat_timestamp or 0
            self.worker_healthy = worker_healthy
            self.prefect_healthy = prefect_healthy
            self.fastapi_healthy = fastapi_healthy
            self.redis_healthy = redis_healthy
            self.overall_healthy = all([
                self.worker_healthy,
                self.prefect_healthy,
                self.fastapi_healthy,
                self.redis_healthy,
            ])

        def __repr__(self):
            return (
                f"SystemHealthMetricsData( "
                f"heartbeat_timestamp={self.heartbeat_timestamp}, "
                f"worker_healthy={self.worker_healthy}, "
                f"prefect_healthy={self.prefect_healthy}, "
                f"fastapi_healthy={self.fastapi_healthy},  "
                f"redis_healthy={self.redis_healthy})"
            )

    def __init__(self) -> None:
        self.system_healthy = Gauge(
            Constant.SYSTEM_HEALTHY,
            "System healthy status (1=online, 0=offline)",
        )
        self.heartbeat_timestamp_gauge = Gauge(
            Constant.HEARTBEAT_TIMESTAMP,
            "System heartbeat timestamp (Unix timestamp)",
        )
        self.component_health_gauge = Gauge(
            Constant.COMPONENT_STATUS,
            "Component health status (1=healthy, 0=unhealthy)",
            ["component"],
        )

        # Lock to ensure atomicity of update operations
        self._lock = threading.Lock()

        self._current_values = self.SystemHealthMetricsData()

    def update(self, data: SystemHealthMetricsData):
        """Update system health metrics.

        Args:
            data: SystemHealthMetricsData object with system health status
        """
        with self._lock:
            self._current_values = data
            self.system_healthy.set(1 if data.overall_healthy else 0)
            self.heartbeat_timestamp_gauge.set(data.heartbeat_timestamp)

            # Update component metrics
            self.component_health_gauge.labels(
                component=Constant.COMPONENT_NAME_WORKER
            ).set(1 if data.worker_healthy else 0)
            self.component_health_gauge.labels(
                component=Constant.COMPONENT_NAME_PREFECT
            ).set(1 if data.prefect_healthy else 0)
            self.component_health_gauge.labels(
                component=Constant.COMPONENT_NAME_FASTAPI
            ).set(1 if data.fastapi_healthy else 0)
            self.component_health_gauge.labels(
                component=Constant.COMPONENT_NAME_REDIS
            ).set(1 if data.redis_healthy else 0)

        logger.debug(f"System health metrics updated: {data}")

    def get_values(self) -> SystemHealthMetricsData:
        """Get current system health status.

        This method returns the internally tracked values, which is faster
        than collecting from Prometheus metrics.

        Returns:
            SystemHealthMetricsData object with current health status
        """
        with self._lock:
            return self._current_values


class SystemStatsMetrics:
    """System stats metrics (process + host CPU/memory/disk).

    Exposes ``qcos_system_*`` Prometheus gauges so the WebUI monitor
    center and Grafana dashboards can render CPU/memory/disk usage
    trends over time. Values are refreshed by a periodic task in
    ``metrics_task``.
    """

    class SystemStatsData:
        """System stats data."""

        __slots__ = (
            "rss_mb",
            "vms_mb",
            "thread_count",
            "num_objects",
            "cpu_percent",
            "cpu_count",
            "host_cpu_percent",
            "mem_total_mb",
            "mem_percent",
            "disk_total_mb",
            "disk_free_mb",
            "disk_percent",
        )

        def __init__(
            self,
            rss_mb: float = 0.0,
            vms_mb: float = 0.0,
            thread_count: int = 0,
            num_objects: int = 0,
            cpu_percent: float = 0.0,
            cpu_count: int = 0,
            host_cpu_percent: float = 0.0,
            mem_total_mb: float = 0.0,
            mem_percent: float = 0.0,
            disk_total_mb: float = 0.0,
            disk_free_mb: float = 0.0,
            disk_percent: float = 0.0,
        ):
            self.rss_mb = rss_mb
            self.vms_mb = vms_mb
            self.thread_count = thread_count
            self.num_objects = num_objects
            self.cpu_percent = cpu_percent
            self.cpu_count = cpu_count
            self.host_cpu_percent = host_cpu_percent
            self.mem_total_mb = mem_total_mb
            self.mem_percent = mem_percent
            self.disk_total_mb = disk_total_mb
            self.disk_free_mb = disk_free_mb
            self.disk_percent = disk_percent

    def __init__(self) -> None:
        # Process-level gauges
        self.rss_mb_gauge = Gauge(
            Constant.SYSTEM_STATS_RSS_MB,
            "API server process resident set size in MB",
        )
        self.vms_mb_gauge = Gauge(
            Constant.SYSTEM_STATS_VMS_MB,
            "API server process virtual memory size in MB",
        )
        self.thread_count_gauge = Gauge(
            Constant.SYSTEM_STATS_THREAD_COUNT,
            "Number of threads in the API server process",
        )
        self.num_objects_gauge = Gauge(
            Constant.SYSTEM_STATS_NUM_OBJECTS,
            "Number of gc tracked objects in the API server process",
        )
        self.cpu_percent_gauge = Gauge(
            Constant.SYSTEM_STATS_CPU_PERCENT,
            "CPU usage percentage of the API server process",
        )

        # Host-level gauges
        self.host_cpu_percent_gauge = Gauge(
            Constant.SYSTEM_STATS_HOST_CPU_PERCENT,
            "Host CPU usage percentage (0-100)",
        )
        self.cpu_count_gauge = Gauge(
            Constant.SYSTEM_STATS_CPU_COUNT,
            "Total number of logical CPUs on the host",
        )
        self.mem_total_mb_gauge = Gauge(
            Constant.SYSTEM_STATS_MEM_TOTAL_MB,
            "Total physical memory of the host in MB",
        )
        self.mem_percent_gauge = Gauge(
            Constant.SYSTEM_STATS_MEM_PERCENT,
            "Host memory usage percentage (0-100)",
        )
        self.disk_total_mb_gauge = Gauge(
            Constant.SYSTEM_STATS_DISK_TOTAL_MB,
            "Total disk space of the working partition in MB",
        )
        self.disk_free_mb_gauge = Gauge(
            Constant.SYSTEM_STATS_DISK_FREE_MB,
            "Free disk space of the working partition in MB",
        )
        self.disk_percent_gauge = Gauge(
            Constant.SYSTEM_STATS_DISK_PERCENT,
            "Disk usage percentage of the working partition (0-100)",
        )

        self._lock = threading.Lock()
        self._current_values = self.SystemStatsData()

    def update(self, data: SystemStatsData):
        """Update system stats metrics.

        Args:
            data: SystemStatsData object
        """
        with self._lock:
            self._current_values = data
            self.rss_mb_gauge.set(data.rss_mb)
            self.vms_mb_gauge.set(data.vms_mb)
            self.thread_count_gauge.set(data.thread_count)
            self.num_objects_gauge.set(data.num_objects)
            self.cpu_percent_gauge.set(data.cpu_percent)
            self.host_cpu_percent_gauge.set(data.host_cpu_percent)
            self.cpu_count_gauge.set(data.cpu_count)
            self.mem_total_mb_gauge.set(data.mem_total_mb)
            self.mem_percent_gauge.set(data.mem_percent)
            self.disk_total_mb_gauge.set(data.disk_total_mb)
            self.disk_free_mb_gauge.set(data.disk_free_mb)
            self.disk_percent_gauge.set(data.disk_percent)

        logger.debug(f"System stats metrics updated: rss={data.rss_mb}MB")

    def get_values(self) -> SystemStatsData:
        """Get current system stats values.

        Returns:
            SystemStatsData object
        """
        with self._lock:
            return self._current_values


class APIMetrics:
    """API metrics."""

    class APIMetricsData:
        """API metrics data."""

        __slots__ = (
            "module",
            "method",
            "endpoint",
            "status_code",
            "duration",
        )

        def __init__(
            self,
            module: str,
            method: str,
            endpoint: str,
            status_code: int,
            duration: float,
        ) -> None:
            self.module = module
            self.method = method
            self.endpoint = endpoint
            self.status_code = status_code
            self.duration = duration

    def __init__(self) -> None:
        self.api_requests_total = Counter(
            Constant.API_METRICS_REQUESTS_TOTAL,
            "Total API requests",
            ["module", "method", "endpoint", "status_code"],
        )
        self.api_requests_in_progress = Gauge(
            Constant.API_METRICS_REQUESTS_IN_PROGRESS,
            "API requests currently being processed",
        )
        self.api_request_duration = Histogram(
            Constant.API_METRICS_REQUESTS_DURATION,
            "API request duration in seconds",
            ["module", "method", "endpoint"],
            buckets=(
                0.001,
                0.005,
                0.01,
                0.025,
                0.05,
                0.1,
                0.25,
                0.5,
                1.0,
                2.5,
                5.0,
                10.0,
            ),
        )

        # Time-windowed API statistics
        self._api_stats_lock = threading.Lock()
        self._api_request_timestamps: list[datetime] = []

        # Internal tracking for quick access to total requests
        self._total_requests_count = 0
        # Prometheus gauge for API request stats by time window
        self.api_request_gauge = Gauge(
            Constant.API_METRICS_REQUEST_STATS,
            "API request statistics by time window",
            ["type"],
        )

    def record_api_request(self, data: APIMetricsData):
        """Record an API request.

        Args:
            data (APIMetricsData): API request data
            {
                module: Module name
                method: HTTP method
                endpoint: API endpoint
                status_code: HTTP status code
                duration: Request duration in seconds
            }
        """
        self.api_requests_total.labels(
            module=data.module,
            method=data.method,
            endpoint=data.endpoint,
            status_code=data.status_code,
        ).inc()

        self.api_request_duration.labels(
            module=data.module, method=data.method, endpoint=data.endpoint
        ).observe(data.duration)

        # Record timestamp for time-windowed statistics
        with self._api_stats_lock:
            self._total_requests_count += 1
            current_time = datetime.now()
            self._api_request_timestamps.append(current_time)

            # Clean up old timestamps (keep last 24 hours)
            cutoff = current_time - timedelta(hours=24)
            idx = bisect.bisect_left(self._api_request_timestamps, cutoff)
            self._api_request_timestamps = self._api_request_timestamps[idx:]

            # Update Prometheus gauge for time-windowed stats
            one_hour_ago = current_time - timedelta(hours=1)
            one_day_ago = current_time - timedelta(hours=24)
            idx_hour = bisect.bisect_right(
                self._api_request_timestamps, one_hour_ago
            )
            idx_day = bisect.bisect_right(
                self._api_request_timestamps, one_day_ago
            )
            last_hour_count = len(self._api_request_timestamps) - idx_hour
            last_day_count = len(self._api_request_timestamps) - idx_day
            self.api_request_gauge.labels(type="total_requests").set(
                self._total_requests_count
            )
            self.api_request_gauge.labels(type="last_hour_requests").set(
                last_hour_count
            )
            self.api_request_gauge.labels(type="last_day_requests").set(
                last_day_count
            )

    def increment_api_requests_in_progress(self):
        """Increment the counter of in-progress API requests."""
        self.api_requests_in_progress.inc()

    def decrement_api_requests_in_progress(self):
        """Decrement the counter of in-progress API requests."""
        self.api_requests_in_progress.dec()

    def get_api_stats(self) -> dict[str, int]:
        """Get API statistics for different time windows.

        Returns:
            Dictionary containing:
            - total_requests: Total API requests
            - last_hour_requests: Requests in the last hour
            - last_day_requests: Requests in the last day
        """
        now = datetime.now()
        one_hour_ago = now - timedelta(hours=1)
        one_day_ago = now - timedelta(hours=24)

        with self._api_stats_lock:
            idx_hour = bisect.bisect_right(
                self._api_request_timestamps, one_hour_ago
            )
            idx_day = bisect.bisect_right(
                self._api_request_timestamps, one_day_ago
            )

            last_hour_count = len(self._api_request_timestamps) - idx_hour
            last_day_count = len(self._api_request_timestamps) - idx_day
            total_requests = self._total_requests_count

            # Refresh Prometheus gauge so /metrics is always up-to-date
            self.api_request_gauge.labels(type="total_requests").set(
                total_requests
            )
            self.api_request_gauge.labels(type="last_hour_requests").set(
                last_hour_count
            )
            self.api_request_gauge.labels(type="last_day_requests").set(
                last_day_count
            )

        return {
            "total_requests": total_requests,
            "last_hour_requests": last_hour_count,
            "last_day_requests": last_day_count,
        }


class MetricsCollector:
    """Singleton class for collecting and exposing Prometheus metrics."""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self._initialized = True

        # Global lock for thread-safe operations across all metrics
        self._global_lock = threading.Lock()

        # job metrics
        self.job_metrics = JobMetrics()

        # API access metrics
        self.api_metrics = APIMetrics()

        # System health metrics
        self.system_health_metrics = SystemHealthMetrics()

        # System stats metrics (process + host CPU/memory/disk)
        self.system_stats_metrics = SystemStatsMetrics()

        # Device and Prefect scheduling resource metrics
        self.resource_metrics = ResourceMetrics()

        # VictoriaLogs low-level log audit metrics
        self.victorialogs_metrics = VictoriaLogsMetrics()

        logger.info("MetricsCollector initialized")

    def update_job_metrics(self, data: JobMetrics.JobMetricsData):
        """Update job-related metrics.

        Args:
            data: JobMetrics.JobMetricsData
        """
        self.job_metrics.update(data)

    def record_api_request(self, data: APIMetrics.APIMetricsData):
        """Record an API request.

        Args:
            data: APIMetrics.APIMetricsData
            {
                module: Module name
                method: HTTP method
                endpoint: API endpoint
                status_code: HTTP status code
                duration: Request duration in seconds
            }
        """
        self.api_metrics.record_api_request(data)
        logger.debug(
            f"API request recorded: {data.method} \
             {data.endpoint} {data.status_code} {data.duration:.3f}s"
        )

    def record_api_requests_in_progress(self, is_increment: bool):
        """Record the counter of in-progress API requests."""
        with self._global_lock:
            if is_increment:
                self.api_metrics.increment_api_requests_in_progress()
            else:
                self.api_metrics.decrement_api_requests_in_progress()

    def update_system_health(
        self, data: SystemHealthMetrics.SystemHealthMetricsData
    ):
        """Update system health metrics.

        Args:
            data: SystemHealthMetrics.SystemHealthMetricsData
            {
                heartbeat_timestamp: Timestamp of the last heartbeat
                workers_healthy: Whether all workers are healthy
                prefect_healthy: Whether Prefect is healthy
                fastapi_healthy: Whether FastAPI is healthy
                redis_healthy: Whether Redis is healthy
            }

        """
        self.system_health_metrics.update(data)

    def get_system_health_status(
        self,
    ) -> SystemHealthMetrics.SystemHealthMetricsData:
        """Get system health status.

        Returns:
            System health status
        """
        return self.system_health_metrics.get_values()

    def update_system_stats(self, data: "SystemStatsMetrics.SystemStatsData"):
        """Update system stats metrics.

        Args:
            data: SystemStatsMetrics.SystemStatsData
        """
        self.system_stats_metrics.update(data)

    def get_system_stats(self) -> "SystemStatsMetrics.SystemStatsData":
        """Get current system stats values.

        Returns:
            SystemStatsMetrics.SystemStatsData
        """
        return self.system_stats_metrics.get_values()

    def get_metrics(self) -> bytes:
        """Generate Prometheus metrics output.

        Returns:
            Prometheus metrics in text format
        """
        with self._global_lock:
            # Refresh API request gauge so /metrics is always current
            self.api_metrics.get_api_stats()
            return generate_latest()

    def get_content_type(self) -> str:
        """Get the content type for Prometheus metrics.

        Returns:
            Content type string
        """
        return CONTENT_TYPE_LATEST
