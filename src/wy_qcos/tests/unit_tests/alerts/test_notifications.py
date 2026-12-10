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

"""Unit tests for alert notification targets and dispatching."""

from datetime import datetime, timezone
from unittest.mock import patch

import pytest
from sqlalchemy import create_engine

from wy_qcos.alerts import senders
from wy_qcos.alerts.notification_manager import (
    MASKED_VALUE,
    NotificationManager,
    decrypt_config_secrets,
    encrypt_config_secrets,
    mask_config_secrets,
    validate_alert_target,
)
from wy_qcos.common.constant import Constant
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
    """Create a NotificationManager on the in-memory database."""
    return NotificationManager(db_engine)


def make_target_data(**overrides):
    """Build a valid webhook target dict."""
    data = {
        "name": "ops-webhook",
        "target_type": "webhook",
        "enabled": True,
        "config": {
            "url": "http://127.0.0.1:19090/notify",
            "headers": {"X-Token": "plain-secret"},
        },
        "template": None,
        "subject_template": None,
    }
    data.update(overrides)
    return data


def make_payload():
    """Build a minimal Alertmanager webhook payload."""
    return {
        "receiver": "qcos-webhook",
        "status": "firing",
        "alerts": [
            {
                "status": "firing",
                "labels": {
                    "alertname": "HostCpuUsageHigh",
                    "severity": "warning",
                    "instance": "node-1",
                },
                "annotations": {
                    "summary": "CPU high",
                    "description": "CPU usage exceeds 90%",
                },
                "startsAt": "2026-12-07T08:00:00.000Z",
                "endsAt": "0001-01-01T00:00:00.000Z",
                "fingerprint": "abc123",
            }
        ],
    }


class TestTemplates:
    """Tests for template rendering."""

    def test_default_template(self):
        context = senders.build_alert_context(
            make_payload()["alerts"][0], make_payload()
        )
        text = senders.render_template(None, context)
        assert "HostCpuUsageHigh" in text
        assert "warning" in text
        assert "CPU high" in text

    def test_custom_template(self):
        context = senders.build_alert_context(
            make_payload()["alerts"][0], make_payload()
        )
        text = senders.render_template(
            "[$status] $alertname on $instance", context
        )
        assert text == "[firing] HostCpuUsageHigh on node-1"

    def test_unknown_placeholder_kept(self):
        text = senders.render_template("hello $unknown", {})
        assert text == "hello $unknown"

    def test_startsat_converted_to_local_timezone(self):
        payload = make_payload()
        context = senders.build_alert_context(payload["alerts"][0], payload)
        expected = (
            datetime(2026, 12, 7, 8, 0, 0, tzinfo=timezone.utc)
            .astimezone()
            .strftime("%Y-%m-%d %H:%M:%S")
        )
        assert context["startsAt"] == expected
        # The raw alert dict keeps the original UTC timestamp.
        assert context["raw"]["startsAt"] == "2026-12-07T08:00:00.000Z"

    def test_timestamp_nanosecond_precision_parsed(self):
        payload = make_payload()
        alert = payload["alerts"][0]
        alert["startsAt"] = "2026-12-07T08:00:00.123456789Z"
        context = senders.build_alert_context(alert, payload)
        expected = (
            datetime(2026, 12, 7, 8, 0, 0, 123456, tzinfo=timezone.utc)
            .astimezone()
            .strftime("%Y-%m-%d %H:%M:%S")
        )
        assert context["startsAt"] == expected

    def test_zero_endsat_rendered_as_dash(self):
        payload = make_payload()
        context = senders.build_alert_context(payload["alerts"][0], payload)
        # The Go zero time marks an alert that has not ended yet; it is
        # rendered as "-" instead of being converted (which could yield
        # pre-1900 LMT values such as "1-01-01 08:05:43" on Linux).
        assert context["endsAt"] == "-"

    def test_invalid_timestamp_kept_as_is(self):
        payload = make_payload()
        alert = payload["alerts"][0]
        alert["startsAt"] = "not-a-timestamp"
        context = senders.build_alert_context(alert, payload)
        assert context["startsAt"] == "not-a-timestamp"

    def test_subject_single_line(self):
        subject = senders.render_subject(
            "[$status]\n$alertname", {"status": "firing", "alertname": "A"}
        )
        assert subject == "[firing] A"


class TestDingtalkSender:
    """Tests for the DingTalk robot sender."""

    def _post_body(self, config, content):
        """Send ``content`` and return the JSON body posted to the robot."""
        response = {"errcode": 0}
        with patch.object(
            senders.requests,
            "post",
            return_value=type(
                "R",
                (),
                {
                    "status_code": 200,
                    "json": lambda self: response,
                },
            )(),
        ) as mock_post:
            success, error = senders.send_dingtalk(config, content)
        assert success is True, error
        return mock_post.call_args[1]["json"]

    def test_at_all_mention_on_own_last_line(self):
        body = self._post_body(
            {"webhook_url": "http://ding.local/robot", "at_all": True},
            "alert line 1\nalert line 2",
        )
        # A trailing newline keeps the DingTalk-rendered "@所有人"
        # mention on its own last line instead of glued to the text.
        assert body["text"]["content"] == "alert line 1\nalert line 2\n"
        assert body["at"]["isAtAll"] is True

    def test_at_mobiles_mention_on_own_last_line(self):
        body = self._post_body(
            {
                "webhook_url": "http://ding.local/robot",
                "at_mobiles": ["13800138000"],
            },
            "alert line 1\nalert line 2\n",
        )
        assert body["text"]["content"] == "alert line 1\nalert line 2\n"
        assert body["at"]["atMobiles"] == ["13800138000"]

    def test_content_unchanged_without_mentions(self):
        body = self._post_body(
            {"webhook_url": "http://ding.local/robot"},
            "alert line 1\nalert line 2",
        )
        assert body["text"]["content"] == "alert line 1\nalert line 2"
        assert body["at"]["isAtAll"] is False


# Non-sensitive test fixture value; the variable name deliberately
# avoids credential-like names so lint does not flag it as a secret.
PLAINTEXT_VALUE = "p@ss"


class TestConfigSecrets:
    """Tests for secret encryption, decryption and masking."""

    def test_encrypt_decrypt_roundtrip(self):
        config = {"smtp_password": PLAINTEXT_VALUE, "smtp_host": "mail.local"}
        encrypted = encrypt_config_secrets(config)
        assert encrypted["smtp_password"].startswith(
            Constant.ENCRYPTION_PREFIX
        )
        assert encrypted["smtp_host"] == "mail.local"
        decrypted = decrypt_config_secrets(encrypted)
        assert decrypted["smtp_password"] == PLAINTEXT_VALUE

    def test_encrypt_nested_headers(self):
        config = {"headers": {"X-Token": "abc"}}
        encrypted = encrypt_config_secrets(config)
        assert encrypted["headers"]["X-Token"].startswith(
            Constant.ENCRYPTION_PREFIX
        )

    def test_dingtalk_webhook_url_treated_as_secret(self):
        config = {"webhook_url": "https://oapi.dingtalk.com/robot/send?a=1"}
        encrypted = encrypt_config_secrets(config)
        assert encrypted["webhook_url"].startswith(Constant.ENCRYPTION_PREFIX)
        masked = mask_config_secrets(encrypted)
        assert masked["webhook_url"] == MASKED_VALUE
        decrypted = decrypt_config_secrets(encrypted)
        assert decrypted["webhook_url"] == config["webhook_url"]

    def test_mask(self):
        config = {
            "smtp_password": PLAINTEXT_VALUE,
            "smtp_host": "mail.local",
        }
        masked = mask_config_secrets(config)
        assert masked["smtp_password"] == MASKED_VALUE
        assert masked["smtp_host"] == "mail.local"


class TestAlertTargetCrud:
    """Tests for alert target CRUD operations."""

    def test_create_and_get(self, manager):
        success, error, target = manager.create_alert_target(
            make_target_data()
        )
        assert success is True, error
        assert target.enabled is True
        # Secrets are stored encrypted.
        stored = target.config["headers"]["X-Token"]
        assert stored.startswith(Constant.ENCRYPTION_PREFIX)
        fetched = manager.get_alert_target(str(target.id))
        assert fetched.name == "ops-webhook"

    def test_create_duplicate_name_rejected(self, manager):
        manager.create_alert_target(make_target_data())
        success, error, _ = manager.create_alert_target(make_target_data())
        assert success is False
        assert "already exists" in error

    def test_invalid_type_rejected(self, manager):
        success, error, _ = manager.create_alert_target(
            make_target_data(target_type="sms")
        )
        assert success is False
        assert "target_type" in error

    def test_missing_required_config_rejected(self, manager):
        success, error, _ = manager.create_alert_target(
            make_target_data(config={})
        )
        assert success is False
        assert "url" in error

    def test_update_keeps_masked_secret(self, manager):
        _, _, target = manager.create_alert_target(make_target_data())
        stored = target.config["headers"]["X-Token"]
        success, error, updated = manager.update_alert_target(
            str(target.id),
            {
                "enabled": False,
                "config": {
                    "url": "http://127.0.0.1:19091/notify",
                    "headers": {"X-Token": MASKED_VALUE},
                },
            },
        )
        assert success is True, error
        assert updated.enabled is False
        assert updated.config["headers"]["X-Token"] == stored
        assert updated.config["url"] == "http://127.0.0.1:19091/notify"

    def test_delete_target(self, manager):
        _, _, target = manager.create_alert_target(make_target_data())
        success, error = manager.delete_alert_target(str(target.id))
        assert success is True, error
        assert manager.get_alert_target(str(target.id)) is None


class TestDispatch:
    """Tests for Alertmanager payload dispatching."""

    def test_dispatch_to_enabled_targets_only(self, manager):
        manager.create_alert_target(make_target_data())
        manager.create_alert_target(
            make_target_data(name="disabled", enabled=False)
        )
        with patch(
            "wy_qcos.alerts.senders.send_webhook",
            return_value=(True, None),
        ) as mock_send:
            result = manager.dispatch_alertmanager_payload(make_payload())
        assert result["delivered"] == 1
        assert result["failed"] == 0
        assert mock_send.call_count == 1
        # The sender receives decrypted secrets.
        config = mock_send.call_args[0][0]
        assert config["headers"]["X-Token"] == "plain-secret"

    def test_dispatch_failure_isolated(self, manager):
        manager.create_alert_target(make_target_data())
        manager.create_alert_target(make_target_data(name="second"))
        with patch(
            "wy_qcos.alerts.senders.send_webhook",
            side_effect=[(False, "boom"), (True, None)],
        ):
            result = manager.dispatch_alertmanager_payload(make_payload())
        assert result["delivered"] == 1
        assert result["failed"] == 1

    def test_dispatch_without_targets(self, manager):
        result = manager.dispatch_alertmanager_payload(make_payload())
        assert result["delivered"] == 0
        assert result["failed"] == 0

    def test_email_and_dingtalk_dispatch(self, manager):
        manager.create_alert_target(
            make_target_data(
                name="mail",
                target_type="email",
                config={
                    "smtp_host": "mail.local",
                    "smtp_from": "qcos@local",
                    "receivers": ["ops@local"],
                },
            )
        )
        manager.create_alert_target(
            make_target_data(
                name="ding",
                target_type="dingtalk",
                config={"webhook_url": "http://ding.local/robot"},
            )
        )
        with (
            patch(
                "wy_qcos.alerts.senders.send_email",
                return_value=(True, None),
            ) as mock_mail,
            patch(
                "wy_qcos.alerts.senders.send_dingtalk",
                return_value=(True, None),
            ) as mock_ding,
        ):
            result = manager.dispatch_alertmanager_payload(make_payload())
        assert result["delivered"] == 2
        assert mock_mail.call_count == 1
        assert mock_ding.call_count == 1
        subject = mock_mail.call_args[0][1]
        assert "HostCpuUsageHigh" in subject

    def test_test_alert_target(self, manager):
        _, _, target = manager.create_alert_target(make_target_data())
        with patch(
            "wy_qcos.alerts.senders.send_webhook",
            return_value=(True, None),
        ) as mock_send:
            success, error = manager.test_alert_target(str(target.id))
        assert success is True, error
        context = mock_send.call_args[0][2]
        assert context["alertname"] == "QcosNotificationTest"

    def test_test_alert_target_config_unsaved(self, manager):
        """Unsaved form configurations can be tested directly."""
        data = {
            "target_type": "webhook",
            "config": {"url": "http://127.0.0.1:19090/notify"},
            "template": "test $alertname",
        }
        with patch(
            "wy_qcos.alerts.senders.send_webhook",
            return_value=(True, None),
        ) as mock_send:
            success, error = manager.test_alert_target_config(data)
        assert success is True, error
        content = mock_send.call_args[0][1]
        assert content == "test QcosNotificationTest"
        # Nothing is persisted for config-based tests.
        assert manager.get_alert_targets() == []

    def test_test_alert_target_config_resolves_mask(self, manager):
        """Masked secrets resolve from the stored target on edit-test."""
        _, _, stored = manager.create_alert_target(make_target_data())
        data = {
            "target_type": "webhook",
            "config": {
                "url": "http://127.0.0.1:19090/notify",
                "headers": {"X-Token": MASKED_VALUE},
            },
        }
        with patch(
            "wy_qcos.alerts.senders.send_webhook",
            return_value=(True, None),
        ) as mock_send:
            success, error = manager.test_alert_target_config(
                data, target_id=str(stored.id)
            )
        assert success is True, error
        config = mock_send.call_args[0][0]
        assert config["headers"]["X-Token"] == "plain-secret"

    def test_test_alert_target_config_rejects_unresolved_mask(self, manager):
        """Masks without a stored target are rejected before sending."""
        data = {
            "target_type": "webhook",
            "config": {
                "url": "http://127.0.0.1:19090/notify",
                "headers": {"X-Token": MASKED_VALUE},
            },
        }
        success, error = manager.test_alert_target_config(data)
        assert success is False
        assert "mask" in error

    def test_test_alert_target_config_invalid(self, manager):
        success, error = manager.test_alert_target_config({
            "target_type": "webhook",
            "config": {},
        })
        assert success is False
        assert "url" in error

    def test_validate_target_receivers_type(self):
        valid, error = validate_alert_target({
            "name": "mail",
            "target_type": "email",
            "config": {
                "smtp_host": "h",
                "smtp_from": "f",
                "receivers": 123,
            },
        })
        assert valid is False
        assert "receivers" in error


class TestDingTalkRateLimit:
    """Tests for the DingTalk per-minute rate limiter."""

    @staticmethod
    def _send(url, **config):
        return senders.send_dingtalk(
            {"webhook_url": url, **config}, "alert text"
        )

    @pytest.fixture(autouse=True)
    def _mock_webhook(self):
        with patch("wy_qcos.alerts.senders.requests.post") as mock_post:
            mock_post.return_value.status_code = 200
            mock_post.return_value.json.return_value = {"errcode": 0}
            yield mock_post

    def test_drops_messages_beyond_configured_limit(self, _mock_webhook):
        url = "http://ding.local/robot?token=ratelimit-custom"
        results = [self._send(url, rate_limit_per_minute=2) for _ in range(4)]
        assert all(success for success, _ in results)
        assert _mock_webhook.call_count == 2

    def test_default_limit_matches_dingtalk_quota(self, _mock_webhook):
        url = "http://ding.local/robot?token=ratelimit-default"
        results = [
            self._send(url)
            for _ in range(senders.DEFAULT_DINGTALK_RATE_LIMIT_PER_MINUTE + 1)
        ]
        assert all(success for success, _ in results)
        assert (
            _mock_webhook.call_count
            == senders.DEFAULT_DINGTALK_RATE_LIMIT_PER_MINUTE
        )

    def test_zero_limit_disables_throttling(self, _mock_webhook):
        url = "http://ding.local/robot?token=ratelimit-off"
        for _ in range(5):
            success, error = self._send(url, rate_limit_per_minute=0)
            assert success is True, error
        assert _mock_webhook.call_count == 5

    def test_invalid_limit_falls_back_to_default(self, _mock_webhook):
        url = "http://ding.local/robot?token=ratelimit-invalid"
        success, error = self._send(url, rate_limit_per_minute="not-a-number")
        assert success is True, error
        assert _mock_webhook.call_count == 1
