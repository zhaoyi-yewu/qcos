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
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from wy_qcos.common.config import MetricsServerSection
from wy_qcos.metrics.victorialogs_audit import (
    VictoriaLogsAuditScheduler,
    build_logsql,
    parse_stats_response,
)


def run_async(coroutine):
    """Run one coroutine in an isolated event loop."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coroutine)
    finally:
        loop.close()


def vector_response():
    """Build a valid VictoriaLogs stats response."""
    return {
        "status": "success",
        "data": {
            "resultType": "vector",
            "result": [
                {
                    "metric": {
                        "tag": "device",
                        "module": "job_engine:1200",
                        "level": "DEBUG",
                    },
                    "value": [1770000000, "4"],
                }
            ],
        },
    }


def test_default_audit_interval_is_ten_minutes():
    """The audit has an independent ten-minute default interval."""
    config = MetricsServerSection()
    assert config.VICTORIALOGS_AUDIT_INTERVAL_SECONDS == 600
    assert config.VICTORIALOGS_AUDIT_QUERY_TIMEOUT_SECONDS == 5


def test_build_logsql_uses_fluent_bit_fields():
    """The query uses fields materialized by the QCOS Fluent Bit config."""
    query = build_logsql(660)
    assert '{job="qcos"}' in query
    assert "_time:660s" in query
    assert "level:in(DEBUG,TRACE,NOTSET)" in query
    assert "stats by (tag, module, level)" in query


def test_parse_stats_response():
    """Prometheus-compatible vectors are converted to metric samples."""
    samples = parse_stats_response(vector_response())
    assert samples == [
        {
            "component": "device",
            "logger": "job_engine:1200",
            "level": "DEBUG",
            "count": 4.0,
        }
    ]


@pytest.mark.parametrize(
    "payload",
    [
        {"status": "error"},
        {"status": "success", "data": {"resultType": "matrix"}},
        {
            "status": "success",
            "data": {"resultType": "vector", "result": [{}]},
        },
    ],
)
def test_parse_invalid_response(payload):
    """Malformed or unsuccessful responses fail the query safely."""
    with pytest.raises(ValueError):
        parse_stats_response(payload)


def test_disabled_scheduler_does_not_create_http_client():
    """No VictoriaLogs URL means no scheduler or connection attempts."""
    collector = MagicMock()
    scheduler = VictoriaLogsAuditScheduler(base_url="")
    with patch(
        "wy_qcos.metrics.victorialogs_audit.get_metrics_collector",
        return_value=collector,
    ):
        run_async(scheduler.start())
        run_async(scheduler.stop())

    collector.victorialogs_metrics.set_enabled.assert_called_with(False)
    assert scheduler._client is None
    assert not scheduler._scheduler.running


def test_successful_query_updates_metrics():
    """A successful query exports counts and records the query timestamp."""
    collector = MagicMock()
    scheduler = VictoriaLogsAuditScheduler(
        base_url="http://victorialogs:9428",
        interval_seconds=600,
        timeout_seconds=5,
    )
    response = MagicMock()
    response.json.return_value = vector_response()
    scheduler._client = AsyncMock()
    scheduler._client.get.return_value = response

    with (
        patch(
            "wy_qcos.metrics.victorialogs_audit.get_metrics_collector",
            return_value=collector,
        ),
        patch(
            "wy_qcos.metrics.victorialogs_audit.time.time",
            return_value=1000,
        ),
    ):
        run_async(scheduler.update_metrics())

    query = scheduler._client.get.await_args.kwargs["params"]["query"]
    assert "_time:660s" in query
    metrics = collector.victorialogs_metrics
    metrics.update_success.assert_called_once()
    assert metrics.update_success.call_args.args[0] == parse_stats_response(
        vector_response()
    )
    assert metrics.update_success.call_args.args[2] == 1000
    assert scheduler._last_successful_query == 1000


def test_failed_query_only_updates_audit_failure_state():
    """A connection failure is isolated from the other metric tasks."""
    collector = MagicMock()
    scheduler = VictoriaLogsAuditScheduler(base_url="http://victorialogs:9428")
    scheduler._client = AsyncMock()
    scheduler._client.get.side_effect = httpx.ConnectError("unavailable")

    with patch(
        "wy_qcos.metrics.victorialogs_audit.get_metrics_collector",
        return_value=collector,
    ):
        run_async(scheduler.update_metrics())

    metrics = collector.victorialogs_metrics
    metrics.update_failure.assert_called_once()
    metrics.update_success.assert_not_called()
    assert scheduler._last_query_succeeded is False


def test_recovery_window_catches_up_with_a_bound():
    """The recovery query overlaps the last success and remains bounded."""
    scheduler = VictoriaLogsAuditScheduler(
        base_url="http://victorialogs:9428",
        interval_seconds=600,
    )
    assert scheduler._query_window_seconds(1000) == 660
    scheduler._last_successful_query = 1000
    assert scheduler._query_window_seconds(1900) == 960
    assert scheduler._query_window_seconds(5000) == 1200


def test_start_registers_independent_interval_job():
    """The audit scheduler does not change the normal metrics schedule."""
    collector = MagicMock()
    mock_aps = MagicMock()
    mock_aps.running = True
    mock_client = AsyncMock()

    with (
        patch(
            "wy_qcos.metrics.victorialogs_audit.get_metrics_collector",
            return_value=collector,
        ),
        patch(
            "wy_qcos.metrics.victorialogs_audit.AsyncIOScheduler",
            return_value=mock_aps,
        ),
        patch(
            "wy_qcos.metrics.victorialogs_audit.httpx.AsyncClient",
            return_value=mock_client,
        ),
    ):
        scheduler = VictoriaLogsAuditScheduler(
            base_url="http://victorialogs:9428",
            interval_seconds=600,
        )
        run_async(scheduler.start())
        run_async(scheduler.stop())

    assert mock_aps.add_job.call_args.kwargs["seconds"] == 600
    assert mock_aps.add_job.call_args.kwargs["id"] == "victorialogs_log_audit"
    mock_client.aclose.assert_awaited_once()
