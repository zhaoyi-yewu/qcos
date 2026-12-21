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

"""Parse the default Prometheus alerting rules shipped with QCOS."""

import logging
from pathlib import Path

import yaml

from wy_qcos.common.config import Config

logger = logging.getLogger(__name__)

# Fallback default rule file inside the source tree, used when the
# deployed /etc/qcos path does not exist (e.g. development hosts).
SOURCE_DEFAULT_RULES_FILE = "etc/prometheus/rules/qcos-default-alerts.yml"


def resolve_default_rules_file() -> Path | None:
    """Resolve the default alert rules file path.

    The configured path wins; when it does not exist, the source-tree
    copy under the project root is used as a fallback.

    Returns:
        Path of the default rules file, or None when not found.
    """
    configured = Path(Config.ALERTS.DEFAULT_RULES_FILE)
    if configured.is_file():
        return configured
    fallback = Path(Config.PROJECT_ROOT) / SOURCE_DEFAULT_RULES_FILE
    if fallback.is_file():
        return fallback
    logger.warning(
        f"Default alert rules file not found: {configured} "
        f"(fallback: {fallback})"
    )
    return None


def load_default_alert_rules() -> list[dict]:
    """Load default alert rules from the YAML file.

    Each returned item is a dict ready for ``AlertRule`` creation:
    group_name, alert_name, expr, for_duration, labels, annotations.
    Rules are identified by (group_name, alert_name) because the same
    alert name may appear in different groups.

    Returns:
        list of rule dicts; empty when the file is missing/invalid.
    """
    rules_file = resolve_default_rules_file()
    if rules_file is None:
        return []
    try:
        with open(rules_file, encoding="utf-8") as f:
            content = yaml.safe_load(f)
    except Exception as e:
        logger.error(f"Failed to read default alert rules: {e}")
        return []
    if not isinstance(content, dict):
        logger.error(f"Invalid default alert rules file: {rules_file}")
        return []

    rules: list[dict] = []
    for group in content.get("groups") or []:
        group_name = group.get("name")
        if not group_name:
            continue
        for rule in group.get("rules") or []:
            alert_name = rule.get("alert")
            expr = rule.get("expr")
            if not alert_name or expr is None:
                continue
            rules.append({
                "group_name": group_name,
                "alert_name": alert_name,
                "expr": str(expr),
                "for_duration": str(rule.get("for") or ""),
                "labels": rule.get("labels") or {},
                "annotations": rule.get("annotations") or {},
            })
    logger.info(f"Loaded {len(rules)} default alert rules from {rules_file}")
    return rules
