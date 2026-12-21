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

from pydantic import BaseModel, Field


class ListWorkersRequest(BaseModel):
    """List Workers Request.

    Pydantic Model for List Workers Request.
    """


class WorkerInfo(BaseModel):
    """Worker Info.

    Pydantic Model for single prefect worker info.
    """

    # worker name
    worker_name: str = Field(..., description="Worker name")
    # work pool name
    work_pool: str = Field(..., description="Work pool name")
    # device name parsed from worker name / work pool
    device_name: str = Field("", description="Device name")
    # worker status (e.g. ONLINE, OFFLINE)
    worker_status: str = Field(..., description="Worker status")
    # worker process pid, may be None
    pid: int | None = Field(None, description="Worker process pid")


class ListWorkersResponse(BaseModel):
    """List Workers Response.

    Pydantic Model for List Workers Response.
    """

    # list of workers
    workers: list[WorkerInfo] = Field(
        default_factory=list,
        description="List of prefect workers",
    )


class GetWorkerRequest(BaseModel):
    """Get Worker Request.

    Pydantic Model for Get Worker Request.
    """

    # worker name
    worker_name: str = Field(..., min_length=1, description="Worker name")


class GetWorkerResponse(WorkerInfo):
    """Get Worker Response.

    Pydantic Model for Get Worker Response.
    """


class ListWorkPoolsRequest(BaseModel):
    """List Work Pools Request.

    Pydantic Model for List Work Pools Request.
    """


class GetWorkPoolsRequest(BaseModel):
    """Get Work Pools Request.

    Pydantic Model for Get Work Pools Request.
    """

    # work pool names
    work_pool_names: list[str] = Field(
        ..., min_length=1, description="Work pool names"
    )


class WorkQueueInfo(BaseModel):
    """Work Queue Info.

    Pydantic Model for a single Prefect work queue.
    """

    # queue name
    queue_name: str = Field(..., description="Work queue name")
    # queue concurrency limit; None means unlimited
    concurrency_limit: int | None = Field(
        None, description="Work queue concurrency limit"
    )
    # queue priority; lower values have higher priority
    priority: int = Field(..., description="Work queue priority")
    # queue status
    status: str | None = Field(None, description="Work queue status")
    # whether the queue accepts new work
    enable: bool = Field(..., description="Whether the work queue is enabled")
    # queue health from the Prefect status endpoint
    healthy: bool | None = Field(None, description="Work queue health")
    # number of late flow runs
    late_runs_count: int | None = Field(
        None, description="Number of late flow runs"
    )


class WorkPoolInfo(BaseModel):
    """Work Pool Info.

    Pydantic Model for a single Prefect work pool.
    """

    # work pool name
    work_pool_name: str = Field(..., description="Work pool name")
    # QCOS work pool type parsed from the name prefix
    work_pool_type: str = Field(
        ..., description="QCOS work pool type: dev, mon, mgr, vdev, or unknown"
    )
    # work pool infrastructure type reported by Prefect
    work_pool_infra_type: str = Field(
        ...,
        description=(
            "Infrastructure type reported by Prefect, such as process"
        ),
    )
    # pool concurrency limit; None means unlimited
    concurrency_limit: int | None = Field(
        None, description="Work pool concurrency limit"
    )
    # pool status
    status: str | None = Field(None, description="Work pool status")
    # pool health derived from its Prefect status
    healthy: bool | None = Field(None, description="Work pool health")
    # whether the pool accepts new work
    enable: bool = Field(..., description="Whether the work pool is enabled")
    # names of all queues in this pool
    queue_names: list[str] = Field(
        default_factory=list, description="Work queue names"
    )
    # detailed queue information
    queues: list[WorkQueueInfo] = Field(
        default_factory=list, description="Work queue details"
    )


class ListWorkPoolsResponse(BaseModel):
    """List Work Pools Response.

    Pydantic Model for List Work Pools Response.
    """

    # list of work pools
    work_pools: list[WorkPoolInfo] = Field(
        default_factory=list, description="List of Prefect work pools"
    )


class GetWorkPoolsResponse(ListWorkPoolsResponse):
    """Get Work Pools Response.

    Pydantic Model for Get Work Pools Response.
    """


class RestartWorkerRequest(BaseModel):
    """Restart Worker Request.

    Pydantic Model for Restart Worker Request.
    """

    # worker name to restart
    worker_name: str = Field(..., description="Worker name to restart")


class RestartWorkerResponse(BaseModel):
    """Restart Worker Response.

    Pydantic Model for Restart Worker Response.
    """

    # whether the restart operation succeeded
    success: bool = Field(..., description="Whether restart succeeded")
    # detail message
    message: str = Field(..., description="Detail message")
    # worker name
    worker_name: str = Field(..., description="Worker name")
