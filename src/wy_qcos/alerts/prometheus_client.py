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

"""Prometheus integration for QCOS-managed alert rules.

Prometheus has no HTTP API to create/update rules, so rule changes are
materialized into a rule YAML file loaded via ``rule_files`` and then
applied with ``POST /-/reload`` (requires ``--web.enable-lifecycle``).
"""

import logging
from pathlib import Path

import requests
import yaml

from wy_qcos.common.config import Config

logger = logging.getLogger(__name__)

HTTP_TIMEOUT_SECONDS = 10


def build_rules_yaml(rules: list[dict]) -> dict:
    """Build a Prometheus rule-file document from rule records.

    Args:
        rules: list of dicts with group_name, alert_name, expr,
            for_duration, labels, annotations

    Returns:
        dict in Prometheus rule file format ({"groups": [...]}).
    """
    groups: dict[str, list[dict]] = {}
    for rule in rules:
        entry: dict = {
            "alert": rule["alert_name"],
            "expr": rule["expr"],
        }
        if rule.get("for_duration"):
            entry["for"] = rule["for_duration"]
        if rule.get("labels"):
            entry["labels"] = rule["labels"]
        if rule.get("annotations"):
            entry["annotations"] = rule["annotations"]
        groups.setdefault(rule["group_name"], []).append(entry)
    return {
        "groups": [
            {"name": name, "rules": items} for name, items in groups.items()
        ]
    }


def write_rules_file(rules: list[dict]) -> tuple[bool, str | None]:
    """Write enabled rules into the managed Prometheus rule file.

    Args:
        rules: list of enabled rule dicts

    Returns:
        (success, error_message)
    """
    output_file = Path(Config.ALERTS.RULES_OUTPUT_FILE)
    try:
        output_file.parent.mkdir(parents=True, exist_ok=True)
        document = build_rules_yaml(rules)
        with open(output_file, "w", encoding="utf-8", newline="\n") as f:
            yaml.safe_dump(
                document,
                f,
                allow_unicode=True,
                sort_keys=False,
            )
        logger.info(f"Wrote {len(rules)} alert rules to {output_file}")
        return True, None
    except Exception as e:
        err_msg = f"Failed to write alert rules file {output_file}: {e}"
        logger.error(err_msg)
        return False, err_msg


def reload_prometheus() -> tuple[bool, str | None]:
    """Ask Prometheus to reload its configuration and rule files.

    Returns:
        (success, error_message)
    """
    base_url = Config.PROXY.PROMETHEUS_BASE_URL
    if not base_url:
        return False, "Prometheus base URL is not configured"
    try:
        response = requests.post(
            f"{base_url.rstrip('/')}/-/reload",
            timeout=HTTP_TIMEOUT_SECONDS,
        )
        if response.status_code != 200:
            err_msg = (
                f"Prometheus reload failed: HTTP {response.status_code} "
                f"{response.text[:200]}"
            )
            logger.error(err_msg)
            return False, err_msg
        logger.info("Prometheus configuration reloaded")
        return True, None
    except Exception as e:
        err_msg = f"Prometheus reload request failed: {e}"
        logger.error(err_msg)
        return False, err_msg


def get_prometheus_rules() -> tuple[bool, str | None, list[dict]]:
    """Fetch currently loaded rule groups from Prometheus.

    Returns:
        (success, error_message, rule_groups) where rule_groups is the
        ``data.groups`` list of the Prometheus /api/v1/rules response.
    """
    base_url = Config.PROXY.PROMETHEUS_BASE_URL
    if not base_url:
        return False, "Prometheus base URL is not configured", []
    try:
        response = requests.get(
            f"{base_url.rstrip('/')}/api/v1/rules",
            timeout=HTTP_TIMEOUT_SECONDS,
        )
        if response.status_code != 200:
            return (
                False,
                f"Prometheus rules query failed: HTTP {response.status_code}",
                [],
            )
        payload = response.json()
        groups = (payload.get("data") or {}).get("groups") or []
        return True, None, groups
    except Exception as e:
        err_msg = f"Prometheus rules query failed: {e}"
        logger.error(err_msg)
        return False, err_msg, []


def sync_rules_to_prometheus(rules: list[dict]) -> tuple[bool, str | None]:
    """Write the managed rule file and reload Prometheus.

    Args:
        rules: list of enabled rule dicts

    Returns:
        (success, error_message)
    """
    if not Config.ALERTS.PROMETHEUS_SYNC_ENABLED:
        return True, None
    success, error = write_rules_file(rules)
    if not success:
        return False, error
    return reload_prometheus()
