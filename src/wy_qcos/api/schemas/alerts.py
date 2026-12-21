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

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from .base import UuidMixin


class CreateAlertRuleRequest(BaseModel):
    """Create Alert Rule Request (user rule)."""

    group_name: str = Field(description="Prometheus rule group name")
    alert_name: str = Field(description="Alert name")
    expr: str = Field(description="PromQL expression")
    for_duration: str = Field(
        default="", description="For duration, e.g. '5m'; empty means 0"
    )
    labels: dict | None = Field(
        default=None, description="Rule labels (e.g. severity)"
    )
    annotations: dict | None = Field(
        default=None, description="Rule annotations (summary/description)"
    )
    enabled: bool = Field(default=True, description="Enable the rule")


class UpdateAlertRuleRequest(BaseModel):
    """Update Alert Rule Request.

    Default rules only accept the ``enabled`` field.
    """

    rule_id: UUID = Field(description="Alert rule ID")
    group_name: str | None = Field(default=None, description="Group name")
    alert_name: str | None = Field(default=None, description="Alert name")
    expr: str | None = Field(default=None, description="PromQL expression")
    for_duration: str | None = Field(default=None, description="For duration")
    labels: dict | None = Field(default=None, description="Rule labels")
    annotations: dict | None = Field(
        default=None, description="Rule annotations"
    )
    enabled: bool | None = Field(default=None, description="Enable flag")


class GetAlertRuleRequest(BaseModel):
    """Get Alert Rule Request."""

    rule_id: UUID = Field(description="Alert rule ID")


class GetAlertRulesRequest(BaseModel):
    """Get Alert Rules Request with optional filtering."""

    filters: dict | None = Field(
        default=None,
        description=(
            "Filter conditions. Supported keys: group_name, alert_name,"
            " enabled, is_default, severity"
        ),
    )


class DeleteAlertRulesRequest(BaseModel):
    """Delete Alert Rules Request (batch)."""

    rule_ids: list[UUID] = Field(description="Alert rule IDs to delete")


class AlertRuleResponse(UuidMixin):
    """Alert Rule Response."""

    _uuid_fields = ["id"]
    _uuid_convert_mode = "to_uuid"

    model_config = ConfigDict(from_attributes=True)

    id: UUID = Field(description="Alert rule ID")
    group_name: str = Field(description="Rule group name")
    alert_name: str = Field(description="Alert name")
    expr: str = Field(description="PromQL expression")
    for_duration: str = Field(default="", description="For duration")
    labels: dict | None = Field(default=None, description="Rule labels")
    annotations: dict | None = Field(
        default=None, description="Rule annotations"
    )
    enabled: bool = Field(description="Enable flag")
    is_default: bool = Field(description="Whether it is a default rule")
    created_at: datetime | None = Field(default=None, description="Created")
    updated_at: datetime | None = Field(default=None, description="Updated")


class DeleteAlertRuleResponseItem(UuidMixin):
    """Delete Alert Rule Response Item (per-rule result)."""

    _uuid_fields = ["rule_id"]

    model_config = ConfigDict(from_attributes=True)

    rule_id: UUID = Field(description="Alert rule ID")
    success: bool = Field(description="Whether deletion succeeded")
    error: str | None = Field(default=None, description="Error message")


class DeleteAlertRulesResponse(BaseModel):
    """Delete Alert Rules Response (batch results)."""

    results: list[DeleteAlertRuleResponseItem] = Field(
        default_factory=list, description="Per-rule deletion results"
    )


class ImportDefaultAlertRulesRequest(BaseModel):
    """Import Default Alert Rules Request (empty)."""


class ImportDefaultAlertRulesResponse(BaseModel):
    """Import Default Alert Rules Response."""

    imported: int = Field(description="Number of newly imported rules")
    skipped: int = Field(description="Number of existing rules skipped")
    sync_success: bool = Field(description="Whether Prometheus sync succeeded")
    sync_error: str | None = Field(
        default=None, description="Prometheus sync error message"
    )


class SyncAlertRulesRequest(BaseModel):
    """Sync Alert Rules Request (empty)."""


class SyncAlertRulesResponse(BaseModel):
    """Sync Alert Rules Response."""

    success: bool = Field(description="Whether Prometheus sync succeeded")
    error: str | None = Field(default=None, description="Sync error message")


class GetPrometheusAlertRulesRequest(BaseModel):
    """Get Prometheus Alert Rules Request (empty)."""


class GetPrometheusAlertRulesResponse(BaseModel):
    """Get Prometheus Alert Rules Response."""

    groups: list[dict] = Field(
        default_factory=list,
        description="Rule groups from Prometheus /api/v1/rules",
    )
    error: str | None = Field(default=None, description="Query error message")


class CreateAlertTargetRequest(BaseModel):
    """Create Alert Target Request."""

    name: str = Field(description="Target name (unique)")
    target_type: str = Field(
        description="Target type: email | dingtalk | webhook"
    )
    enabled: bool = Field(default=False, description="Enable the target")
    config: dict = Field(
        default_factory=dict,
        description="Type-specific target configuration",
    )
    template: str | None = Field(
        default=None,
        description="Notification content template ($var syntax); "
        "empty uses the default template",
    )
    subject_template: str | None = Field(
        default=None, description="Email subject template ($var syntax)"
    )


class UpdateAlertTargetRequest(BaseModel):
    """Update Alert Target Request."""

    target_id: UUID = Field(description="Alert target ID")
    name: str | None = Field(default=None, description="Target name")
    target_type: str | None = Field(default=None, description="Target type")
    enabled: bool | None = Field(default=None, description="Enable flag")
    config: dict | None = Field(
        default=None, description="Target configuration"
    )
    template: str | None = Field(
        default=None, description="Notification content template"
    )
    subject_template: str | None = Field(
        default=None, description="Email subject template"
    )


class GetAlertTargetRequest(BaseModel):
    """Get Alert Target Request."""

    target_id: UUID = Field(description="Alert target ID")


class GetAlertTargetsRequest(BaseModel):
    """Get Alert Targets Request with optional filtering."""

    filters: dict | None = Field(
        default=None,
        description="Filter conditions: name, target_type, enabled",
    )


class DeleteAlertTargetsRequest(BaseModel):
    """Delete Alert Targets Request (batch)."""

    target_ids: list[UUID] = Field(description="Alert target IDs to delete")


class AlertTargetResponse(UuidMixin):
    """Alert Target Response with masked secret config values."""

    _uuid_fields = ["id"]
    _uuid_convert_mode = "to_uuid"

    model_config = ConfigDict(from_attributes=True)

    id: UUID = Field(description="Alert target ID")
    name: str = Field(description="Target name")
    target_type: str = Field(description="Target type")
    enabled: bool = Field(description="Enable flag")
    config: dict | None = Field(
        default=None, description="Target configuration (secrets masked)"
    )
    template: str | None = Field(
        default=None, description="Notification content template"
    )
    subject_template: str | None = Field(
        default=None, description="Email subject template"
    )
    created_at: datetime | None = Field(default=None, description="Created")
    updated_at: datetime | None = Field(default=None, description="Updated")


class DeleteAlertTargetResponseItem(UuidMixin):
    """Delete Alert Target Response Item (per-target result)."""

    _uuid_fields = ["target_id"]

    model_config = ConfigDict(from_attributes=True)

    target_id: UUID = Field(description="Alert target ID")
    success: bool = Field(description="Whether deletion succeeded")
    error: str | None = Field(default=None, description="Error message")


class DeleteAlertTargetsResponse(BaseModel):
    """Delete Alert Targets Response (batch results)."""

    results: list[DeleteAlertTargetResponseItem] = Field(
        default_factory=list, description="Per-target deletion results"
    )


class TestAlertTargetRequest(BaseModel):
    """Test Alert Target Request.

    Two modes are supported:

    - ``target_id`` only: test the stored target;
    - ``target_type`` + ``config``: test the supplied (possibly unsaved)
      configuration. When ``target_id`` is also given, masked secret
      values are resolved from the stored target so editing forms can
      test without re-entering secrets.
    """

    target_id: UUID | None = Field(
        default=None, description="Alert target ID (optional)"
    )
    target_type: str | None = Field(
        default=None, description="Target type for config-based tests"
    )
    config: dict | None = Field(
        default=None, description="Target configuration to test"
    )
    template: str | None = Field(
        default=None, description="Notification content template"
    )
    subject_template: str | None = Field(
        default=None, description="Email subject template"
    )


class TestAlertTargetResponse(BaseModel):
    """Test Alert Target Response."""

    success: bool = Field(description="Whether the test send succeeded")
    error: str | None = Field(default=None, description="Error message")


class ReceiveAlertmanagerWebhookRequest(BaseModel):
    """Receive Alertmanager Webhook Request.

    ``payload`` is the original Alertmanager webhook JSON body.
    """

    payload: dict = Field(description="Alertmanager webhook payload")


class ReceiveAlertmanagerWebhookResponse(BaseModel):
    """Receive Alertmanager Webhook Response."""

    delivered: int = Field(description="Successful notification count")
    failed: int = Field(description="Failed notification count")
    results: list[dict] = Field(
        default_factory=list, description="Per-target dispatch results"
    )
