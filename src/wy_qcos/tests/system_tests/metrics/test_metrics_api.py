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

"""System tests for metrics APIs."""

import json
import pytest

from wy_qcos.common.constant import HttpCode
from wy_qcos.tests.system_tests.conftest import GLOBAL_CONFIGS


@pytest.mark.usefixtures("global_configs")
class TestMetricsAPI:
    """Test metrics API endpoints."""

    @classmethod
    def setup_class(cls):
        """Set up the test class."""
        cls.admin_client = GLOBAL_CONFIGS["admin_client"]

    @classmethod
    def teardown_class(cls):
        """Tear down the test class."""
        pass

    @pytest.mark.smoke
    def test_get_system_health(self):
        """Test retrieving system health."""
        status_code, reason, text, response = (
            self.admin_client.get_system_health()
        )
        assert status_code == HttpCode.SUCCESS_OK

        result = json.loads(text)
        error = result.get("error", {})
        error_code = error.get("code", 0)
        assert error_code == 0

        results = result["result"]
        assert isinstance(results, dict)
        assert "system_healthy" in results
        assert isinstance(results["system_healthy"], bool)

        assert "heartbeat_timestamp" in results
        assert results["heartbeat_timestamp"] is None or isinstance(
            results["heartbeat_timestamp"], (int, float)
        )

        assert "component_status" in results
        component_status = results["component_status"]
        assert isinstance(component_status, dict)
        for component in ["fastapi", "redis", "prefect", "worker"]:
            assert component in component_status
            assert component_status[component] in ("online", "offline")

    @pytest.mark.smoke
    def test_get_api_stats(self):
        """Test retrieving API request statistics."""
        status_code, reason, text, response = self.admin_client.get_api_stats()
        assert status_code == HttpCode.SUCCESS_OK

        result = json.loads(text)
        error = result.get("error", {})
        error_code = error.get("code", 0)
        assert error_code == 0

        results = result["result"]
        assert isinstance(results, dict)
        assert "total_requests" in results
        assert "last_hour_requests" in results
        assert "last_day_requests" in results

        assert isinstance(results["total_requests"], int)
        assert results["total_requests"] >= 0

        assert isinstance(results["last_hour_requests"], int)
        assert results["last_hour_requests"] >= 0

        assert isinstance(results["last_day_requests"], int)
        assert results["last_day_requests"] >= 0

        assert results["total_requests"] >= results["last_hour_requests"]
        assert results["total_requests"] >= results["last_day_requests"]

    @pytest.mark.smoke
    def test_get_job_stats(self):
        """Test retrieving job statistics."""
        status_code, reason, text, response = self.admin_client.get_job_stats()
        assert status_code == HttpCode.SUCCESS_OK

        result = json.loads(text)
        error = result.get("error", {})
        error_code = error.get("code", 0)
        assert error_code == 0

        results = result["result"]
        assert isinstance(results, dict)

        expected_fields = [
            "total",
            "completed",
            "failed",
            "running",
            "queued",
            "cancelling",
            "cancelled",
            "deleting",
            "deleted",
            "unknown",
        ]
        for field in expected_fields:
            assert field in results
            assert isinstance(results[field], int)
            assert results[field] >= 0

        status_counts = sum(results[field] for field in expected_fields[1:])
        assert results["total"] == status_counts
        assert isinstance(results["consecutive_failed"], int)
        assert results["consecutive_failed"] >= 0

    @pytest.mark.smoke
    def test_list_proxies(self):
        """Test listing reverse-proxy targets and their health status."""
        status_code, reason, text, response = self.admin_client.list_proxies()
        assert status_code == HttpCode.SUCCESS_OK

        result = json.loads(text)
        assert result.get("error", {}).get("code", 0) == 0
        targets = result["result"]["targets"]
        assert isinstance(targets, list)
        names = {target["name"] for target in targets}
        assert {"prometheus", "alertmanager", "victorialogs"} <= names
        for target in targets:
            assert target["path"].endswith(target["name"])
            assert target["status"] in ("online", "offline", "disabled")
            assert isinstance(target["enabled"], bool)
            assert isinstance(target["healthy"], bool)

    @pytest.mark.smoke
    def test_get_proxy(self):
        """Test retrieving one reverse-proxy target by name."""
        status_code, reason, text, response = self.admin_client.get_proxy(
            "prometheus"
        )
        assert status_code == HttpCode.SUCCESS_OK

        result = json.loads(text)
        assert result.get("error", {}).get("code", 0) == 0
        target = result["result"]
        assert target["name"] == "prometheus"
        assert target["path"] == "/v1/proxy/prometheus"
        assert target["status"] in ("online", "offline", "disabled")

    def test_get_proxy_not_found(self):
        """Test retrieving an unknown reverse-proxy target."""
        status_code, reason, text, response = self.admin_client.get_proxy(
            "definitely-not-exist"
        )
        assert status_code == HttpCode.SUCCESS_OK

        result = json.loads(text)
        assert result["error"]["code"] == -HttpCode.NOT_FOUND_ERROR
        details = result["error"]["data"]["details"]
        assert "Proxy: 'definitely-not-exist' is not found" in details
