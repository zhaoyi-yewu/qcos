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

import threading
import time

from prometheus_client import Gauge

from wy_qcos.common.constant import Constant


class ResourceMetrics:
    """Prometheus gauges for QCOS scheduling resources."""

    RESOURCE_DEVICE = "device"
    RESOURCE_WORK_POOL = "work_pool"
    RESOURCE_WORKER = "worker"
    RESOURCE_WORK_QUEUE = "work_queue"
    RESOURCE_TYPES = (
        RESOURCE_DEVICE,
        RESOURCE_WORK_POOL,
        RESOURCE_WORKER,
        RESOURCE_WORK_QUEUE,
    )

    def __init__(self) -> None:
        self.device_online = Gauge(
            Constant.DEVICE_ONLINE,
            "Device online status (1=online or busy, 0=otherwise)",
            ["device", "status", "enabled"],
        )
        self.device_job_count = Gauge(
            Constant.DEVICE_JOB_COUNT,
            "Job counts by device and count type",
            ["device", "status"],
        )
        self.work_pool_healthy = Gauge(
            Constant.WORK_POOL_HEALTHY,
            "Work pool health (1=healthy, 0=unhealthy, -1=unknown)",
            [
                "work_pool",
                "work_pool_type",
                "work_pool_infra_type",
                "status",
                "enabled",
            ],
        )
        self.work_pool_queue_count = Gauge(
            Constant.WORK_POOL_QUEUE_COUNT,
            "Number of work queues in a work pool",
            ["work_pool"],
        )
        self.worker_online = Gauge(
            Constant.WORKER_ONLINE,
            "Worker online status (1=online, 0=otherwise)",
            ["worker", "work_pool", "device", "status", "enabled"],
        )
        self.work_queue_healthy = Gauge(
            Constant.WORK_QUEUE_HEALTHY,
            "Work queue health (1=healthy, 0=unhealthy, -1=unknown)",
            ["work_pool", "work_queue", "status", "enabled"],
        )
        self.work_queue_late_runs = Gauge(
            Constant.WORK_QUEUE_LATE_RUNS,
            "Number of late flow runs in a work queue",
            ["work_pool", "work_queue"],
        )
        self.collection_success = Gauge(
            Constant.RESOURCE_METRICS_COLLECTION_SUCCESS,
            "Latest resource metrics collection result (1=success, 0=failure)",
            ["resource"],
        )
        self.last_success_timestamp = Gauge(
            Constant.RESOURCE_METRICS_LAST_SUCCESS_TIMESTAMP,
            "Unix timestamp of the last successful resource collection",
            ["resource"],
        )

        self._lock = threading.Lock()
        self._series_keys = {}
        for resource in self.RESOURCE_TYPES:
            self.collection_success.labels(resource=resource).set(0)
            self.last_success_timestamp.labels(resource=resource).set(0)

    @staticmethod
    def _enabled_label(enabled):
        return "true" if enabled is True else "false"

    def _replace_gauge(self, state_key, gauge, label_names, rows):
        """Replace labelled samples and remove series absent from rows."""
        current_keys = set()
        for label_values, value in rows:
            normalized = tuple(str(item) for item in label_values)
            current_keys.add(normalized)
            gauge.labels(*normalized).set(value)

        previous_keys = self._series_keys.get(state_key, set())
        for stale_key in previous_keys - current_keys:
            gauge.remove(*stale_key)
        self._series_keys[state_key] = current_keys

    def update_devices(self, devices):
        """Update device samples from plain snapshot dictionaries."""
        rows = []
        for device in devices:
            status = device.get("status") or "unknown"
            online = status in Constant.DEVICE_AVAILABILITY_STATUS_ONLINE_BUSY
            labels = (
                device["device"],
                status,
                self._enabled_label(device.get("enabled")),
            )
            rows.append((labels, int(online)))
        with self._lock:
            self._replace_gauge(
                "device_online",
                self.device_online,
                ("device", "status", "enabled"),
                rows,
            )

    def update_device_job_counts(self, devices):
        """Update queued and consecutive failed job counts by device."""
        rows = []
        count_types = (
            Constant.JOB_METRICS_FIELD_QUEUED,
            Constant.JOB_METRICS_FIELD_CONSECUTIVE_FAILED,
        )
        for device in devices:
            device_name = device["device"]
            for count_type in count_types:
                rows.append((
                    (device_name, count_type),
                    device.get(count_type, 0),
                ))
        with self._lock:
            self._replace_gauge(
                "device_job_count",
                self.device_job_count,
                ("device", "status"),
                rows,
            )

    def update_work_pools(self, work_pools):
        """Update work pool and nested work queue samples."""
        pool_rows = []
        pool_queue_rows = []
        queue_rows = []
        late_run_rows = []
        for pool in work_pools:
            pool_name = pool["work_pool_name"]
            enabled = pool.get("enable") is True
            status = pool.get("status") or "unknown"
            if pool.get("healthy") is None and enabled:
                healthy = -1
            else:
                healthy = int(
                    pool.get("healthy") is True
                    and enabled
                    and status == "ready"
                )
            pool_labels = (
                pool_name,
                pool.get("work_pool_type") or "unknown",
                pool.get("work_pool_infra_type") or "unknown",
                status,
                self._enabled_label(enabled),
            )
            pool_rows.append((pool_labels, healthy))

            queues = pool.get("queues") or []
            pool_queue_rows.append(((pool_name,), len(queues)))
            for queue in queues:
                queue_enabled = queue.get("enable") is True
                queue_status = queue.get("status") or "unknown"
                if queue.get("healthy") is None and queue_enabled:
                    queue_healthy = -1
                else:
                    queue_healthy = int(
                        queue.get("healthy") is True
                        and queue_enabled
                        and queue_status == "ready"
                    )
                queue_name = queue["queue_name"]
                queue_labels = (
                    pool_name,
                    queue_name,
                    queue_status,
                    self._enabled_label(queue_enabled),
                )
                queue_rows.append((queue_labels, queue_healthy))
                if queue.get("late_runs_count") is not None:
                    late_run_rows.append((
                        (pool_name, queue_name),
                        queue["late_runs_count"],
                    ))

        with self._lock:
            self._replace_gauge(
                "work_pool_healthy",
                self.work_pool_healthy,
                (
                    "work_pool",
                    "work_pool_type",
                    "work_pool_infra_type",
                    "status",
                    "enabled",
                ),
                pool_rows,
            )
            self._replace_gauge(
                "work_pool_queue_count",
                self.work_pool_queue_count,
                ("work_pool",),
                pool_queue_rows,
            )
            self._replace_gauge(
                "work_queue_healthy",
                self.work_queue_healthy,
                ("work_pool", "work_queue", "status", "enabled"),
                queue_rows,
            )
            self._replace_gauge(
                "work_queue_late_runs",
                self.work_queue_late_runs,
                ("work_pool", "work_queue"),
                late_run_rows,
            )

    def update_workers(self, workers, devices=(), work_pools=()):
        """Update worker samples with their expected-to-run state."""
        device_enabled = {
            device["device"]: device.get("enabled") is True
            for device in devices
        }
        pool_enabled = {
            pool["work_pool_name"]: pool.get("enable") is True
            for pool in work_pools
        }
        rows = []
        for worker in workers:
            status = worker.get("worker_status") or "unknown"
            work_pool = worker["work_pool"]
            device_name = worker.get("device_name") or ""
            enabled = device_enabled.get(
                device_name, True
            ) and pool_enabled.get(work_pool, True)
            labels = (
                worker.get("worker_name") or "",
                work_pool,
                device_name,
                status,
                self._enabled_label(enabled),
            )
            rows.append((labels, int(status == "online")))
        with self._lock:
            self._replace_gauge(
                "worker_online",
                self.worker_online,
                ("worker", "work_pool", "device", "status", "enabled"),
                rows,
            )

    def update_collection_status(self, resource, success, timestamp=None):
        """Record collection health without changing resource samples."""
        if resource not in self.RESOURCE_TYPES:
            raise ValueError(f"Unknown metrics resource: {resource}")
        with self._lock:
            self.collection_success.labels(resource=resource).set(int(success))
            if success:
                value = time.time() if timestamp is None else timestamp
                self.last_success_timestamp.labels(resource=resource).set(
                    value
                )

    def clear(self, resource):
        """Remove resource samples after a failed source query."""
        with self._lock:
            if resource == self.RESOURCE_DEVICE:
                self._replace_gauge(
                    "device_online",
                    self.device_online,
                    ("device", "status", "enabled"),
                    [],
                )
                self._replace_gauge(
                    "device_job_count",
                    self.device_job_count,
                    ("device", "status"),
                    [],
                )
            elif resource == self.RESOURCE_WORKER:
                self._replace_gauge(
                    "worker_online",
                    self.worker_online,
                    ("worker", "work_pool", "device", "status", "enabled"),
                    [],
                )
            elif resource in (
                self.RESOURCE_WORK_POOL,
                self.RESOURCE_WORK_QUEUE,
            ):
                self._replace_gauge(
                    "work_pool_healthy",
                    self.work_pool_healthy,
                    (
                        "work_pool",
                        "work_pool_type",
                        "work_pool_infra_type",
                        "status",
                        "enabled",
                    ),
                    [],
                )
                self._replace_gauge(
                    "work_pool_queue_count",
                    self.work_pool_queue_count,
                    ("work_pool",),
                    [],
                )
                self._replace_gauge(
                    "work_queue_healthy",
                    self.work_queue_healthy,
                    ("work_pool", "work_queue", "status", "enabled"),
                    [],
                )
                self._replace_gauge(
                    "work_queue_late_runs",
                    self.work_queue_late_runs,
                    ("work_pool", "work_queue"),
                    [],
                )
            else:
                raise ValueError(f"Unknown metrics resource: {resource}")
