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

"""Alert notification target management and alert dispatching."""

import logging
import re
from typing import Any

from wy_qcos.alerts import senders
from wy_qcos.common.constant import Constant
from wy_qcos.common.library import Library
from wy_qcos.db.models import AlertTarget
from wy_qcos.db.repositories.alert import AlertTargetRepository
from wy_qcos.db.utils.db_utils import create_db_session

logger = logging.getLogger(__name__)

TARGET_TYPES = ("email", "dingtalk", "webhook")
# Keys whose values are encrypted at rest and masked in API responses.
# ``webhook_url`` is included because DingTalk robot URLs embed the
# access token in the query string.
SENSITIVE_KEY_PATTERN = re.compile(
    r"password|secret|token|authorization|webhook_url", re.IGNORECASE
)
MASKED_VALUE = "*" * 8

REQUIRED_CONFIG_KEYS = {
    "email": ("smtp_host", "smtp_from", "receivers"),
    "dingtalk": ("webhook_url",),
    "webhook": ("url",),
}


def validate_alert_target(data: dict) -> tuple[bool, str | None]:
    """Validate alert target fields.

    Args:
        data: dict with name, target_type, config

    Returns:
        (valid, error_message)
    """
    name = data.get("name")
    if not name or not str(name).strip():
        return False, "Target name is required"
    target_type = data.get("target_type")
    if target_type not in TARGET_TYPES:
        return False, (
            f"Invalid target_type: {target_type}; "
            f"expected one of {TARGET_TYPES}"
        )
    config = data.get("config") or {}
    if not isinstance(config, dict):
        return False, "config must be a dict"
    for key in REQUIRED_CONFIG_KEYS.get(target_type, ()):
        value = config.get(key)
        if not value:
            return False, (
                f"config.{key} is required for {target_type} targets"
            )
    receivers = config.get("receivers")
    if target_type == "email" and receivers is not None:
        if not isinstance(receivers, (list, str)):
            return False, "config.receivers must be a list or a string"
    return True, None


def encrypt_config_secrets(config: dict) -> dict:
    """Encrypt sensitive config values (password/secret/token keys).

    Already encrypted values (``++`` prefix) are kept as-is.

    Args:
        config: target config dict

    Returns:
        New config dict with sensitive values encrypted.
    """
    result = {}
    for key, value in (config or {}).items():
        if isinstance(value, dict):
            result[key] = encrypt_config_secrets(value)
        elif (
            isinstance(value, str)
            and value
            and SENSITIVE_KEY_PATTERN.search(str(key))
            and not value.startswith(Constant.ENCRYPTION_PREFIX)
        ):
            success, err_msg, encrypted = Library.encrypt_text(
                value,
                encryption_prefix=Constant.ENCRYPTION_PREFIX,
                fernet_key=Constant.DEFAULT_FERNET_KEY,
            )
            if not success:
                raise ValueError(
                    f"Failed to encrypt config key '{key}': {err_msg}"
                )
            result[key] = encrypted
        else:
            result[key] = value
    return result


def decrypt_config_secrets(config: dict) -> dict:
    """Decrypt sensitive config values before sending notifications.

    Args:
        config: target config dict as stored in the database

    Returns:
        New config dict with sensitive values decrypted.
    """
    result: dict[Any, Any] = {}
    for key, value in (config or {}).items():
        if isinstance(value, dict):
            result[key] = decrypt_config_secrets(value)
        elif isinstance(value, str) and value.startswith(
            Constant.ENCRYPTION_PREFIX
        ):
            success, err_msg, decrypted = Library.decrypt_text(
                value,
                encryption_prefix=Constant.ENCRYPTION_PREFIX,
                fernet_key=Constant.DEFAULT_FERNET_KEY,
            )
            if not success:
                logger.error(
                    f"Failed to decrypt config key '{key}': {err_msg}"
                )
                result[key] = ""
            else:
                result[key] = decrypted
        else:
            result[key] = value
    return result


def mask_config_secrets(config: dict) -> dict:
    """Mask sensitive config values for API responses.

    Args:
        config: target config dict

    Returns:
        New config dict with sensitive values replaced by masks.
    """
    result: dict[Any, Any] = {}
    for key, value in (config or {}).items():
        if isinstance(value, dict):
            result[key] = mask_config_secrets(value)
        elif (
            isinstance(value, str)
            and value
            and SENSITIVE_KEY_PATTERN.search(str(key))
        ):
            result[key] = MASKED_VALUE
        else:
            result[key] = value
    return result


def restore_masked_secrets(new_config: dict, old_config: dict) -> dict:
    """Restore stored secret values where the update carries a mask.

    Works recursively so nested structures (e.g. webhook ``headers``)
    keep their stored encrypted value when the client submits the mask
    placeholder instead of the real secret.

    Args:
        new_config: config dict submitted by the client
        old_config: config dict currently stored in the database

    Returns:
        New config dict with masked values replaced by stored ones.
    """
    result = {}
    for key, value in (new_config or {}).items():
        old_value = (old_config or {}).get(key)
        if isinstance(value, dict):
            result[key] = restore_masked_secrets(
                value, old_value if isinstance(old_value, dict) else {}
            )
        elif (
            value == MASKED_VALUE
            and SENSITIVE_KEY_PATTERN.search(str(key))
            and old_value is not None
        ):
            result[key] = old_value
        else:
            result[key] = value
    return result


def find_masked_values(config: dict, prefix: str = "") -> list[str]:
    """Find config keys whose value is the mask placeholder.

    Args:
        config: config dict to inspect (recursively)
        prefix: dotted path prefix for nested keys

    Returns:
        List of dotted key paths holding the mask placeholder.
    """
    masked = []
    for key, value in (config or {}).items():
        path = f"{prefix}.{key}" if prefix else str(key)
        if isinstance(value, dict):
            masked.extend(find_masked_values(value, path))
        elif value == MASKED_VALUE:
            masked.append(path)
    return masked


class NotificationManager:
    """Manage alert notification targets and dispatch alert messages."""

    def __init__(self, db_engine):
        """Init NotificationManager.

        Args:
            db_engine: SQLAlchemy database engine
        """
        self._db_engine = db_engine

    def get_alert_target(self, target_id: str) -> AlertTarget | None:
        """Get alert target by ID.

        Args:
            target_id: alert target UUID string

        Returns:
            AlertTarget instance or None
        """
        if not target_id:
            return None
        with create_db_session(self._db_engine) as db_session:
            repo = AlertTargetRepository(db_session)
            success, error, record = repo.get_alert_target_by_uuid(target_id)
            if not success:
                logger.error(
                    f"Failed to get alert target {target_id}: {error}"
                )
                return None
            return record

    def get_alert_targets(
        self, filters: dict | None = None
    ) -> list[AlertTarget]:
        """Get alert targets with optional filtering.

        Args:
            filters: supported keys: name, target_type, enabled

        Returns:
            list of AlertTarget instances
        """
        with create_db_session(self._db_engine) as db_session:
            repo = AlertTargetRepository(db_session)
            success, error, records = repo.get_alert_targets(filters=filters)
            if not success:
                logger.error(f"Failed to get alert targets: {error}")
                return []
            return records or []

    def create_alert_target(self, target_data: dict):
        """Create an alert notification target.

        Args:
            target_data: dict with name, target_type, enabled, config,
                template, subject_template

        Returns:
            (success, error, target_record)
        """
        valid, err_msg = validate_alert_target(target_data)
        if not valid:
            return False, err_msg, None
        existing = self.get_alert_targets(
            filters={"name": target_data["name"]}
        )
        if existing:
            return (
                False,
                (f"Alert target name already exists: {target_data['name']}"),
                None,
            )
        now = Library.get_current_datetime()
        record_data = dict(target_data)
        try:
            record_data["config"] = encrypt_config_secrets(
                target_data.get("config") or {}
            )
        except ValueError as e:
            return False, str(e), None
        record_data["created_at"] = now
        record_data["updated_at"] = now
        with create_db_session(self._db_engine) as db_session:
            repo = AlertTargetRepository(db_session)
            return repo.create_alert_target(record_data)

    def update_alert_target(self, target_id: str, target_data: dict):
        """Update an alert notification target.

        Sensitive config values submitted with the mask placeholder
        keep their stored (encrypted) value unchanged.

        Args:
            target_id: alert target UUID string
            target_data: dict with fields to update

        Returns:
            (success, error, target_record)
        """
        record = self.get_alert_target(target_id)
        if record is None:
            return False, f"Alert target not found: {target_id}", None
        merged = {
            "name": target_data.get("name", record.name),
            "target_type": target_data.get("target_type", record.target_type),
            "config": target_data.get("config", record.config),
        }
        valid, err_msg = validate_alert_target(merged)
        if not valid:
            return False, err_msg, None
        if merged["name"] != record.name:
            existing = self.get_alert_targets(filters={"name": merged["name"]})
            if any(str(t.id) != str(target_id) for t in existing):
                return (
                    False,
                    (f"Alert target name already exists: {merged['name']}"),
                    None,
                )

        update_data = dict(target_data)
        update_data.pop("is_default", None)
        if "config" in target_data:
            new_config = restore_masked_secrets(
                target_data.get("config") or {}, record.config or {}
            )
            try:
                update_data["config"] = encrypt_config_secrets(new_config)
            except ValueError as e:
                return False, str(e), None
        update_data["updated_at"] = Library.get_current_datetime()
        with create_db_session(self._db_engine) as db_session:
            repo = AlertTargetRepository(db_session)
            return repo.update_alert_target(target_id, update_data)

    def delete_alert_target(self, target_id: str):
        """Delete an alert notification target.

        Args:
            target_id: alert target UUID string

        Returns:
            (success, error_message)
        """
        with create_db_session(self._db_engine) as db_session:
            repo = AlertTargetRepository(db_session)
            return repo.delete_alert_target(target_id)

    def _send_to_target(
        self, target: AlertTarget, context: dict
    ) -> tuple[bool, str | None]:
        """Render templates and send one alert to one target.

        Args:
            target: alert target record
            context: alert template context

        Returns:
            (success, error_message)
        """
        config = decrypt_config_secrets(target.config or {})
        content = senders.render_template(target.template, context)
        if target.target_type == "email":
            subject = senders.render_subject(target.subject_template, context)
            return senders.send_email(config, subject, content)
        if target.target_type == "dingtalk":
            return senders.send_dingtalk(config, content)
        if target.target_type == "webhook":
            return senders.send_webhook(config, content, context)
        return False, f"Unsupported target type: {target.target_type}"

    @staticmethod
    def _build_test_context() -> dict:
        """Build the template context used for test notifications."""
        now = Library.get_current_datetime().isoformat()
        return {
            "status": "firing",
            "alertname": "QcosNotificationTest",
            "severity": "info",
            "instance": "127.0.0.1",
            "summary": "QCOS alert notification test",
            "description": (
                "This is a test notification triggered from the "
                "QCOS alert target configuration."
            ),
            "startsAt": now,
            "endsAt": "",
        }

    def test_alert_target(self, target_id: str):
        """Send a test notification to one stored target.

        Args:
            target_id: alert target UUID string

        Returns:
            (success, error_message)
        """
        target = self.get_alert_target(target_id)
        if target is None:
            return False, f"Alert target not found: {target_id}"
        return self._send_to_target(target, self._build_test_context())

    def test_alert_target_config(
        self, target_data: dict, target_id: str | None = None
    ):
        """Send a test notification using an ad-hoc configuration.

        Supports testing unsaved forms. When ``target_id`` references a
        stored target, masked secret values in the submitted config are
        resolved from the stored (encrypted) values first.

        Args:
            target_data: dict with target_type, config, template,
                subject_template; name is optional
            target_id: optional stored target UUID for mask resolution

        Returns:
            (success, error_message)
        """
        config = target_data.get("config") or {}
        if target_id:
            stored = self.get_alert_target(target_id)
            if stored is not None:
                config = restore_masked_secrets(config, stored.config or {})
        else:
            # No stored target to fall back to: masked values cannot
            # be resolved, reject early instead of sending the mask.
            masked_keys = find_masked_values(config)
            if masked_keys:
                return False, (
                    f"Secret fields still contain the mask placeholder: "
                    f"{masked_keys}; please enter the real values"
                )
        valid, err_msg = validate_alert_target({
            "name": target_data.get("name") or "config-test",
            "target_type": target_data.get("target_type"),
            "config": config,
        })
        if not valid:
            return False, err_msg
        target = AlertTarget(
            name=target_data.get("name") or "config-test",
            target_type=target_data.get("target_type"),
            enabled=False,
            config=config,
            template=target_data.get("template"),
            subject_template=target_data.get("subject_template"),
        )
        return self._send_to_target(target, self._build_test_context())

    def dispatch_alertmanager_payload(self, payload: dict) -> dict:
        """Dispatch an Alertmanager webhook payload to enabled targets.

        Every alert in the payload is sent to every enabled target.
        A failing target does not block other targets; all results are
        collected and returned.

        Args:
            payload: Alertmanager webhook JSON payload

        Returns:
            dict with delivered, failed and per-target results.
        """
        alerts = payload.get("alerts") or []
        targets = self.get_alert_targets(filters={"enabled": True})
        results = []
        if not alerts:
            logger.info("Alertmanager webhook received with no alerts")
        if not targets:
            logger.info("No enabled alert targets; nothing to dispatch")
        for alert in alerts:
            context = senders.build_alert_context(alert, payload)
            for target in targets:
                success, error = self._send_to_target(target, context)
                results.append({
                    "target_id": str(target.id),
                    "target_name": target.name,
                    "target_type": target.target_type,
                    "alertname": context.get("alertname"),
                    "fingerprint": context.get("fingerprint"),
                    "success": success,
                    "error": error,
                })
                if success:
                    logger.info(
                        f"Alert {context.get('alertname')} sent to "
                        f"target '{target.name}' "
                        f"({target.target_type})"
                    )
                else:
                    logger.warning(
                        f"Failed to send alert "
                        f"{context.get('alertname')} to target "
                        f"'{target.name}' ({target.target_type}): {error}"
                    )
        delivered = sum(1 for r in results if r["success"])
        failed = len(results) - delivered
        return {
            "delivered": delivered,
            "failed": failed,
            "results": results,
        }
