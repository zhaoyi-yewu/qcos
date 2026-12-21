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

"""Unit tests for alert rule management and default rule import."""

from unittest.mock import patch

import pytest
from sqlalchemy import create_engine

from wy_qcos.alerts import default_rules
from wy_qcos.alerts.alert_manager import (
    AlertRuleManager,
    validate_alert_rule,
)
from wy_qcos.db.models import Base


@pytest.fixture
def db_engine():
    """Create an in-memory SQLite engine with all tables."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def manager(db_engine):
    """Create an AlertRuleManager without import and Prometheus sync."""
    with patch(
        "wy_qcos.alerts.prometheus_client.sync_rules_to_prometheus",
        return_value=(True, None),
    ):
        yield AlertRuleManager(db_engine, auto_import=False)


def make_rule_data(**overrides):
    """Build a valid user rule dict."""
    data = {
        "group_name": "qcos-user",
        "alert_name": "TestAlert",
        "expr": "up == 0",
        "for_duration": "5m",
        "labels": {"severity": "warning"},
        "annotations": {"summary": "test alert"},
        "enabled": True,
    }
    data.update(overrides)
    return data


class TestValidateAlertRule:
    """Tests for validate_alert_rule."""

    def test_valid_rule(self):
        valid, error = validate_alert_rule(make_rule_data())
        assert valid is True
        assert error is None

    def test_invalid_alert_name(self):
        valid, error = validate_alert_rule(make_rule_data(alert_name="1-bad"))
        assert valid is False
        assert "alert_name" in error

    def test_empty_expr(self):
        valid, error = validate_alert_rule(make_rule_data(expr="  "))
        assert valid is False
        assert "expr" in error

    def test_invalid_for_duration(self):
        valid, error = validate_alert_rule(
            make_rule_data(for_duration="5 minutes")
        )
        assert valid is False
        assert "for_duration" in error

    def test_empty_for_duration_allowed(self):
        valid, _ = validate_alert_rule(make_rule_data(for_duration=""))
        assert valid is True

    def test_invalid_severity(self):
        valid, error = validate_alert_rule(
            make_rule_data(labels={"severity": "fatal"})
        )
        assert valid is False
        assert "severity" in error


class TestAlertRuleCrud:
    """Tests for user rule CRUD operations."""

    def test_create_and_get(self, manager):
        success, error, rule = manager.create_alert_rule(make_rule_data())
        assert success is True, error
        assert rule.is_default is False
        fetched = manager.get_alert_rule(str(rule.id))
        assert fetched.alert_name == "TestAlert"
        assert fetched.labels == {"severity": "warning"}

    def test_create_duplicate_rejected(self, manager):
        manager.create_alert_rule(make_rule_data())
        success, error, _ = manager.create_alert_rule(make_rule_data())
        assert success is False
        assert "already exists" in error

    def test_same_name_allowed_in_other_group(self, manager):
        success, _, _ = manager.create_alert_rule(make_rule_data())
        assert success is True
        success, _, _ = manager.create_alert_rule(
            make_rule_data(group_name="other-group")
        )
        assert success is True

    def test_update_rule(self, manager):
        _, _, rule = manager.create_alert_rule(make_rule_data())
        success, error, updated = manager.update_alert_rule(
            str(rule.id), {"expr": "up == 1", "for_duration": "1m"}
        )
        assert success is True, error
        assert updated.expr == "up == 1"
        assert updated.for_duration == "1m"

    def test_update_rename_conflict(self, manager):
        manager.create_alert_rule(make_rule_data())
        _, _, second = manager.create_alert_rule(
            make_rule_data(alert_name="SecondAlert")
        )
        success, error, _ = manager.update_alert_rule(
            str(second.id), {"alert_name": "TestAlert"}
        )
        assert success is False
        assert "already exists" in error

    def test_delete_rule(self, manager):
        _, _, rule = manager.create_alert_rule(make_rule_data())
        success, error = manager.delete_alert_rule(str(rule.id))
        assert success is True, error
        assert manager.get_alert_rule(str(rule.id)) is None

    def test_get_rules_filters(self, manager):
        manager.create_alert_rule(make_rule_data())
        manager.create_alert_rule(
            make_rule_data(
                alert_name="DisabledAlert",
                enabled=False,
                labels={"severity": "critical"},
            )
        )
        enabled = manager.get_alert_rules(filters={"enabled": True})
        assert len(enabled) == 1
        critical = manager.get_alert_rules(filters={"severity": "critical"})
        assert len(critical) == 1
        assert critical[0].alert_name == "DisabledAlert"


SAMPLE_DEFAULT_RULES = [
    {
        "group_name": "qcos-alerts",
        "alert_name": "QcosServiceUnavailable",
        "expr": "system_healthy == 0",
        "for_duration": "2m",
        "labels": {"severity": "critical"},
        "annotations": {"summary": "QCOS unavailable"},
    },
    {
        "group_name": "host-alerts",
        "alert_name": "HostCpuUsageHigh",
        "expr": "cpu > 90",
        "for_duration": "10m",
        "labels": {"severity": "warning"},
        "annotations": {"summary": "CPU high"},
    },
]


class TestDefaultRules:
    """Tests for default rule import and read-only semantics."""

    @pytest.fixture
    def manager_with_defaults(self, db_engine):
        with (
            patch(
                "wy_qcos.alerts.prometheus_client.sync_rules_to_prometheus",
                return_value=(True, None),
            ),
            patch(
                "wy_qcos.alerts.alert_manager.load_default_alert_rules",
                return_value=SAMPLE_DEFAULT_RULES,
            ),
        ):
            yield AlertRuleManager(db_engine, auto_import=True)

    def test_import_default_rules(self, manager_with_defaults):
        rules = manager_with_defaults.get_alert_rules(
            filters={"is_default": True}
        )
        assert len(rules) == 2
        assert all(r.is_default for r in rules)

    def test_import_is_idempotent(self, manager_with_defaults):
        imported, skipped = manager_with_defaults.import_default_rules()
        assert imported == 0
        assert skipped == 2

    def test_default_rule_update_only_enabled(self, manager_with_defaults):
        rule = manager_with_defaults.get_alert_rule_by_name(
            "qcos-alerts", "QcosServiceUnavailable"
        )
        success, error, _ = manager_with_defaults.update_alert_rule(
            str(rule.id), {"expr": "changed"}
        )
        assert success is False
        assert "read-only" in error

        success, error, updated = manager_with_defaults.update_alert_rule(
            str(rule.id), {"enabled": False}
        )
        assert success is True, error
        assert updated.enabled is False

    def test_default_rule_cannot_be_deleted(self, manager_with_defaults):
        rule = manager_with_defaults.get_alert_rule_by_name(
            "qcos-alerts", "QcosServiceUnavailable"
        )
        success, error = manager_with_defaults.delete_alert_rule(str(rule.id))
        assert success is False
        assert "cannot be deleted" in error

    def test_disabled_default_rule_not_synced(self, manager_with_defaults):
        rule = manager_with_defaults.get_alert_rule_by_name(
            "qcos-alerts", "QcosServiceUnavailable"
        )
        manager_with_defaults.update_alert_rule(
            str(rule.id), {"enabled": False}
        )
        enabled = manager_with_defaults._get_enabled_rule_dicts()
        names = [r["alert_name"] for r in enabled]
        assert "QcosServiceUnavailable" not in names
        assert "HostCpuUsageHigh" in names


class TestBootstrap:
    """Tests for the startup bootstrap flow."""

    def test_empty_db_imports_defaults_and_syncs(self, db_engine):
        with (
            patch(
                "wy_qcos.alerts.prometheus_client.sync_rules_to_prometheus",
                return_value=(True, None),
            ) as mock_sync,
            patch(
                "wy_qcos.alerts.alert_manager.load_default_alert_rules",
                return_value=SAMPLE_DEFAULT_RULES,
            ) as mock_load,
        ):
            manager = AlertRuleManager(db_engine, auto_import=True)
        mock_load.assert_called_once()
        mock_sync.assert_called_once()
        assert len(manager.get_alert_rules()) == 2
        # The sync payload contains all enabled rules from the DB.
        synced_rules = mock_sync.call_args[0][0]
        assert len(synced_rules) == 2

    def test_non_empty_db_skips_import_and_syncs(self, db_engine):
        with patch(
            "wy_qcos.alerts.prometheus_client.sync_rules_to_prometheus",
            return_value=(True, None),
        ):
            manager = AlertRuleManager(db_engine, auto_import=False)
            manager.create_alert_rule(make_rule_data())
        with (
            patch(
                "wy_qcos.alerts.prometheus_client.sync_rules_to_prometheus",
                return_value=(True, None),
            ) as mock_sync,
            patch(
                "wy_qcos.alerts.alert_manager.load_default_alert_rules"
            ) as mock_load,
        ):
            manager.bootstrap()
        mock_load.assert_not_called()
        mock_sync.assert_called_once()
        synced_rules = mock_sync.call_args[0][0]
        assert [r["alert_name"] for r in synced_rules] == ["TestAlert"]
        assert len(manager.get_alert_rules()) == 1

    def test_bootstrap_does_not_touch_default_rules_file(self, db_engine):
        """The original default rules file must never be renamed."""
        default_file = default_rules.resolve_default_rules_file()
        assert default_file is not None
        with patch(
            "wy_qcos.alerts.prometheus_client.sync_rules_to_prometheus",
            return_value=(True, None),
        ):
            AlertRuleManager(db_engine, auto_import=True)
        assert default_file.is_file()


class TestDefaultRulesFile:
    """Tests for parsing the shipped qcos-default-alerts.yml."""

    def test_parse_shipped_default_rules(self):
        rules = default_rules.load_default_alert_rules()
        assert len(rules) > 0
        keys = {(r["group_name"], r["alert_name"]) for r in rules}
        assert ("qcos-alerts", "QcosServiceUnavailable") in keys
        # Same alert name exists in two groups and must be kept twice.
        cpu_rules = [r for r in rules if r["alert_name"] == "HostCpuUsageHigh"]
        assert len(cpu_rules) == 2
        assert {r["group_name"] for r in cpu_rules} == {
            "qcos-alerts",
            "host-alerts",
        }
