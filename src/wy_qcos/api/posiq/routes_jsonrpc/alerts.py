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

import logging

from fastapi import Depends

from wy_qcos.alerts import prometheus_client
from wy_qcos.alerts.notification_manager import mask_config_secrets
from wy_qcos.api import schemas
from wy_qcos.api.posiq.routes_jsonrpc import errors as jsonrpc_errors
from wy_qcos.api.posiq.routes_jsonrpc.routes import alerts_api_v1
from wy_qcos.common.constant import Constant
from wy_qcos.common.pagination import (
    apply_memory_search,
    apply_memory_sort,
    paginate_list,
    parse_query,
)
from wy_qcos.task_manager import scheduler

from .dependencies.authentication import auth

logger = logging.getLogger(__name__)
module_name = "ALERTS"


def _get_alert_rule_manager():
    """Get the alert rule manager or raise an internal error."""
    manager = scheduler.get_alert_rule_manager()
    if manager is None:
        jsonrpc_errors.handle_error_internal_server(
            module_name,
            "get_alert_rule_manager",
            (False, "Alert rule manager not initialized"),
        )
    return manager


def _get_notification_manager():
    """Get the notification manager or raise an internal error."""
    manager = scheduler.get_notification_manager()
    if manager is None:
        jsonrpc_errors.handle_error_internal_server(
            module_name,
            "get_notification_manager",
            (False, "Notification manager not initialized"),
        )
    return manager


def _rule_to_response(rule) -> schemas.AlertRuleResponse:
    """Convert an AlertRule record to the API response."""
    return schemas.AlertRuleResponse.model_validate(rule)


def _target_to_response(target) -> schemas.AlertTargetResponse:
    """Convert an AlertTarget record to a masked API response."""
    data = {
        "id": target.id,
        "name": target.name,
        "target_type": target.target_type,
        "enabled": target.enabled,
        "config": mask_config_secrets(target.config or {}),
        "template": target.template,
        "subject_template": target.subject_template,
        "created_at": target.created_at,
        "updated_at": target.updated_at,
    }
    return schemas.AlertTargetResponse.model_validate(data)


# ==================== Alert rules ====================


@alerts_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[
        jsonrpc_errors.BadRequestError,
        jsonrpc_errors.InternalServerError,
    ],
)
def create_alert_rule(
    body: schemas.CreateAlertRuleRequest,
    auth_data: dict | None = Depends(auth),
) -> schemas.AlertRuleResponse:
    """Create a user alert rule and sync it to Prometheus.

    Args:
        body: create alert rule request
        auth_data: authentication data

    Returns:
        Created alert rule
    """
    func_name = "create_alert_rule"
    logger.info(f"Call {func_name}: {body.group_name}/{body.alert_name}")
    manager = _get_alert_rule_manager()
    rule_data = {
        "group_name": body.group_name,
        "alert_name": body.alert_name,
        "expr": body.expr,
        "for_duration": body.for_duration,
        "labels": body.labels or {},
        "annotations": body.annotations or {},
        "enabled": body.enabled,
    }
    success, error, rule = manager.create_alert_rule(rule_data)
    if not success or rule is None:
        jsonrpc_errors.handle_error_bad_requests(
            module_name,
            func_name,
            (False, f"Failed to create alert rule: {error}"),
        )
    if manager.last_sync_error:
        logger.warning(
            f"Alert rule saved but Prometheus sync failed: "
            f"{manager.last_sync_error}"
        )
    return _rule_to_response(rule)


@alerts_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[
        jsonrpc_errors.BadRequestError,
        jsonrpc_errors.InternalServerError,
    ],
)
def update_alert_rule(
    body: schemas.UpdateAlertRuleRequest,
    auth_data: dict | None = Depends(auth),
) -> schemas.AlertRuleResponse:
    """Update an alert rule (default rules: only enable/disable).

    Args:
        body: update alert rule request
        auth_data: authentication data

    Returns:
        Updated alert rule
    """
    func_name = "update_alert_rule"
    logger.info(f"Call {func_name}: {body.rule_id}")
    manager = _get_alert_rule_manager()
    set_fields = body.model_fields_set
    rule_data = {}
    for field in (
        "group_name",
        "alert_name",
        "expr",
        "for_duration",
        "labels",
        "annotations",
        "enabled",
    ):
        if field in set_fields:
            value = getattr(body, field)
            if value is not None:
                rule_data[field] = value
    if not rule_data:
        jsonrpc_errors.handle_error_bad_requests(
            module_name, func_name, (False, "No fields to update")
        )
    success, error, rule = manager.update_alert_rule(
        str(body.rule_id), rule_data
    )
    if not success or rule is None:
        jsonrpc_errors.handle_error_bad_requests(
            module_name,
            func_name,
            (False, f"Failed to update alert rule: {error}"),
        )
    return _rule_to_response(rule)


@alerts_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[
        jsonrpc_errors.BadRequestError,
        jsonrpc_errors.InternalServerError,
    ],
)
def get_alert_rule(
    body: schemas.GetAlertRuleRequest,
    auth_data: dict | None = Depends(auth),
) -> schemas.AlertRuleResponse:
    """Get an alert rule by ID.

    Args:
        body: get alert rule request
        auth_data: authentication data

    Returns:
        Alert rule response
    """
    func_name = "get_alert_rule"
    logger.info(f"Call {func_name}: {body.rule_id}")
    manager = _get_alert_rule_manager()
    rule = manager.get_alert_rule(str(body.rule_id))
    if rule is None:
        jsonrpc_errors.handle_error_bad_requests(
            module_name,
            func_name,
            (False, f"Alert rule not found: {body.rule_id}"),
        )
    return _rule_to_response(rule)


@alerts_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[
        jsonrpc_errors.BadRequestError,
        jsonrpc_errors.InternalServerError,
    ],
)
def get_alert_rules(
    body: schemas.GetAlertRulesRequest | None = None,
    query: dict | None = None,
    auth_data: dict | None = Depends(auth),
) -> list[schemas.AlertRuleResponse] | schemas.PaginatedResponse:
    """Get alert rules with optional filtering/sorting/pagination.

    Args:
        body: get alert rules request with optional filter dict
        query: dict containing optional filters, pagination, and sort
        auth_data: authentication data

    Returns:
        list of alert rule responses, or PaginatedResponse
    """
    func_name = "get_alert_rules"
    logger.info(f"Call {func_name}")
    filters, pagination, sort, search = parse_query(query)
    if not filters and body:
        filters = body.filters
    manager = _get_alert_rule_manager()
    rules = manager.get_alert_rules(filters=filters)
    items = [_rule_to_response(r) for r in rules]
    if search:
        items = apply_memory_search(
            items, search, ["alert_name", "group_name", "expr"]
        )
    if sort:
        items = apply_memory_sort(items, sort)
    if pagination:
        return paginate_list(items, pagination.page, pagination.page_size)
    return items


@alerts_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[
        jsonrpc_errors.BadRequestError,
        jsonrpc_errors.InternalServerError,
    ],
)
def delete_alert_rules(
    body: schemas.DeleteAlertRulesRequest,
    auth_data: dict | None = Depends(auth),
) -> schemas.DeleteAlertRulesResponse:
    """Delete user alert rules (batch).

    Default rules cannot be deleted; the corresponding items fail
    with an explanatory error.

    Args:
        body: delete alert rules request
        auth_data: authentication data

    Returns:
        Per-rule deletion results
    """
    func_name = "delete_alert_rules"
    logger.info(f"Call {func_name}: {body.rule_ids}")
    manager = _get_alert_rule_manager()
    rule_ids = list(dict.fromkeys(str(rid) for rid in body.rule_ids))
    results = []
    for rule_id in rule_ids:
        success, error = manager.delete_alert_rule(rule_id)
        results.append(
            schemas.DeleteAlertRuleResponseItem(
                rule_id=rule_id,
                success=success,
                error=error if not success else None,
            )
        )
    return schemas.DeleteAlertRulesResponse(results=results)


@alerts_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[jsonrpc_errors.InternalServerError],
)
def import_default_alert_rules(
    body: schemas.ImportDefaultAlertRulesRequest | None = None,
    auth_data: dict | None = Depends(auth),
) -> schemas.ImportDefaultAlertRulesResponse:
    """Import default alert rules from the QCOS default rules file.

    Args:
        body: empty request body
        auth_data: authentication data

    Returns:
        Import counters and Prometheus sync status
    """
    func_name = "import_default_alert_rules"
    logger.info(f"Call {func_name}")
    manager = _get_alert_rule_manager()
    imported, skipped = manager.import_default_rules()
    sync_success, sync_error = manager.sync_to_prometheus()
    return schemas.ImportDefaultAlertRulesResponse(
        imported=imported,
        skipped=skipped,
        sync_success=sync_success,
        sync_error=sync_error,
    )


@alerts_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[jsonrpc_errors.InternalServerError],
)
def sync_alert_rules(
    body: schemas.SyncAlertRulesRequest | None = None,
    auth_data: dict | None = Depends(auth),
) -> schemas.SyncAlertRulesResponse:
    """Re-materialize enabled rules and reload Prometheus.

    Args:
        body: empty request body
        auth_data: authentication data

    Returns:
        Sync status
    """
    func_name = "sync_alert_rules"
    logger.info(f"Call {func_name}")
    manager = _get_alert_rule_manager()
    success, error = manager.sync_to_prometheus()
    return schemas.SyncAlertRulesResponse(success=success, error=error)


@alerts_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[jsonrpc_errors.InternalServerError],
)
def get_prometheus_alert_rules(
    body: schemas.GetPrometheusAlertRulesRequest | None = None,
    auth_data: dict | None = Depends(auth),
) -> schemas.GetPrometheusAlertRulesResponse:
    """Get rule groups currently loaded by Prometheus.

    Args:
        body: empty request body
        auth_data: authentication data

    Returns:
        Prometheus rule groups (empty when the query fails)
    """
    func_name = "get_prometheus_alert_rules"
    logger.info(f"Call {func_name}")
    _get_alert_rule_manager()
    success, error, groups = prometheus_client.get_prometheus_rules()
    return schemas.GetPrometheusAlertRulesResponse(
        groups=groups if success else [],
        error=None if success else error,
    )


# ==================== Alert targets ====================


@alerts_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[
        jsonrpc_errors.BadRequestError,
        jsonrpc_errors.InternalServerError,
    ],
)
def create_alert_target(
    body: schemas.CreateAlertTargetRequest,
    auth_data: dict | None = Depends(auth),
) -> schemas.AlertTargetResponse:
    """Create an alert notification target.

    Args:
        body: create alert target request
        auth_data: authentication data

    Returns:
        Created alert target (secrets masked)
    """
    func_name = "create_alert_target"
    logger.info(f"Call {func_name}: {body.name} ({body.target_type})")
    manager = _get_notification_manager()
    target_data = {
        "name": body.name,
        "target_type": body.target_type,
        "enabled": body.enabled,
        "config": body.config,
        "template": body.template,
        "subject_template": body.subject_template,
    }
    success, error, target = manager.create_alert_target(target_data)
    if not success or target is None:
        jsonrpc_errors.handle_error_bad_requests(
            module_name,
            func_name,
            (False, f"Failed to create alert target: {error}"),
        )
    return _target_to_response(target)


@alerts_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[
        jsonrpc_errors.BadRequestError,
        jsonrpc_errors.InternalServerError,
    ],
)
def update_alert_target(
    body: schemas.UpdateAlertTargetRequest,
    auth_data: dict | None = Depends(auth),
) -> schemas.AlertTargetResponse:
    """Update an alert notification target.

    Args:
        body: update alert target request
        auth_data: authentication data

    Returns:
        Updated alert target (secrets masked)
    """
    func_name = "update_alert_target"
    logger.info(f"Call {func_name}: {body.target_id}")
    manager = _get_notification_manager()
    set_fields = body.model_fields_set
    target_data = {}
    for field in (
        "name",
        "target_type",
        "enabled",
        "config",
        "template",
        "subject_template",
    ):
        if field in set_fields:
            target_data[field] = getattr(body, field)
    if not target_data:
        jsonrpc_errors.handle_error_bad_requests(
            module_name, func_name, (False, "No fields to update")
        )
    success, error, target = manager.update_alert_target(
        str(body.target_id), target_data
    )
    if not success or target is None:
        jsonrpc_errors.handle_error_bad_requests(
            module_name,
            func_name,
            (False, f"Failed to update alert target: {error}"),
        )
    return _target_to_response(target)


@alerts_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[
        jsonrpc_errors.BadRequestError,
        jsonrpc_errors.InternalServerError,
    ],
)
def get_alert_target(
    body: schemas.GetAlertTargetRequest,
    auth_data: dict | None = Depends(auth),
) -> schemas.AlertTargetResponse:
    """Get an alert notification target by ID.

    Args:
        body: get alert target request
        auth_data: authentication data

    Returns:
        Alert target response (secrets masked)
    """
    func_name = "get_alert_target"
    logger.info(f"Call {func_name}: {body.target_id}")
    manager = _get_notification_manager()
    target = manager.get_alert_target(str(body.target_id))
    if target is None:
        jsonrpc_errors.handle_error_bad_requests(
            module_name,
            func_name,
            (False, f"Alert target not found: {body.target_id}"),
        )
    return _target_to_response(target)


@alerts_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[
        jsonrpc_errors.BadRequestError,
        jsonrpc_errors.InternalServerError,
    ],
)
def get_alert_targets(
    body: schemas.GetAlertTargetsRequest | None = None,
    query: dict | None = None,
    auth_data: dict | None = Depends(auth),
) -> list[schemas.AlertTargetResponse] | schemas.PaginatedResponse:
    """Get alert notification targets.

    Args:
        body: get alert targets request with optional filter dict
        query: dict containing optional filters, pagination, and sort
        auth_data: authentication data

    Returns:
        list of alert target responses, or PaginatedResponse
    """
    func_name = "get_alert_targets"
    logger.info(f"Call {func_name}")
    filters, pagination, sort, search = parse_query(query)
    if not filters and body:
        filters = body.filters
    manager = _get_notification_manager()
    targets = manager.get_alert_targets(filters=filters)
    items = [_target_to_response(t) for t in targets]
    if search:
        items = apply_memory_search(items, search, ["name", "target_type"])
    if sort:
        items = apply_memory_sort(items, sort)
    if pagination:
        return paginate_list(items, pagination.page, pagination.page_size)
    return items


@alerts_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[
        jsonrpc_errors.BadRequestError,
        jsonrpc_errors.InternalServerError,
    ],
)
def delete_alert_targets(
    body: schemas.DeleteAlertTargetsRequest,
    auth_data: dict | None = Depends(auth),
) -> schemas.DeleteAlertTargetsResponse:
    """Delete alert notification targets (batch).

    Args:
        body: delete alert targets request
        auth_data: authentication data

    Returns:
        Per-target deletion results
    """
    func_name = "delete_alert_targets"
    logger.info(f"Call {func_name}: {body.target_ids}")
    manager = _get_notification_manager()
    target_ids = list(dict.fromkeys(str(tid) for tid in body.target_ids))
    results = []
    for target_id in target_ids:
        success, error = manager.delete_alert_target(target_id)
        results.append(
            schemas.DeleteAlertTargetResponseItem(
                target_id=target_id,
                success=success,
                error=error if not success else None,
            )
        )
    return schemas.DeleteAlertTargetsResponse(results=results)


@alerts_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[
        jsonrpc_errors.BadRequestError,
        jsonrpc_errors.InternalServerError,
    ],
)
def test_alert_target(
    body: schemas.TestAlertTargetRequest,
    auth_data: dict | None = Depends(auth),
) -> schemas.TestAlertTargetResponse:
    """Send a test notification to an alert target or ad-hoc config.

    With only ``target_id`` the stored target is tested. When
    ``target_type`` and ``config`` are supplied, the submitted
    configuration (e.g. the currently edited form) is tested instead;
    masked secrets are resolved from the stored target when
    ``target_id`` is also provided.

    Args:
        body: test alert target request
        auth_data: authentication data

    Returns:
        Test result with error message on failure
    """
    func_name = "test_alert_target"
    logger.info(f"Call {func_name}: {body.target_id}")
    manager = _get_notification_manager()
    if body.target_type is not None or body.config is not None:
        target_data = {
            "target_type": body.target_type,
            "config": body.config or {},
            "template": body.template,
            "subject_template": body.subject_template,
        }
        success, error = manager.test_alert_target_config(
            target_data,
            target_id=str(body.target_id) if body.target_id else None,
        )
        return schemas.TestAlertTargetResponse(success=success, error=error)
    if body.target_id is None:
        jsonrpc_errors.handle_error_bad_requests(
            module_name,
            func_name,
            (False, "target_id or target_type+config is required"),
        )
    success, error = manager.test_alert_target(str(body.target_id))
    return schemas.TestAlertTargetResponse(success=success, error=error)


# ==================== Alertmanager webhook ====================


@alerts_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[jsonrpc_errors.InternalServerError],
)
def receive_alertmanager_webhook(
    body: schemas.ReceiveAlertmanagerWebhookRequest,
    auth_data: dict | None = Depends(auth),
) -> schemas.ReceiveAlertmanagerWebhookResponse:
    """Dispatch an Alertmanager webhook payload to enabled targets.

    This JSON-RPC variant is for trusted/internal callers. Alertmanager
    itself posts to the REST endpoint ``POST /v1/alerts/webhook``,
    which shares the same dispatching logic.

    Args:
        body: request wrapping the Alertmanager webhook payload
        auth_data: authentication data

    Returns:
        Dispatch counters and per-target results
    """
    func_name = "receive_alertmanager_webhook"
    logger.info(f"Call {func_name}")
    manager = _get_notification_manager()
    result = manager.dispatch_alertmanager_payload(body.payload)
    return schemas.ReceiveAlertmanagerWebhookResponse(**result)
