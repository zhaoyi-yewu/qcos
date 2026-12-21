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

"""JSON-RPC routes for reverse-proxy upstream status checks.

The :func:`list_proxies` and :func:`get_proxy` methods probe registered
entries in :data:`wy_qcos.api.posiq.routes_rest.proxy_registry.PROXY_TARGETS`
and return per-target status snapshots so WebUI can render which upstream
services (Prometheus, Alertmanager, ...) are reachable.
"""

import logging
import time

import httpx
from fastapi import Depends, Request

from wy_qcos.api import schemas
from wy_qcos.api.posiq.routes_jsonrpc import errors as jsonrpc_errors
from wy_qcos.api.posiq.routes_jsonrpc.routes import (
    BASE_ENDPOINT,
    metrics_api_v1,
)
from wy_qcos.api.posiq.routes_rest.proxy_registry import (
    PROXY_TARGETS,
    ProxyTarget,
)
from wy_qcos.common.constant import Constant

from .dependencies.authentication import auth

logger = logging.getLogger(__name__)
module_name = "PROXY"

# Health-probe timeout (seconds). Kept short on purpose: this RPC is
# polled by WebUI on a timer and must fail fast when an upstream is
# unreachable.
_PROBE_TIMEOUT = httpx.Timeout(connect=2.0, read=3.0, write=2.0, pool=1.0)


async def _probe_one(
    client: httpx.AsyncClient,
    base_url: str,
    health_path: str,
) -> tuple[bool, int | None, str]:
    """Probe a single upstream health endpoint.

    Args:
        client: Shared httpx AsyncClient.
        base_url: Upstream base URL, e.g. ``http://127.0.0.1:9090``.
        health_path: Lightweight probe path, e.g. ``/-/healthy``.

    Returns:
        ``(healthy, latency_ms, detail)`` tuple. ``latency_ms`` is
        ``None`` when the probe failed; ``detail`` carries a short
        human-readable reason when ``healthy`` is False.
    """
    url = f"{base_url.rstrip('/')}{health_path}"
    started = time.monotonic()
    try:
        resp = await client.get(url, timeout=_PROBE_TIMEOUT)
        latency_ms = int((time.monotonic() - started) * 1000)
        # Treat any 2xx as healthy. 3xx/4xx/5xx indicate the upstream
        # is reachable but misbehaving; classify as offline so WebUI
        # can surface the issue.
        if 200 <= resp.status_code < 300:
            return True, latency_ms, ""
        return False, latency_ms, f"upstream returned {resp.status_code}"
    except httpx.TimeoutException as e:
        return False, None, f"timeout: {type(e).__name__}"
    except httpx.TransportError as e:
        return False, None, f"connect error: {e}"
    except Exception as e:  # pragma: no cover - defensive
        return False, None, f"unexpected: {type(e).__name__}: {e}"


async def _get_proxy_item(
    client: httpx.AsyncClient,
    target: ProxyTarget,
) -> schemas.ProxyHealthItem:
    """Build the status snapshot for one registered proxy target."""
    mount_path = f"{BASE_ENDPOINT}/proxy/{target.path_segment}"
    try:
        base_url = target.config_getter()
    except Exception as e:
        return schemas.ProxyHealthItem(
            name=target.path_segment,
            path=mount_path,
            base_url="",
            enabled=False,
            healthy=False,
            status="disabled",
            latency_ms=None,
            detail=f"config error: {e}",
        )

    if not base_url:
        return schemas.ProxyHealthItem(
            name=target.path_segment,
            path=mount_path,
            base_url="",
            enabled=False,
            healthy=False,
            status="disabled",
            latency_ms=None,
            detail="base_url not configured",
        )

    healthy, latency_ms, detail = await _probe_one(
        client, base_url, target.health_path
    )
    return schemas.ProxyHealthItem(
        name=target.path_segment,
        path=mount_path,
        base_url=base_url,
        enabled=True,
        healthy=healthy,
        status="online" if healthy else "offline",
        latency_ms=latency_ms,
        detail=detail,
    )


async def _get_proxy_items(
    request: Request,
    targets: list[ProxyTarget],
) -> list[schemas.ProxyHealthItem]:
    """Probe the selected targets and release any temporary HTTP client."""
    client = getattr(request.app.state, "http_client", None)
    own_client: httpx.AsyncClient | None = None
    if client is None:
        own_client = httpx.AsyncClient(follow_redirects=False)
        client = own_client

    try:
        return [await _get_proxy_item(client, target) for target in targets]
    finally:
        if own_client is not None:
            await own_client.aclose()


@metrics_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[jsonrpc_errors.InternalServerError],
)
async def list_proxies(
    request: Request,
    body: schemas.ListProxiesRequest | None = None,
    auth_data: dict | None = Depends(auth),
) -> schemas.ListProxiesResponse:
    """List status for all reverse-proxy upstream services.

    Each registered proxy target is probed at its configured
    ``health_path``. Targets with an empty ``base_url`` are reported as
    ``disabled``.

    Args:
        request: FastAPI request (used to access the shared http client
            on ``app.state.http_client``).
        body: List proxies request (empty)
        auth_data: Authentication data

    Returns:
        List proxies response with per-target status entries.
    """
    func_name = "list_proxies"
    logger.info(f"Call {func_name}")

    try:
        items = await _get_proxy_items(request, PROXY_TARGETS)
        return schemas.ListProxiesResponse(targets=items)
    except Exception as e:
        logger.error(f"Failed to list proxies: {e}")
        return jsonrpc_errors.handle_error_internal_server(
            module_name, func_name, (False, str(e))
        )


@metrics_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[
        jsonrpc_errors.NotFoundError,
        jsonrpc_errors.InternalServerError,
    ],
)
async def get_proxy(
    request: Request,
    body: schemas.GetProxyRequest,
    auth_data: dict | None = Depends(auth),
) -> schemas.GetProxyResponse:
    """Get status for one reverse-proxy upstream service by name.

    Args:
        request: FastAPI request (used to access the shared http client
            on ``app.state.http_client``).
        body: Get proxy request containing the proxy name
        auth_data: Authentication data

    Returns:
        Status details for the selected proxy target.
    """
    func_name = "get_proxy"
    logger.info(f"Call {func_name}: {body}")

    target = next(
        (item for item in PROXY_TARGETS if item.path_segment == body.name),
        None,
    )
    if target is None:
        jsonrpc_errors.handle_error_not_found(
            module_name,
            func_name,
            (False, f"Proxy: '{body.name}' is not found"),
        )
        # Unreachable: handle_error_not_found() always raises for a
        # failed result. The explicit raise narrows target for mypy.
        raise RuntimeError("unreachable")

    try:
        items = await _get_proxy_items(request, [target])
        return schemas.GetProxyResponse(**items[0].model_dump())
    except Exception as e:
        logger.error(f"Failed to get proxy: {e}")
        return jsonrpc_errors.handle_error_internal_server(
            module_name, func_name, (False, str(e))
        )
