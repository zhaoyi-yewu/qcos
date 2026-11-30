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

from prometheus_client import CollectorRegistry

from wy_qcos.metrics.victorialogs_metrics import VictoriaLogsMetrics


LABELS = {
    "component": "api",
    "logger": "server:123",
    "level": "DEBUG",
}


def make_metrics():
    """Create isolated metrics and their registry."""
    registry = CollectorRegistry()
    return VictoriaLogsMetrics(registry=registry), registry


def test_default_registry_is_used_when_omitted(monkeypatch):
    """Production initialization must register with the default registry."""
    registry = CollectorRegistry()
    monkeypatch.setattr(
        "wy_qcos.metrics.victorialogs_metrics.REGISTRY",
        registry,
    )

    VictoriaLogsMetrics()

    for name in (
        "qcos_log_audit_enabled",
        "qcos_victorialogs_query_success",
        "qcos_victorialogs_query_last_success_timestamp",
        "qcos_victorialogs_query_duration_seconds",
    ):
        assert registry.get_sample_value(name) == 0


def sample(count=3):
    """Build one low-level log sample."""
    return {
        "component": LABELS["component"],
        "logger": LABELS["logger"],
        "level": LABELS["level"],
        "count": count,
    }


def test_success_updates_and_clears_stale_counts():
    """Successful empty queries clear previously reported log counts."""
    metrics, registry = make_metrics()
    metrics.update_success([sample()], 0.2, 1000)

    assert registry.get_sample_value("qcos_low_level_logs", LABELS) == 3
    assert registry.get_sample_value("qcos_victorialogs_query_success") == 1
    assert (
        registry.get_sample_value(
            "qcos_victorialogs_query_last_success_timestamp"
        )
        == 1000
    )

    metrics.update_success([], 0.1, 1060)
    assert registry.get_sample_value("qcos_low_level_logs", LABELS) == 0


def test_failure_preserves_counts_and_marks_query_failed():
    """A failed query must not be interpreted as zero matching logs."""
    metrics, registry = make_metrics()
    metrics.update_success([sample()], 0.2, 1000)
    metrics.update_failure(5.0)

    assert registry.get_sample_value("qcos_low_level_logs", LABELS) == 3
    assert registry.get_sample_value("qcos_victorialogs_query_success") == 0
    assert (
        registry.get_sample_value("qcos_victorialogs_query_duration_seconds")
        == 5.0
    )


def test_disable_removes_log_series():
    """An unconfigured VictoriaLogs endpoint disables the whole audit."""
    metrics, registry = make_metrics()
    metrics.set_enabled(True)
    metrics.update_success([sample()], 0.2, 1000)
    metrics.set_enabled(False)

    assert registry.get_sample_value("qcos_log_audit_enabled") == 0
    assert registry.get_sample_value("qcos_low_level_logs", LABELS) is None
    assert registry.get_sample_value("qcos_victorialogs_query_success") == 0
