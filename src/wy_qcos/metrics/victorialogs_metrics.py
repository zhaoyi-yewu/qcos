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

from prometheus_client import Gauge, REGISTRY

from wy_qcos.common.constant import Constant


class VictoriaLogsMetrics:
    """Prometheus metrics for VictoriaLogs low-level log auditing."""

    def __init__(self, registry=None) -> None:
        if registry is None:
            registry = REGISTRY

        self.low_level_logs = Gauge(
            Constant.VICTORIALOGS_LOW_LEVEL_LOGS,
            "Low-level log records in the latest VictoriaLogs query window",
            ["component", "logger", "level"],
            registry=registry,
        )
        self.audit_enabled = Gauge(
            Constant.VICTORIALOGS_AUDIT_ENABLED,
            "VictoriaLogs log audit configuration (1=enabled, 0=disabled)",
            registry=registry,
        )
        self.query_success = Gauge(
            Constant.VICTORIALOGS_QUERY_SUCCESS,
            "Latest VictoriaLogs audit query result (1=success, 0=failure)",
            registry=registry,
        )
        self.last_success_timestamp = Gauge(
            Constant.VICTORIALOGS_LAST_SUCCESS_TIMESTAMP,
            "Unix timestamp of the last successful VictoriaLogs audit query",
            registry=registry,
        )
        self.query_duration_seconds = Gauge(
            Constant.VICTORIALOGS_QUERY_DURATION_SECONDS,
            "Duration of the latest VictoriaLogs audit query in seconds",
            registry=registry,
        )

        self._lock = threading.Lock()
        self._known_series = set()
        self.audit_enabled.set(0)
        self.query_success.set(0)
        self.last_success_timestamp.set(0)
        self.query_duration_seconds.set(0)

    def set_enabled(self, enabled):
        """Update feature state and remove all samples when disabled."""
        with self._lock:
            self.audit_enabled.set(int(enabled))
            if enabled:
                return

            self.query_success.set(0)
            self.last_success_timestamp.set(0)
            self.query_duration_seconds.set(0)
            for labels in self._known_series:
                self.low_level_logs.remove(*labels)
            self._known_series.clear()

    def update_success(self, samples, duration, timestamp):
        """Replace log counts after a successful query."""
        with self._lock:
            self.audit_enabled.set(1)
            self.query_success.set(1)
            self.last_success_timestamp.set(timestamp)
            self.query_duration_seconds.set(duration)

            current_series = set()
            for sample in samples:
                labels = (
                    str(sample.get("component") or "unknown"),
                    str(sample.get("logger") or "unknown"),
                    str(sample.get("level") or "unknown"),
                )
                current_series.add(labels)
                self.low_level_logs.labels(*labels).set(sample["count"])

            for labels in self._known_series - current_series:
                self.low_level_logs.labels(*labels).set(0)
            self._known_series.update(current_series)

    def update_failure(self, duration):
        """Mark the query failed without treating old log counts as zero."""
        with self._lock:
            self.audit_enabled.set(1)
            self.query_success.set(0)
            self.query_duration_seconds.set(duration)
