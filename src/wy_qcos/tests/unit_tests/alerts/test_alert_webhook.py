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

"""Unit tests for the Alertmanager webhook REST endpoint."""

from unittest.mock import MagicMock, patch
from pathlib import Path

import pytest
import yaml
from fastapi import FastAPI
from fastapi.testclient import TestClient

from wy_qcos.alerts import prometheus_client
from wy_qcos.api.posiq.routes_rest.alerts import router
from wy_qcos.common.config import Config
from wy_qcos.task_manager import scheduler


@pytest.fixture
def client():
    """Create a test client with only the alerts REST router."""
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


@pytest.fixture(autouse=True)
def webhook_config(monkeypatch):
    """Relax loopback checks for the test client and reset token."""
    monkeypatch.setattr(Config.ALERTS, "WEBHOOK_LOCAL_ONLY", False)
    monkeypatch.setattr(Config.ALERTS, "WEBHOOK_TOKEN", "")


def make_payload():
    """Build a minimal Alertmanager webhook payload."""
    return {
        "status": "firing",
        "alerts": [
            {
                "status": "firing",
                "labels": {"alertname": "TestAlert"},
            }
        ],
    }


class TestAlertWebhookEndpoint:
    """Tests for POST /v1/alerts/webhook."""

    def test_dispatch_success(self, client):
        manager = MagicMock()
        manager.dispatch_alertmanager_payload.return_value = {
            "delivered": 1,
            "failed": 0,
            "results": [],
        }
        with patch.object(
            scheduler, "get_notification_manager", return_value=manager
        ):
            response = client.post("/v1/alerts/webhook", json=make_payload())
        assert response.status_code == 200
        assert response.json()["delivered"] == 1
        manager.dispatch_alertmanager_payload.assert_called_once()

    def test_manager_not_initialized(self, client):
        with patch.object(
            scheduler, "get_notification_manager", return_value=None
        ):
            response = client.post("/v1/alerts/webhook", json=make_payload())
        assert response.status_code == 503

    def test_invalid_json(self, client):
        response = client.post(
            "/v1/alerts/webhook",
            content=b"not-json",
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 400

    def test_non_object_payload(self, client):
        response = client.post("/v1/alerts/webhook", json=[1, 2])
        assert response.status_code == 400

    def test_non_loopback_rejected(self, client, monkeypatch):
        monkeypatch.setattr(Config.ALERTS, "WEBHOOK_LOCAL_ONLY", True)
        response = client.post("/v1/alerts/webhook", json=make_payload())
        # The test client origin is "testclient", not loopback.
        assert response.status_code == 403

    def test_token_required(self, client, monkeypatch):
        monkeypatch.setattr(Config.ALERTS, "WEBHOOK_TOKEN", "shared-secret")
        manager = MagicMock()
        manager.dispatch_alertmanager_payload.return_value = {
            "delivered": 0,
            "failed": 0,
            "results": [],
        }
        with patch.object(
            scheduler, "get_notification_manager", return_value=manager
        ):
            rejected = client.post("/v1/alerts/webhook", json=make_payload())
            accepted = client.post(
                "/v1/alerts/webhook",
                json=make_payload(),
                headers={"X-Qcos-Alert-Token": "shared-secret"},
            )
            # Alertmanager-style Authorization header also works.
            accepted_auth = client.post(
                "/v1/alerts/webhook",
                json=make_payload(),
                headers={"Authorization": "X-Qcos-Alert-Token shared-secret"},
            )
        assert rejected.status_code == 401
        assert accepted.status_code == 200
        assert accepted_auth.status_code == 200


class TestPrometheusClient:
    """Tests for rule file generation and Prometheus API calls."""

    def test_build_rules_yaml_groups(self):
        rules = [
            {
                "group_name": "g1",
                "alert_name": "A",
                "expr": "up == 0",
                "for_duration": "5m",
                "labels": {"severity": "warning"},
                "annotations": {"summary": "s"},
            },
            {
                "group_name": "g1",
                "alert_name": "B",
                "expr": "up == 1",
                "for_duration": "",
                "labels": {},
                "annotations": {},
            },
            {
                "group_name": "g2",
                "alert_name": "C",
                "expr": "up",
                "for_duration": "1m",
                "labels": None,
                "annotations": None,
            },
        ]
        document = prometheus_client.build_rules_yaml(rules)
        assert len(document["groups"]) == 2
        group1 = document["groups"][0]
        assert group1["name"] == "g1"
        assert len(group1["rules"]) == 2
        assert group1["rules"][0]["for"] == "5m"
        assert "for" not in group1["rules"][1]
        # Round-trip through YAML must preserve the structure.
        loaded = yaml.safe_load(yaml.safe_dump(document))
        assert loaded == document

    def test_reload_success(self, monkeypatch):
        monkeypatch.setattr(
            Config.PROXY, "PROMETHEUS_BASE_URL", "http://127.0.0.1:9090"
        )
        with patch(
            "wy_qcos.alerts.prometheus_client.requests.post"
        ) as mock_post:
            mock_post.return_value.status_code = 200
            success, error = prometheus_client.reload_prometheus()
        assert success is True
        assert error is None
        assert mock_post.call_args[0][0] == ("http://127.0.0.1:9090/-/reload")

    def test_reload_http_error(self, monkeypatch):
        monkeypatch.setattr(
            Config.PROXY, "PROMETHEUS_BASE_URL", "http://127.0.0.1:9090"
        )
        with patch(
            "wy_qcos.alerts.prometheus_client.requests.post"
        ) as mock_post:
            mock_post.return_value.status_code = 500
            mock_post.return_value.text = "boom"
            success, error = prometheus_client.reload_prometheus()
        assert success is False
        assert "500" in error

    def test_reload_without_base_url(self, monkeypatch):
        monkeypatch.setattr(Config.PROXY, "PROMETHEUS_BASE_URL", "")
        success, error = prometheus_client.reload_prometheus()
        assert success is False
        assert "not configured" in error

    def test_get_prometheus_rules(self, monkeypatch):
        monkeypatch.setattr(
            Config.PROXY, "PROMETHEUS_BASE_URL", "http://127.0.0.1:9090"
        )
        with patch(
            "wy_qcos.alerts.prometheus_client.requests.get"
        ) as mock_get:
            mock_get.return_value.status_code = 200
            mock_get.return_value.json.return_value = {
                "status": "success",
                "data": {"groups": [{"name": "g1", "rules": []}]},
            }
            success, error, groups = prometheus_client.get_prometheus_rules()
        assert success is True
        assert groups[0]["name"] == "g1"

    def test_sync_disabled(self, monkeypatch):
        monkeypatch.setattr(Config.ALERTS, "PROMETHEUS_SYNC_ENABLED", False)
        success, error = prometheus_client.sync_rules_to_prometheus([])
        assert success is True
        assert error is None


class TestPrometheusDeployment:
    """Tests for the Prometheus rule-file wiring in etc/."""

    def test_prometheus_loads_only_managed_rule_file(self):
        config_file = (
            Path(Config.PROJECT_ROOT) / "etc/prometheus/prometheus.yml"
        )
        content = yaml.safe_load(config_file.read_text(encoding="utf-8"))
        assert content["rule_files"] == [
            "/etc/prometheus/rules/qcos-managed-alerts.yml"
        ]

    def test_managed_rule_placeholder_exists(self):
        placeholder = (
            Path(Config.PROJECT_ROOT)
            / "etc/prometheus/rules/qcos-managed-alerts.yml"
        )
        content = yaml.safe_load(placeholder.read_text(encoding="utf-8"))
        assert content["groups"] == []

    def test_default_rule_file_is_kept_as_import_source(self):
        default_file = (
            Path(Config.PROJECT_ROOT)
            / "etc/prometheus/rules/qcos-default-alerts.yml"
        )
        content = yaml.safe_load(default_file.read_text(encoding="utf-8"))
        assert len(content["groups"]) > 0
