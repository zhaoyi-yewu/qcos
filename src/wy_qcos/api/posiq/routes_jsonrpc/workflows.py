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

from fastapi import Depends, Request
from prefect.exceptions import ObjectNotFound

from wy_qcos.api import schemas
from wy_qcos.api.posiq.routes_jsonrpc import errors as jsonrpc_errors
from wy_qcos.api.posiq.routes_jsonrpc.routes import workflows_api_v1
from wy_qcos.common.constant import Constant
from wy_qcos.common.pagination import (
    apply_memory_filters,
    apply_memory_search,
    apply_memory_sort,
    paginate_list,
    parse_query,
)
from .dependencies.authentication import auth

logger = logging.getLogger(__name__)
module_name = "WORKFLOW"


@workflows_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[jsonrpc_errors.BadRequestError],
)
def list_workers(
    request: Request,
    body: schemas.ListWorkersRequest | None = None,
    query: dict | None = None,
    auth_data: dict | None = Depends(auth),
) -> schemas.ListWorkersResponse | schemas.PaginatedResponse:
    """List all prefect workers with name and status.

    Args:
        request: fastapi request
        body: list workers request
        query: optional filters, pagination, sort, and search
        auth_data: auth data

    Returns:
        list workers response, or PaginatedResponse when pagination
        is provided
    """
    func_name = "list_workers"
    logger.info(f"Call {func_name}: body={body}, query={query}")

    filters, pagination, sort, search = parse_query(query)
    task_manager = getattr(request.app.state, "_task_manager", None)
    if not task_manager:
        err = jsonrpc_errors.BadRequestError(
            data={"details": "task manager is not initialized"}
        )
        err.MESSAGE = f"[{module_name}] Failed to {func_name}"
        raise err

    workers = task_manager.list_workers()
    if filters:
        workers = apply_memory_filters(workers, filters)
    if search:
        workers = apply_memory_search(
            workers, search, ["worker_name", "work_pool", "device_name"]
        )
    if sort:
        workers = apply_memory_sort(workers, sort)
    if pagination:
        return paginate_list(workers, pagination.page, pagination.page_size)
    return schemas.ListWorkersResponse.model_validate({"workers": workers})


@workflows_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[jsonrpc_errors.BadRequestError, jsonrpc_errors.NotFoundError],
)
def get_worker(
    request: Request,
    body: schemas.GetWorkerRequest,
    auth_data: dict | None = Depends(auth),
) -> schemas.GetWorkerResponse:
    """Get a single Prefect worker by worker name.

    Args:
        request: fastapi request
        body: get worker request
        auth_data: auth data

    Returns:
        get worker response
    """
    func_name = "get_worker"
    logger.info(f"Call {func_name}: {body}")

    task_manager = getattr(request.app.state, "_task_manager", None)
    if not task_manager:
        err = jsonrpc_errors.BadRequestError(
            data={"details": "task manager is not initialized"}
        )
        err.MESSAGE = f"[{module_name}] Failed to {func_name}"
        raise err

    worker = task_manager.get_worker(body.worker_name)
    if worker is None:
        jsonrpc_errors.handle_error_not_found(
            module_name,
            func_name,
            (False, f"Worker '{body.worker_name}' is not found"),
        )
    return schemas.GetWorkerResponse.model_validate(worker)


@workflows_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[jsonrpc_errors.BadRequestError],
)
def list_work_pools(
    request: Request,
    body: schemas.ListWorkPoolsRequest | None = None,
    query: dict | None = None,
    auth_data: dict | None = Depends(auth),
) -> schemas.ListWorkPoolsResponse | schemas.PaginatedResponse:
    """List Prefect work pools with concurrency and queue details.

    Args:
        request: fastapi request
        body: list work pools request
        query: optional filters, pagination, sort, and search
        auth_data: auth data

    Returns:
        list work pools response, or a paginated response
    """
    func_name = "list_work_pools"
    logger.info(f"Call {func_name}: body={body}, query={query}")

    filters, pagination, sort, search = parse_query(query)
    task_manager = getattr(request.app.state, "_task_manager", None)
    if not task_manager:
        err = jsonrpc_errors.BadRequestError(
            data={"details": "task manager is not initialized"}
        )
        err.MESSAGE = f"[{module_name}] Failed to {func_name}"
        raise err

    work_pools = task_manager.list_work_pools()
    if filters:
        work_pools = apply_memory_filters(work_pools, filters)
    if search:
        work_pools = apply_memory_search(
            work_pools,
            search,
            ["work_pool_name", "work_pool_type", "status"],
        )
    if sort:
        work_pools = apply_memory_sort(work_pools, sort)
    if pagination:
        return paginate_list(work_pools, pagination.page, pagination.page_size)
    return schemas.ListWorkPoolsResponse.model_validate({
        "work_pools": work_pools
    })


@workflows_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[jsonrpc_errors.BadRequestError, jsonrpc_errors.NotFoundError],
)
def get_work_pools(
    request: Request,
    body: schemas.GetWorkPoolsRequest,
    auth_data: dict | None = Depends(auth),
) -> schemas.GetWorkPoolsResponse:
    """Get selected Prefect work pools with queue details.

    Args:
        request: fastapi request
        body: get work pools request
        auth_data: auth data

    Returns:
        get work pools response
    """
    func_name = "get_work_pools"
    logger.info(f"Call {func_name}: {body}")

    task_manager = getattr(request.app.state, "_task_manager", None)
    if not task_manager:
        err = jsonrpc_errors.BadRequestError(
            data={"details": "task manager is not initialized"}
        )
        err.MESSAGE = f"[{module_name}] Failed to {func_name}"
        raise err

    try:
        work_pools = task_manager.get_work_pools(body.work_pool_names)
    except ObjectNotFound as exc:
        jsonrpc_errors.handle_error_not_found(
            module_name, func_name, (False, str(exc))
        )
    return schemas.GetWorkPoolsResponse.model_validate({
        "work_pools": work_pools
    })


@workflows_api_v1.method(
    tags=[module_name.lower()],
    openapi_extra={"allowed_roles": [Constant.ROLE_ADMIN]},
    errors=[jsonrpc_errors.BadRequestError, jsonrpc_errors.NotFoundError],
)
def restart_worker(
    request: Request,
    body: schemas.RestartWorkerRequest,
    auth_data: dict | None = Depends(auth),
) -> schemas.RestartWorkerResponse:
    """Restart a single prefect worker by worker name.

    Args:
        request: fastapi request
        body: restart worker request
        auth_data: auth data

    Returns:
        restart worker response
    """
    func_name = "restart_worker"
    logger.info(f"Call {func_name}: {body}")

    worker_name = body.worker_name
    if not worker_name:
        err = jsonrpc_errors.BadRequestError(
            data={"details": "worker_name must not be empty"}
        )
        err.MESSAGE = f"[{module_name}] Failed to {func_name}"
        raise err

    task_manager = getattr(request.app.state, "_task_manager", None)
    if not task_manager:
        err = jsonrpc_errors.BadRequestError(
            data={"details": "task manager is not initialized"}
        )
        err.MESSAGE = f"[{module_name}] Failed to {func_name}"
        raise err

    success, message = task_manager.restart_worker(worker_name)
    return schemas.RestartWorkerResponse.model_validate({
        "success": success,
        "message": message,
        "worker_name": worker_name,
    })
