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

"""Notification template rendering and channel senders for alerts.

Templates use ``string.Template`` syntax (``$alertname``,
``${severity}`` ...). ``safe_substitute`` keeps unknown placeholders
untouched so partial contexts never break notification delivery.
"""

import base64
import hashlib
import hmac
import logging
import re
import smtplib
import threading
import time
import urllib.parse
from collections import deque
from datetime import datetime, timezone
from email.message import EmailMessage
from string import Template

import requests

logger = logging.getLogger(__name__)

HTTP_TIMEOUT_SECONDS = 10
SMTP_TIMEOUT_SECONDS = 10

# DingTalk rejects robot messages beyond 20 per minute with the
# "sending too many messages per minute" error, so keep the local
# limiter under that quota by default and drop the excess instead
# of hammering the webhook.
DINGTALK_RATE_LIMIT_WINDOW_SECONDS = 60.0
DEFAULT_DINGTALK_RATE_LIMIT_PER_MINUTE = 20

DEFAULT_ALERT_TEMPLATE = (
    "【QCOS告警】[$status] $alertname\n"
    "级别: $severity\n"
    "实例: 实验室 - $instance\n"
    "摘要: $summary\n"
    "详情: $description\n"
    "开始时间: $startsAt\n"
    "结束时间: $endsAt"
)

DEFAULT_SUBJECT_TEMPLATE = "【QCOS告警】[$status] $alertname ($severity)"

# Alertmanager sends RFC3339 timestamps with nanosecond precision and a
# trailing "Z" (e.g. "2026-12-07T08:00:00.123456789Z"); datetime.fromisoformat
# only accepts microseconds and, before Python 3.11, no "Z" suffix.
_FRACTION_RE = re.compile(r"(\.\d{6})\d+")


class _RateLimiter:
    """Thread-safe sliding-window rate limiter keyed by string."""

    def __init__(self, window_seconds: float):
        """Init the limiter.

        Args:
            window_seconds: sliding window length in seconds
        """
        self._window_seconds = window_seconds
        self._lock = threading.Lock()
        self._events: dict[str, deque] = {}
        self._dropped: dict[str, int] = {}
        self._warned_at: dict[str, float] = {}

    def allow(self, key: str, limit: int) -> bool:
        """Record one send attempt and report whether it fits the quota.

        Args:
            key: identity the limit applies to (e.g. webhook URL)
            limit: max attempts per window; zero or negative disables

        Returns:
            True when the attempt is allowed and was recorded.
        """
        if limit <= 0:
            return True
        now = time.monotonic()
        with self._lock:
            events = self._events.setdefault(key, deque())
            while events and events[0] <= now - self._window_seconds:
                events.popleft()
            if len(events) < limit:
                events.append(now)
                return True
            dropped = self._dropped.get(key, 0) + 1
            self._dropped[key] = dropped
            if now - self._warned_at.get(key, 0.0) >= self._window_seconds:
                logger.warning(
                    f"DingTalk rate limit of {limit} messages per minute "
                    f"reached for a robot webhook; {dropped} notification(s) "
                    f"dropped in this window"
                )
                self._warned_at[key] = now
                self._dropped[key] = 0
            return False


_dingtalk_rate_limiter = _RateLimiter(DINGTALK_RATE_LIMIT_WINDOW_SECONDS)


def _dingtalk_rate_limit(config: dict) -> int:
    """Read the per-minute DingTalk send limit from the target config.

    Args:
        config: target config dict; ``rate_limit_per_minute`` is optional
            and zero or negative disables the limiter

    Returns:
        Limit as an int; defaults to the DingTalk robot quota.
    """
    raw = config.get("rate_limit_per_minute")
    if raw is None or raw == "":
        return DEFAULT_DINGTALK_RATE_LIMIT_PER_MINUTE
    try:
        return int(raw)
    except (TypeError, ValueError):
        return DEFAULT_DINGTALK_RATE_LIMIT_PER_MINUTE


def _format_local_time(value: str) -> str:
    """Convert an Alertmanager RFC3339 timestamp to local time.

    Args:
        value: raw ``startsAt``/``endsAt`` string from Alertmanager (UTC)

    Returns:
        Local-time string like ``2026-12-07 16:00:00``. The Go zero time
        ``0001-01-01T00:00:00Z`` (an alert that has not ended yet, e.g.
        the ``endsAt`` of a firing alert) becomes ``-``. On timezone
        databases that carry pre-1900 LMT offsets, converting the zero
        time would otherwise yield odd values such as
        ``1-01-01 08:05:43``. The original value is returned unchanged
        when parsing fails, so notifications are never dropped because
        of a bad timestamp.
    """
    if not value:
        return value
    try:
        normalized = value.strip()
        if normalized.endswith("Z"):
            normalized = normalized[:-1] + "+00:00"
        normalized = _FRACTION_RE.sub(r"\1", normalized)
        parsed = datetime.fromisoformat(normalized)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        if parsed.year == 1:
            return "-"
        local = parsed.astimezone()
        return local.strftime("%Y-%m-%d %H:%M:%S")
    except (ValueError, OSError, OverflowError):
        return value


def build_alert_context(alert: dict, payload: dict) -> dict:
    """Build the template context for one Alertmanager alert.

    Args:
        alert: one item of the Alertmanager webhook ``alerts`` list
        payload: the full Alertmanager webhook payload

    Returns:
        Flat dict of template variables; ``raw`` holds the alert dict.
    """
    labels = alert.get("labels") or {}
    annotations = alert.get("annotations") or {}
    common_labels = payload.get("commonLabels") or {}
    return {
        "status": alert.get("status") or payload.get("status") or "",
        "alertname": labels.get("alertname") or "",
        "severity": labels.get("severity") or "info",
        "instance": labels.get("instance") or "",
        "summary": annotations.get("summary") or "",
        "description": annotations.get("description") or "",
        "startsAt": _format_local_time(alert.get("startsAt") or ""),
        "endsAt": _format_local_time(alert.get("endsAt") or ""),
        "generatorURL": alert.get("generatorURL") or "",
        "fingerprint": alert.get("fingerprint") or "",
        "receiver": payload.get("receiver") or "",
        "groupKey": payload.get("groupKey") or "",
        "externalURL": payload.get("externalURL") or "",
        "alertCount": len(payload.get("alerts") or []),
        "commonSeverity": common_labels.get("severity") or "",
        "labels": labels,
        "annotations": annotations,
        "raw": alert,
    }


def render_template(template: str | None, context: dict) -> str:
    """Render a notification template with the alert context.

    Args:
        template: template string; empty/None uses the default template
        context: template variables from build_alert_context

    Returns:
        Rendered text.
    """
    text = template if template else DEFAULT_ALERT_TEMPLATE
    flat_context = {
        key: value
        for key, value in context.items()
        if isinstance(value, (str, int, float))
    }
    return Template(text).safe_substitute(flat_context)


def render_subject(template: str | None, context: dict) -> str:
    """Render the notification subject (email only).

    Args:
        template: subject template; empty/None uses the default
        context: template variables

    Returns:
        Rendered subject line (single line).
    """
    text = template if template else DEFAULT_SUBJECT_TEMPLATE
    subject = render_template(text, context)
    return " ".join(subject.splitlines())


def send_email(
    config: dict, subject: str, content: str
) -> tuple[bool, str | None]:
    """Send an alert notification email via SMTP.

    Args:
        config: target config with smtp_host, smtp_port, smtp_from,
            smtp_username, smtp_password, use_tls, use_ssl, receivers
        subject: email subject
        content: email plain-text body

    Returns:
        (success, error_message)
    """
    receivers = config.get("receivers") or []
    if isinstance(receivers, str):
        receivers = [
            addr.strip() for addr in receivers.split(",") if addr.strip()
        ]
    if not receivers:
        return False, "No email receivers configured"
    host = config.get("smtp_host")
    if not host:
        return False, "smtp_host is not configured"
    port = int(config.get("smtp_port") or 25)
    sender = config.get("smtp_from") or config.get("smtp_username")
    if not sender:
        return False, "smtp_from is not configured"

    message = EmailMessage()
    message["From"] = sender
    message["To"] = ", ".join(receivers)
    message["Subject"] = subject
    message.set_content(content)

    try:
        smtp_cls: type[smtplib.SMTP]
        if config.get("use_ssl"):
            smtp_cls = smtplib.SMTP_SSL
        else:
            smtp_cls = smtplib.SMTP
        with smtp_cls(host, port, timeout=SMTP_TIMEOUT_SECONDS) as server:
            if not config.get("use_ssl") and config.get("use_tls"):
                server.starttls()
            username = config.get("smtp_username")
            password = config.get("smtp_password")
            if username:
                server.login(username, password or "")
            server.send_message(message)
        logger.info(
            f"Alert email sent to {len(receivers)} receiver(s) via "
            f"{host}:{port}"
        )
        return True, None
    except Exception as e:
        return False, f"Failed to send alert email: {e}"


def send_dingtalk(config: dict, content: str) -> tuple[bool, str | None]:
    """Send an alert notification to a DingTalk robot webhook.

    Messages beyond ``config.rate_limit_per_minute`` (default 20,
    DingTalk's per-minute robot quota) are dropped locally so the
    webhook is never called beyond the quota. Dropped messages report
    success to keep dispatching quiet; the limiter itself emits at
    most one summary warning per robot per minute.

    Args:
        config: target config with webhook_url, optional secret
            (signing), at_mobiles, at_all and rate_limit_per_minute
        content: rendered text content

    Returns:
        (success, error_message)
    """
    url = config.get("webhook_url")
    if not url:
        return False, "DingTalk webhook_url is not configured"
    if not _dingtalk_rate_limiter.allow(url, _dingtalk_rate_limit(config)):
        return True, None
    secret = config.get("secret")
    if secret:
        timestamp = str(round(time.time() * 1000))
        string_to_sign = f"{timestamp}\n{secret}"
        hmac_code = hmac.new(
            secret.encode("utf-8"),
            string_to_sign.encode("utf-8"),
            digestmod=hashlib.sha256,
        ).digest()
        sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
        separator = "&" if "?" in url else "?"
        url = f"{url}{separator}timestamp={timestamp}&sign={sign}"
    at_mobiles = config.get("at_mobiles") or []
    at_all = bool(config.get("at_all"))
    if at_all or at_mobiles:
        # DingTalk renders the @mention right after the message text;
        # end the content with a newline so the mention lands on its
        # own last line instead of being glued to the previous line.
        content = content.rstrip("\n") + "\n"
    body = {
        "msgtype": "text",
        "text": {"content": content},
        "at": {
            "atMobiles": at_mobiles,
            "isAtAll": at_all,
        },
    }
    try:
        response = requests.post(url, json=body, timeout=HTTP_TIMEOUT_SECONDS)
        if response.status_code != 200:
            return False, (
                f"DingTalk webhook returned HTTP {response.status_code}"
            )
        result = response.json()
        if result.get("errcode") not in (0, None):
            return False, (f"DingTalk webhook error: {result.get('errmsg')}")
        logger.info("Alert notification sent to DingTalk")
        return True, None
    except Exception as e:
        return False, f"Failed to send DingTalk notification: {e}"


def send_webhook(
    config: dict, content: str, context: dict
) -> tuple[bool, str | None]:
    """Send an alert notification to a generic webhook.

    Args:
        config: target config with url, optional method (default POST)
            and headers
        content: rendered text content
        context: template context (sent as the ``context`` field)

    Returns:
        (success, error_message)
    """
    url = config.get("url")
    if not url:
        return False, "Webhook url is not configured"
    method = (config.get("method") or "POST").upper()
    headers = {"Content-Type": "application/json"}
    headers.update(config.get("headers") or {})
    raw_alert = context.get("raw") or {}
    body = {
        "text": content,
        "status": context.get("status"),
        "alertname": context.get("alertname"),
        "severity": context.get("severity"),
        "instance": context.get("instance"),
        "startsAt": context.get("startsAt"),
        "endsAt": context.get("endsAt"),
        "fingerprint": context.get("fingerprint"),
        "alert": raw_alert,
    }
    try:
        response = requests.request(
            method,
            url,
            json=body,
            headers=headers,
            timeout=HTTP_TIMEOUT_SECONDS,
        )
        if response.status_code >= 400:
            return False, (f"Webhook returned HTTP {response.status_code}")
        logger.info("Alert notification sent to webhook target")
        return True, None
    except Exception as e:
        return False, f"Failed to send webhook notification: {e}"
