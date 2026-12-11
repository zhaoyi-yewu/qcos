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

"""REST endpoint receiving Alertmanager webhook notifications.

Alertmanager posts its native webhook JSON payload, which is not a
JSON-RPC envelope, so this endpoint is a plain REST route. It shares
the dispatching logic with the ``receive_alertmanager_webhook``
JSON-RPC method of the ``/v1/alerts`` group.
"""

import hmac
import json
import logging

from fastapi import APIRouter, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from wy_qcos.common.config import Config
from wy_qcos.task_manager import scheduler

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/alerts", tags=["alerts"])

MAX_WEBHOOK_BODY_BYTES = 5 * 1024 * 1024
LOOPBACK_HOSTS = {"127.0.0.1", "::1", "localhost"}
# Name of the HTTP header carrying the optional shared webhook secret.
WEBHOOK_HEADER_NAME = "x-qcos-alert-token"


def _check_caller(request: Request) -> JSONResponse | None:
    """Check loopback origin and the optional shared webhook token.

    Args:
        request: incoming FastAPI request

    Returns:
        An error response when the caller is rejected, else None.
    """
    if Config.ALERTS.WEBHOOK_LOCAL_ONLY:
        client_host = request.client.host if request.client else ""
        if client_host not in LOOPBACK_HOSTS:
            logger.warning(
                f"Rejected alert webhook from non-loopback host: {client_host}"
            )
            return JSONResponse(
                status_code=403,
                content={
                    "status": "error",
                    "error": "Alert webhook only accepts loopback calls",
                },
            )
    expected_token = Config.ALERTS.WEBHOOK_TOKEN
    if expected_token:
        token = request.headers.get(WEBHOOK_HEADER_NAME, "")
        if not token:
            # Alertmanager http_config has no arbitrary-header support;
            # it can send the shared secret as
            # "Authorization: <type> <credentials>".
            authorization = request.headers.get("authorization", "")
            token = authorization.rsplit(" ", 1)[-1] if authorization else ""
        if not hmac.compare_digest(token, expected_token):
            logger.warning("Rejected alert webhook with invalid token")
            return JSONResponse(
                status_code=401,
                content={"status": "error", "error": "Invalid token"},
            )
    return None


@router.post("/webhook")
async def receive_alert_webhook(request: Request) -> JSONResponse:
    """Receive an Alertmanager webhook and dispatch notifications.

    Args:
        request: request carrying the Alertmanager JSON payload

    Returns:
        JSON response with delivered/failed notification counters.
    """
    reject = _check_caller(request)
    if reject is not None:
        return reject

    body = await request.body()
    if len(body) > MAX_WEBHOOK_BODY_BYTES:
        return JSONResponse(
            status_code=413,
            content={"status": "error", "error": "Payload too large"},
        )
    try:
        payload = json.loads(body or b"{}")
    except json.JSONDecodeError as e:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "error": f"Invalid JSON: {e}"},
        )
    if not isinstance(payload, dict):
        return JSONResponse(
            status_code=400,
            content={
                "status": "error",
                "error": "Payload must be a JSON object",
            },
        )

    manager = scheduler.get_notification_manager()
    if manager is None:
        return JSONResponse(
            status_code=503,
            content={
                "status": "error",
                "error": "Notification manager not initialized",
            },
        )
    alerts = payload.get("alerts") or []
    logger.info(
        f"Received Alertmanager webhook: status="
        f"{payload.get('status')}, alerts={len(alerts)}"
    )
    result = await run_in_threadpool(
        manager.dispatch_alertmanager_payload, payload
    )
    return JSONResponse(
        status_code=200,
        content={
            "status": "success",
            "delivered": result["delivered"],
            "failed": result["failed"],
        },
    )
