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

"""Unit tests for the list-proxies and get-proxy shell commands."""

from argparse import Namespace
from unittest.mock import Mock, patch

import pytest
from cliff.commandmanager import CommandManager

from wy_qcos_client.client import Client
from wy_qcos_client.common import errors
from wy_qcos_client.common.qcos_version import QcosVersion
from wy_qcos_client.shell import (
    QcosShell,
    CommandHelper,
    GetProxy,
    ListProxies,
    ListAlerts,
    ShowAlerts,
    command_manager as qcos_command_manager,
)

DESCRIPTION = "QCOS command line interface"
VERSION = QcosVersion.VERSION
command_manager = CommandManager("qcos")
shell = QcosShell(DESCRIPTION, VERSION, command_manager)
shell.client = Client()


def _make_target(
    name="prometheus",
    status="online",
    enabled=True,
    healthy=True,
    latency_ms=3,
    base_url="http://127.0.0.1:9090",
    detail="",
):
    return {
        "name": name,
        "path": f"/v1/proxy/{name}",
        "base_url": base_url,
        "enabled": enabled,
        "healthy": healthy,
        "status": status,
        "latency_ms": latency_ms,
        "detail": detail,
    }


class TestListProxies:
    """Tests for the ListProxies shell command."""

    def test_get_parser(self):
        cmd = ListProxies(shell, None)
        parser = cmd.get_parser("")
        assert parser is not None

    def test_group_is_proxy(self):
        """The command must be registered under the Proxy group."""
        assert ListProxies.group == QcosShell.CMD_GROUP_PROXY
        assert QcosShell.CMD_GROUP_PROXY == "Proxy"
        assert QcosShell.CMD_GROUP_PROXY in QcosShell.CMD_GROUPS
        assert "list-proxies" in qcos_command_manager.commands
        assert "get-proxy-health" not in qcos_command_manager.commands

    @patch.object(CommandHelper, "get_table_list_data")
    @patch.object(CommandHelper, "check_results")
    @patch.object(Client, "list_proxies")
    def test_take_action_all_online(
        self,
        mock_list_proxies,
        mock_check_results,
        mock_get_table_list_data,
    ):
        mock_client = Mock(spec=Namespace)
        mock_list_proxies.return_value = (200, "OK", "text", None)
        mock_check_results.return_value = {
            "targets": [
                _make_target("prometheus"),
                _make_target("alertmanager", base_url="http://127.0.0.1:9093"),
            ],
        }
        mock_get_table_list_data.return_value = None
        table_values = ListProxies(shell, None).take_action(mock_client)
        assert table_values is None

        # Inspect what was passed to get_table_list_data.
        # The shell calls it as (stats_list, header_list, is_dict=False)
        # so we read positional args and check the kwarg explicitly.
        stats_list, header_list = mock_get_table_list_data.call_args[0]
        assert (
            mock_get_table_list_data.call_args.kwargs.get("is_dict") is False
        )
        assert "NAME" in header_list
        assert "STATUS" in header_list
        assert "LATENCY_MS" in header_list
        assert "BASE_URL" in header_list
        assert len(stats_list) == 2
        assert stats_list[0]["NAME"] == "prometheus"
        assert stats_list[0]["STATUS"] == "online"
        assert stats_list[0]["HEALTHY"] is True

    @patch.object(CommandHelper, "get_table_list_data")
    @patch.object(CommandHelper, "check_results")
    @patch.object(Client, "list_proxies")
    def test_take_action_with_offline_and_disabled(
        self,
        mock_list_proxies,
        mock_check_results,
        mock_get_table_list_data,
    ):
        mock_client = Mock(spec=Namespace)
        mock_list_proxies.return_value = (200, "OK", "text", None)
        mock_check_results.return_value = {
            "targets": [
                _make_target(
                    "prometheus",
                    status="offline",
                    healthy=False,
                    latency_ms=None,
                    detail="connect error: connection refused",
                ),
                _make_target(
                    "alertmanager",
                    status="disabled",
                    enabled=False,
                    healthy=False,
                    latency_ms=None,
                    base_url="",
                    detail="base_url not configured",
                ),
            ],
        }
        mock_get_table_list_data.return_value = None
        ListProxies(shell, None).take_action(mock_client)

        stats_list = mock_get_table_list_data.call_args[0][0]
        assert (
            mock_get_table_list_data.call_args.kwargs.get("is_dict") is False
        )
        # Offline row keeps the detail text
        assert stats_list[0]["STATUS"] == "offline"
        assert stats_list[0]["HEALTHY"] is False
        assert stats_list[0]["LATENCY_MS"] == "-"
        assert "connect error" in stats_list[0]["DETAIL"]
        # Disabled row shows empty base_url
        assert stats_list[1]["STATUS"] == "disabled"
        assert stats_list[1]["ENABLED"] is False
        assert stats_list[1]["BASE_URL"] == ""

    @patch.object(CommandHelper, "check_results")
    @patch.object(Client, "list_proxies")
    def test_take_action_missing_targets_field(
        self, mock_list_proxies, mock_check_results
    ):
        """Malformed response (no 'targets' key) must raise."""
        mock_client = Mock(spec=Namespace)
        mock_list_proxies.return_value = (200, "OK", "text", None)
        mock_check_results.return_value = {"unexpected": "shape"}
        with pytest.raises(errors.GenericException) as exc_info:
            ListProxies(shell, None).take_action(mock_client)
        assert "'targets' field is missing" in str(exc_info.value)


class TestGetProxy:
    """Tests for the get-proxy shell command."""

    def test_get_parser_and_registration(self):
        cmd = GetProxy(shell, None)
        parser = cmd.get_parser("")
        args = parser.parse_args(["prometheus"])
        assert args.proxy_name == "prometheus"
        assert GetProxy.group == QcosShell.CMD_GROUP_PROXY
        assert "get-proxy" in qcos_command_manager.commands

    @patch.object(CommandHelper, "get_table_data")
    @patch.object(CommandHelper, "check_results")
    @patch.object(Client, "get_proxy")
    def test_take_action(
        self,
        mock_get_proxy,
        mock_check_results,
        mock_get_table_data,
    ):
        target = _make_target("prometheus")
        mock_get_proxy.return_value = (200, "OK", "text", None)
        mock_check_results.return_value = target
        mock_get_table_data.return_value = (["FIELD"], ["VALUE"])

        result = GetProxy(shell, None).take_action(
            Namespace(proxy_name="prometheus")
        )

        assert result == (["FIELD"], ["VALUE"])
        mock_get_proxy.assert_called_once_with("prometheus")
        mock_check_results.assert_called_once_with(
            "Proxy", "get_proxy", 200, "OK", "text"
        )
        mock_get_table_data.assert_called_once_with(
            target, keep_value_none=True
        )


def _make_alert(fingerprint="abc123", alertname="HighCpu"):
    return {
        "fingerprint": fingerprint,
        "labels": {
            "alertname": alertname,
            "severity": "critical",
            "instance": "127.0.0.1:18400",
        },
        "annotations": {"summary": "CPU usage is high"},
        "status": {"state": "active"},
        "startsAt": "2026-11-25T08:00:00Z",
        "endsAt": "0001-01-01T00:00:00Z",
    }


class TestListAlerts:
    """Tests for the list-alerts shell command."""

    def test_get_parser_and_registration(self):
        cmd = ListAlerts(shell, None)
        assert cmd.get_parser("") is not None
        assert ListAlerts.group == QcosShell.CMD_GROUP_ALERTS
        assert QcosShell.CMD_GROUP_ALERTS in QcosShell.CMD_GROUPS
        assert "list-alerts" in qcos_command_manager.commands

    @patch.object(Client, "get_alerts")
    def test_take_action(self, mock_get_alerts):
        mock_get_alerts.return_value = [_make_alert()]

        headers, rows = ListAlerts(shell, None).take_action(Namespace())

        assert "FINGERPRINT" in headers
        assert "ALERTNAME" in headers
        assert rows[0][headers.index("FINGERPRINT")] == "abc123"
        assert rows[0][headers.index("ALERTNAME")] == "HighCpu"
        assert rows[0][headers.index("STATUS")] == "active"

    @patch.object(Client, "get_alerts")
    def test_take_action_no_alerts(self, mock_get_alerts, capsys):
        mock_get_alerts.return_value = []

        _, rows = ListAlerts(shell, None).take_action(Namespace())

        assert rows == ()
        assert "No alerts found" in capsys.readouterr().out

    @patch.object(Client, "get_alerts")
    def test_take_action_alert_manager_disabled(self, mock_get_alerts, capsys):
        mock_get_alerts.return_value = None

        result = ListAlerts(shell, None).take_action(Namespace())

        assert result == ((), ())
        assert capsys.readouterr().out == "alert manager is disabled\n"

    @patch.object(Client, "get_alerts")
    def test_take_action_invalid_response(self, mock_get_alerts):
        mock_get_alerts.return_value = {"unexpected": "shape"}

        with pytest.raises(errors.GenericException, match="list of alerts"):
            ListAlerts(shell, None).take_action(Namespace())


class TestShowAlerts:
    """Tests for the show-alerts shell command."""

    def test_get_parser_and_registration(self):
        cmd = ShowAlerts(shell, None)
        parser = cmd.get_parser("")
        args = parser.parse_args(["abc123"])
        assert args.fingerprint == "abc123"
        assert ShowAlerts.group == QcosShell.CMD_GROUP_ALERTS
        assert QcosShell.CMD_GROUP_ALERTS == "Alerts"
        assert "show-alerts" in qcos_command_manager.commands

    @patch.object(Client, "get_alerts")
    def test_take_action(self, mock_get_alerts):
        alert = _make_alert()
        mock_get_alerts.return_value = [alert]

        headers, values = ShowAlerts(shell, None).take_action(
            Namespace(fingerprint="abc123")
        )

        assert "FINGERPRINT" in headers
        assert values[headers.index("FINGERPRINT")] == "abc123"
        assert values[headers.index("LABELS")] == alert["labels"]

    @patch.object(Client, "get_alerts")
    def test_take_action_not_found(self, mock_get_alerts):
        mock_get_alerts.return_value = [_make_alert()]

        with pytest.raises(errors.GenericException, match="not found"):
            ShowAlerts(shell, None).take_action(
                Namespace(fingerprint="missing")
            )

    @patch.object(Client, "get_alerts")
    def test_take_action_alert_manager_disabled(self, mock_get_alerts, capsys):
        mock_get_alerts.return_value = None

        result = ShowAlerts(shell, None).take_action(
            Namespace(fingerprint="abc123")
        )

        assert result == ((), ())
        assert capsys.readouterr().out == "alert manager is disabled\n"
