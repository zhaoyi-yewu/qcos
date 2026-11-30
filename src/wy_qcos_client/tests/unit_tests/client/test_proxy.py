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

"""Unit tests for client proxy APIs."""

from unittest.mock import Mock, patch

import pytest
import requests

from wy_qcos_client.client import Client
from wy_qcos_client.common import errors


class TestListProxies:
    """Tests for Client.list_proxies."""

    @patch.object(Client, "call_json_rpc")
    def test_list_proxies(self, mock_call_json_rpc):
        """Happy path: server returns a list of proxy targets."""
        client = Client()
        mock_call_json_rpc.return_value = (
            200,
            "OK",
            "text",
            {
                "targets": [
                    {
                        "name": "prometheus",
                        "path": "/v1/proxy/prometheus",
                        "base_url": "http://127.0.0.1:9090",
                        "enabled": True,
                        "healthy": True,
                        "status": "online",
                        "latency_ms": 3,
                        "detail": "",
                    }
                ]
            },
        )
        status_code, reason, text, result = client.list_proxies()
        assert status_code == 200
        assert reason == "OK"
        assert result["targets"][0]["name"] == "prometheus"
        assert result["targets"][0]["status"] == "online"
        mock_call_json_rpc.assert_called_once_with(
            client.metrics_url, "list_proxies", body_data=None
        )

    @patch.object(Client, "call_json_rpc")
    def test_list_proxies_failure(self, mock_call_json_rpc):
        """Failure path: server returns 500."""
        client = Client()
        mock_call_json_rpc.return_value = (
            500,
            "Internal Server Error",
            "error",
            None,
        )
        status_code, reason, text, result = client.list_proxies()
        assert status_code == 500
        assert reason == "Internal Server Error"
        assert result is None


class TestGetProxy:
    """Tests for Client.get_proxy."""

    @patch.object(Client, "call_json_rpc")
    def test_get_proxy(self, mock_call_json_rpc):
        """Happy path: server returns one proxy target."""
        client = Client()
        target = {
            "name": "prometheus",
            "path": "/v1/proxy/prometheus",
            "base_url": "http://127.0.0.1:9090",
            "enabled": True,
            "healthy": True,
            "status": "online",
            "latency_ms": 3,
            "detail": "",
        }
        mock_call_json_rpc.return_value = (200, "OK", "text", target)

        status_code, reason, text, result = client.get_proxy("prometheus")

        assert status_code == 200
        assert reason == "OK"
        assert result == target
        mock_call_json_rpc.assert_called_once_with(
            client.metrics_url, "get_proxy", {"name": "prometheus"}
        )

    @patch.object(Client, "call_json_rpc")
    def test_get_proxy_failure(self, mock_call_json_rpc):
        """Failure path: server returns 500."""
        client = Client()
        mock_call_json_rpc.return_value = (
            500,
            "Internal Server Error",
            "error",
            None,
        )

        status_code, reason, text, result = client.get_proxy("missing")

        assert status_code == 500
        assert reason == "Internal Server Error"
        assert result is None


class TestGetAlerts:
    """Tests for Client.get_alerts."""

    @patch("wy_qcos_client.client.requests.get")
    def test_get_alerts(self, mock_get):
        """Return the Alertmanager alert list on success."""
        alerts = [{"fingerprint": "abc123"}]
        response = Mock()
        response.status_code = 200
        response.json.return_value = alerts
        mock_get.return_value = response

        client = Client()
        assert client.get_alerts() == alerts
        assert mock_get.call_args.args[0].endswith(
            "/v1/proxy/alertmanager/api/v2/alerts"
        )
        assert mock_get.call_args.kwargs["timeout"] == Client.timeout

    @pytest.mark.parametrize("status_code", [404, 502, 503, 504])
    @patch("wy_qcos_client.client.requests.get")
    def test_get_alerts_disabled(self, mock_get, status_code):
        """Return None when Alertmanager is disabled or unreachable."""
        response = Mock()
        response.status_code = status_code
        mock_get.return_value = response

        assert Client().get_alerts() is None

    @patch("wy_qcos_client.client.requests.get")
    def test_get_alerts_connection_error(self, mock_get):
        """Return None when the proxy connection fails."""
        mock_get.side_effect = requests.exceptions.ConnectionError("offline")

        assert Client().get_alerts() is None

    @patch("wy_qcos_client.client.requests.get")
    def test_get_alerts_http_error(self, mock_get):
        """Preserve non-disabled HTTP errors for the shell to report."""
        response = Mock()
        response.status_code = 401
        response.text = "Unauthorized"
        mock_get.return_value = response

        with pytest.raises(errors.GenericException, match="401"):
            Client().get_alerts()

    @patch("wy_qcos_client.client.requests.get")
    def test_get_alerts_invalid_json(self, mock_get):
        """Reject a malformed successful response."""
        response = Mock()
        response.status_code = 200
        response.json.side_effect = ValueError("invalid")
        mock_get.return_value = response

        with pytest.raises(errors.GenericException, match="Invalid JSON"):
            Client().get_alerts()
