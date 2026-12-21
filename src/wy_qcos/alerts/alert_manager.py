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

"""Alert rule manager: CRUD, default rule import and Prometheus sync."""

import logging
import re

from wy_qcos.alerts import prometheus_client
from wy_qcos.alerts.default_rules import load_default_alert_rules
from wy_qcos.common.library import Library
from wy_qcos.db.models import AlertRule
from wy_qcos.db.repositories.alert import AlertRuleRepository
from wy_qcos.db.utils.db_utils import create_db_session

logger = logging.getLogger(__name__)

ALERT_NAME_PATTERN = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")
GROUP_NAME_PATTERN = re.compile(r"^[a-zA-Z0-9_][a-zA-Z0-9_.-]*$")
FOR_DURATION_PATTERN = re.compile(r"^\d+[smhdwy]$")
SEVERITY_VALUES = ("critical", "warning", "info")


def validate_alert_rule(data: dict) -> tuple[bool, str | None]:
    """Validate alert rule fields.

    Args:
        data: dict with alert rule fields

    Returns:
        (valid, error_message)
    """
    alert_name = data.get("alert_name")
    if not alert_name or not ALERT_NAME_PATTERN.match(alert_name):
        return False, ("Invalid alert_name: must match [a-zA-Z_][a-zA-Z0-9_]*")
    group_name = data.get("group_name")
    if not group_name or not GROUP_NAME_PATTERN.match(group_name):
        return False, (
            "Invalid group_name: only letters, digits, '_', '-', '.' "
            "are allowed"
        )
    expr = data.get("expr")
    if not expr or not str(expr).strip():
        return False, "expr is required"
    for_duration = data.get("for_duration") or ""
    if for_duration and not FOR_DURATION_PATTERN.match(for_duration):
        return False, (
            "Invalid for_duration: expected '<number>[smhdwy]', e.g. '5m'"
        )
    labels = data.get("labels")
    if labels is not None and not isinstance(labels, dict):
        return False, "labels must be a dict"
    annotations = data.get("annotations")
    if annotations is not None and not isinstance(annotations, dict):
        return False, "annotations must be a dict"
    severity = (labels or {}).get("severity")
    if severity is not None and severity not in SEVERITY_VALUES:
        return False, (f"labels.severity must be one of {SEVERITY_VALUES}")
    return True, None


class AlertRuleManager:
    """Manage alert rules stored in SQL and synced to Prometheus.

    Default rules are imported from the QCOS default rules YAML file.
    They are read-only except for the ``enabled`` flag; user rules
    support full CRUD. Enabled rules (default + user) are materialized
    into ``ALERTS.RULES_OUTPUT_FILE`` and applied through the
    Prometheus reload API.
    """

    def __init__(self, db_engine, auto_import: bool = True):
        """Init AlertRuleManager.

        Args:
            db_engine: SQLAlchemy database engine
            auto_import: run the startup bootstrap (default rule import
                when the database is empty + Prometheus sync)
        """
        self._db_engine = db_engine
        self.last_sync_error: str | None = None
        if auto_import:
            self.bootstrap()

    def bootstrap(self):
        """Startup bootstrap for alert rules.

        - When the database has no alert rules at all, import the
          built-in defaults from qcos-default-alerts.yml first.
        - Always rewrite the managed rule file from the current DB
          content and ask Prometheus to reload it, so the rules loaded
          by Prometheus match the database after every restart.

        The original qcos-default-alerts.yml is never modified or renamed.
        """
        existing = self.get_alert_rules()
        if not existing:
            logger.info(
                "No alert rules in the database; importing built-in "
                "defaults from qcos-default-alerts.yml"
            )
            self.import_default_rules()
        else:
            logger.info(
                f"Found {len(existing)} alert rules in the database; "
                f"skipping default rule import"
            )
        self.sync_to_prometheus()

    def import_default_rules(self) -> tuple[int, int]:
        """Import default alert rules into the database (idempotent).

        Existing rules (matched by group_name + alert_name) are left
        untouched so user enable/disable choices survive restarts.

        Returns:
            (imported_count, skipped_count)
        """
        imported = 0
        skipped = 0
        now = Library.get_current_datetime()
        for rule_data in load_default_alert_rules():
            with create_db_session(self._db_engine) as db_session:
                repo = AlertRuleRepository(db_session)
                success, error, existing = repo.get_alert_rule_by_name(
                    rule_data["group_name"], rule_data["alert_name"]
                )
                if not success:
                    logger.error(f"Failed to query alert rule: {error}")
                    skipped += 1
                    continue
                if existing is not None:
                    skipped += 1
                    continue
                record_data = {
                    **rule_data,
                    "enabled": True,
                    "is_default": True,
                    "created_at": now,
                    "updated_at": now,
                }
                success, error, _ = repo.create_alert_rule(record_data)
                if success:
                    imported += 1
                else:
                    logger.error(
                        f"Failed to import default alert rule "
                        f"{rule_data['alert_name']}: {error}"
                    )
                    skipped += 1
        logger.info(
            f"Default alert rules imported: {imported}, "
            f"skipped (existing): {skipped}"
        )
        return imported, skipped

    def _get_enabled_rule_dicts(self) -> list[dict]:
        """Get enabled rules as plain dicts for rule file generation."""
        rules = self.get_alert_rules(filters={"enabled": True})
        return [
            {
                "group_name": r.group_name,
                "alert_name": r.alert_name,
                "expr": r.expr,
                "for_duration": r.for_duration,
                "labels": r.labels or {},
                "annotations": r.annotations or {},
            }
            for r in rules
        ]

    def sync_to_prometheus(self) -> tuple[bool, str | None]:
        """Materialize enabled rules and reload Prometheus.

        Sync errors are recorded in ``last_sync_error`` but do not roll
        back database changes; callers can retry via this method.

        Returns:
            (success, error_message)
        """
        success, error = prometheus_client.sync_rules_to_prometheus(
            self._get_enabled_rule_dicts()
        )
        self.last_sync_error = None if success else error
        if not success:
            logger.error(f"Alert rules sync to Prometheus failed: {error}")
        return success, error

    def get_alert_rule(self, rule_id: str) -> AlertRule | None:
        """Get alert rule by ID.

        Args:
            rule_id: alert rule UUID string

        Returns:
            AlertRule instance or None
        """
        if not rule_id:
            return None
        with create_db_session(self._db_engine) as db_session:
            repo = AlertRuleRepository(db_session)
            success, error, record = repo.get_alert_rule_by_uuid(rule_id)
            if not success:
                logger.error(f"Failed to get alert rule {rule_id}: {error}")
                return None
            return record

    def get_alert_rule_by_name(
        self, group_name: str, alert_name: str
    ) -> AlertRule | None:
        """Get alert rule by group name and alert name.

        Args:
            group_name: rule group name
            alert_name: alert name

        Returns:
            AlertRule instance or None
        """
        with create_db_session(self._db_engine) as db_session:
            repo = AlertRuleRepository(db_session)
            success, error, record = repo.get_alert_rule_by_name(
                group_name, alert_name
            )
            if not success:
                logger.error(f"Failed to get alert rule: {error}")
                return None
            return record

    def get_alert_rules(self, filters: dict | None = None) -> list[AlertRule]:
        """Get alert rules with optional filtering.

        Args:
            filters: supported keys: group_name, alert_name, enabled,
                is_default (DB-level); severity (in-memory, matched
                against labels.severity)

        Returns:
            list of AlertRule instances
        """
        filters = filters or {}
        db_filters = {
            key: filters[key]
            for key in ("group_name", "alert_name", "enabled", "is_default")
            if key in filters and filters[key] is not None
        }
        with create_db_session(self._db_engine) as db_session:
            repo = AlertRuleRepository(db_session)
            success, error, records = repo.get_alert_rules(filters=db_filters)
            if not success:
                logger.error(f"Failed to get alert rules: {error}")
                return []
            records = records or []
        severity = filters.get("severity")
        if severity:
            records = [
                r
                for r in records
                if (r.labels or {}).get("severity") == severity
            ]
        return records

    def create_alert_rule(self, rule_data: dict):
        """Create a user alert rule and sync to Prometheus.

        Args:
            rule_data: dict with rule fields

        Returns:
            (success, error, rule_record)
        """
        valid, err_msg = validate_alert_rule(rule_data)
        if not valid:
            return False, err_msg, None
        existing = self.get_alert_rule_by_name(
            rule_data["group_name"], rule_data["alert_name"]
        )
        if existing is not None:
            return (
                False,
                (
                    f"Alert rule already exists: "
                    f"{rule_data['group_name']}/{rule_data['alert_name']}"
                ),
                None,
            )
        now = Library.get_current_datetime()
        record_data = {
            **rule_data,
            "is_default": False,
            "created_at": now,
            "updated_at": now,
        }
        record_data.setdefault("enabled", True)
        with create_db_session(self._db_engine) as db_session:
            repo = AlertRuleRepository(db_session)
            success, error, record = repo.create_alert_rule(record_data)
        if success:
            self.sync_to_prometheus()
        return success, error, record

    def update_alert_rule(self, rule_id: str, rule_data: dict):
        """Update an alert rule and sync to Prometheus.

        Default rules only allow toggling ``enabled``; user rules allow
        updating all rule fields except ``is_default``.

        Args:
            rule_id: alert rule UUID string
            rule_data: dict with fields to update

        Returns:
            (success, error, rule_record)
        """
        record = self.get_alert_rule(rule_id)
        if record is None:
            return False, f"Alert rule not found: {rule_id}", None
        if record.is_default:
            extra_fields = set(rule_data) - {"enabled", "updated_at"}
            if extra_fields:
                return (
                    False,
                    (
                        "Default alert rules are read-only; only 'enabled' "
                        f"can be changed (got: {sorted(extra_fields)})"
                    ),
                    None,
                )
        else:
            merged = {
                "group_name": rule_data.get("group_name", record.group_name),
                "alert_name": rule_data.get("alert_name", record.alert_name),
                "expr": rule_data.get("expr", record.expr),
                "for_duration": rule_data.get(
                    "for_duration", record.for_duration
                ),
                "labels": rule_data.get("labels", record.labels),
                "annotations": rule_data.get(
                    "annotations", record.annotations
                ),
            }
            valid, err_msg = validate_alert_rule(merged)
            if not valid:
                return False, err_msg, None
            if (
                merged["group_name"] != record.group_name
                or merged["alert_name"] != record.alert_name
            ):
                existing = self.get_alert_rule_by_name(
                    merged["group_name"], merged["alert_name"]
                )
                if existing is not None and str(existing.id) != str(rule_id):
                    return (
                        False,
                        (
                            f"Alert rule already exists: "
                            f"{merged['group_name']}/{merged['alert_name']}"
                        ),
                        None,
                    )
        rule_data = dict(rule_data)
        rule_data.pop("is_default", None)
        rule_data["updated_at"] = Library.get_current_datetime()
        with create_db_session(self._db_engine) as db_session:
            repo = AlertRuleRepository(db_session)
            success, error, updated = repo.update_alert_rule(
                rule_id, rule_data
            )
        if success:
            self.sync_to_prometheus()
        return success, error, updated

    def delete_alert_rule(self, rule_id: str) -> tuple[bool, str | None]:
        """Delete a user alert rule and sync to Prometheus.

        Default rules cannot be deleted; disable them instead.

        Args:
            rule_id: alert rule UUID string

        Returns:
            (success, error_message)
        """
        record = self.get_alert_rule(rule_id)
        if record is None:
            return False, f"Alert rule not found: {rule_id}"
        if record.is_default:
            return False, (
                "Default alert rules cannot be deleted; "
                "disable the rule instead"
            )
        with create_db_session(self._db_engine) as db_session:
            repo = AlertRuleRepository(db_session)
            success, error = repo.delete_alert_rule(rule_id)
        if success:
            self.sync_to_prometheus()
        return success, error
