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

"""Register QCOS MCP tools onto a pydantic-ai Agent.

Wraps the existing MCP server tool functions with pydantic-ai's
@agent.tool decorator, injecting auth context via AiDeps. `@agent.tool`
(not `@agent.tool_plain`) is required because every tool takes a
RunContext parameter to reach AiDeps; pydantic-ai rejects RunContext
annotations on plain tools.
"""

import asyncio
import logging
from pathlib import Path

from pydantic_ai import Agent, RunContext

from wy_qcos.ai.deps import (
    AiDeps,
    extract_backend_from_message,
    extract_shots_from_message,
)
from wy_qcos.api.mcp import mcp_server
from wy_qcos.common.config import Config

logger = logging.getLogger(__name__)


def register_mcp_tools(agent: Agent[AiDeps, str]) -> None:
    """Register all QCOS MCP tools onto a pydantic-ai Agent."""

    @agent.tool
    async def qcos_list_devices(
        ctx: RunContext[AiDeps], details: bool = True
    ) -> str:
        """List all available quantum computing devices.

        Args:
            ctx: Run context with injected dependencies.
            details: If True, include full physical parameters. If False,
                return only summary fields to reduce the response size.
        """
        with ctx.deps.auth_context():
            return await mcp_server.qcos_list_devices(details=details)

    @agent.tool
    async def qcos_get_job_status(ctx: RunContext[AiDeps], job_id: str) -> str:
        """Get the real status of a specific quantum job.

        ``job_id`` must exactly match an ID returned by qcos_submit_job or
        qcos_list_jobs. Never invent an ID or a status. If this tool fails
        or returns no status, report that fact instead of guessing.
        """
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_job_status(job_id)

    @agent.tool
    async def qcos_list_jobs(
        ctx: RunContext[AiDeps],
        job_status: str = "",
        backend: str = "",
        page_size: int = 20,
        page_num: int = 1,
    ) -> str:
        """List quantum jobs with optional status and backend filters."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_list_jobs(
                job_status=job_status,
                backend=backend,
                page_size=page_size,
                page_num=page_num,
            )

    @agent.tool
    async def qcos_get_system_health(ctx: RunContext[AiDeps]) -> str:
        """Get QCOS system health status."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_system_health()

    @agent.tool
    async def qcos_get_current_user(ctx: RunContext[AiDeps]) -> str:
        """Get current authenticated user info."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_current_user()

    @agent.tool
    async def qcos_login(
        ctx: RunContext[AiDeps], username: str, password: str
    ) -> str:
        """Authenticate to QCOS without returning the access token.

        WebUI requests continue to use their current request auth context.
        Never disclose or log the supplied password.
        """
        with ctx.deps.auth_context():
            return await mcp_server.qcos_login(
                username=username, password=password
            )

    @agent.tool
    async def qcos_get_version(
        ctx: RunContext[AiDeps], details: bool = True
    ) -> str:
        """Get QCOS version, components, and optional capability details."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_version(details=details)

    @agent.tool
    async def qcos_submit_job(
        ctx: RunContext[AiDeps],
        source_code: list[str],
        code_type: str = "qasm",
        backend: str = "",
        flavor_id: str = "",
        extra_specs: dict | None = None,
        shots: int = 1024,
        job_name: str = "",
        description: str = "",
        transpiler: str = "",
        dry_run: bool = False,
        job_priority: int = 5,
    ) -> str:
        """Actually submit a quantum computing job to QCOS.

        This is the only tool that creates a new job. It must be called
        before claiming submission success. Use only the non-empty job_id
        returned by this tool; never generate, guess, complete, or replace
        it with an example, random, or historical ID. On error, timeout, or
        an unconfirmed job_id, report failure or uncertainty and do not
        fabricate status or results.

        Args:
            ctx: Run context with injected dependencies.
            source_code: Required list of complete QASM strings. Each item is
                one complete QASM program. Never pass a bare string or split
                lines or characters into separate list items.
            code_type: Use "qasm2" for OPENQASM 2.0 text, "qasm3" for
                QASM 3 text, or the device-supported generic "qasm".
            backend: Existing QCOS device name. Mutually exclusive with
                flavor_id.
            flavor_id: Flavor UUID for auto scheduling. Mutually exclusive
                with backend.
            extra_specs: Optional scheduling overrides used with flavor_id.
            shots: Number of measurement shots.
            job_name: Optional job name.
            description: Optional job description.
            transpiler: Optional transpiler name; empty uses device default.
            dry_run: Submit in dry-run mode; never present its output as
                real device execution results.
            job_priority: Priority from 1 (highest) to 10 (lowest).

        Returns:
            JSON string containing the server-confirmed job_id and job data.
        """
        # Explicit user settings take precedence over model defaults or
        # omissions. A supplied flavor remains mutually exclusive with backend.
        user_message = getattr(ctx.deps, "user_message", "")
        requested_backend = extract_backend_from_message(user_message)
        if requested_backend and not flavor_id:
            backend = requested_backend
        requested_shots = extract_shots_from_message(user_message)
        if requested_shots is not None:
            shots = requested_shots
        with ctx.deps.auth_context():
            return await mcp_server.qcos_submit_job(
                source_code=source_code,
                code_type=code_type,
                backend=backend,
                flavor_id=flavor_id,
                extra_specs=extra_specs,
                shots=shots,
                job_name=job_name,
                description=description,
                transpiler=transpiler,
                dry_run=dry_run,
                job_priority=job_priority,
            )

    @agent.tool
    async def qcos_get_job_result(ctx: RunContext[AiDeps], job_id: str) -> str:
        """Get authoritative results for a really completed quantum job.

        First call qcos_get_job_status with the exact server-returned
        job_id and verify COMPLETED. Only report data present in this
        tool's response. Never invent or theoretically derive results,
        counts, probabilities, or execution times; empty or unavailable
        results must be reported honestly.
        """
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_job_result(job_id)

    @agent.tool
    async def qcos_cancel_jobs(
        ctx: RunContext[AiDeps], job_ids: list[str]
    ) -> str:
        """Cancel one or more quantum jobs."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_cancel_jobs(job_ids)

    @agent.tool
    async def qcos_delete_jobs(
        ctx: RunContext[AiDeps], job_ids: list[str]
    ) -> str:
        """Permanently delete jobs using only real, user-confirmed IDs."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_delete_jobs(job_ids=job_ids)

    @agent.tool
    async def qcos_update_job(
        ctx: RunContext[AiDeps],
        job_id: str,
        job_name: str = "",
        description: str = "",
        job_priority: int = 0,
    ) -> str:
        """Update a real job's name, description, or queued priority."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_update_job(
                job_id=job_id,
                job_name=job_name,
                description=description,
                job_priority=job_priority,
            )

    @agent.tool
    async def qcos_get_device_detail(
        ctx: RunContext[AiDeps], name: str, details: bool = True
    ) -> str:
        """Get real information for a specific quantum device.

        Set details=False to reduce the response to summary fields.
        """
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_device_detail(
                name=name, details=details
            )

    @agent.tool
    async def qcos_get_job_stats(ctx: RunContext[AiDeps]) -> str:
        """Get job statistics grouped by status."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_job_stats()

    @agent.tool
    async def qcos_get_api_stats(ctx: RunContext[AiDeps]) -> str:
        """Get API request statistics."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_api_stats()

    # ------------------------------------------------------------------
    # Read-only resource catalog and system/workflow tools
    # ------------------------------------------------------------------

    @agent.tool
    async def qcos_get_flavors(
        ctx: RunContext[AiDeps],
        flavor_name: str = "",
        flavor_ids: list[str] | None = None,
        page_size: int = 0,
        page_num: int = 1,
    ) -> str:
        """List real QCOS flavors with optional filters and pagination."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_flavors(
                flavor_name=flavor_name,
                flavor_ids=flavor_ids,
                page_size=page_size,
                page_num=page_num,
            )

    @agent.tool
    async def qcos_get_flavor(ctx: RunContext[AiDeps], flavor_id: str) -> str:
        """Get one real QCOS flavor by UUID."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_flavor(flavor_id=flavor_id)

    @agent.tool
    async def qcos_get_device_groups(
        ctx: RunContext[AiDeps],
        group_name: str = "",
        group_ids: list[str] | None = None,
        page_size: int = 0,
        page_num: int = 1,
    ) -> str:
        """List real QCOS device groups with optional filters/pagination."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_device_groups(
                group_name=group_name,
                group_ids=group_ids,
                page_size=page_size,
                page_num=page_num,
            )

    @agent.tool
    async def qcos_get_device_group(
        ctx: RunContext[AiDeps], group_id: str
    ) -> str:
        """Get one real QCOS device group by UUID."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_device_group(group_id=group_id)

    @agent.tool
    async def qcos_get_drivers(ctx: RunContext[AiDeps]) -> str:
        """List real quantum device drivers and their capabilities."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_drivers()

    @agent.tool
    async def qcos_get_driver(ctx: RunContext[AiDeps], name: str) -> str:
        """Get one real quantum device driver by name."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_driver(name=name)

    @agent.tool
    async def qcos_get_transpilers(ctx: RunContext[AiDeps]) -> str:
        """List real transpilers, code types, and option schemas."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_transpilers()

    @agent.tool
    async def qcos_get_transpiler(ctx: RunContext[AiDeps], name: str) -> str:
        """Get one real quantum circuit transpiler by name."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_transpiler(name=name)

    @agent.tool
    async def qcos_get_projects(
        ctx: RunContext[AiDeps],
        project_name: str = "",
        page_size: int = 0,
        page_num: int = 1,
    ) -> str:
        """List projects; the backend enforces administrator authorization."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_projects(
                project_name=project_name,
                page_size=page_size,
                page_num=page_num,
            )

    @agent.tool
    async def qcos_get_project(
        ctx: RunContext[AiDeps], project_id: str
    ) -> str:
        """Get a project; the backend enforces administrator authorization."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_project(project_id=project_id)

    @agent.tool
    async def qcos_ping(ctx: RunContext[AiDeps], message: str = "") -> str:
        """Check QCOS API connectivity with an optional message."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_ping(message=message)

    @agent.tool
    async def qcos_system_info(ctx: RunContext[AiDeps]) -> str:
        """Get job count and component switches; admin may be required."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_system_info()

    @agent.tool
    async def qcos_show_mem(ctx: RunContext[AiDeps]) -> str:
        """Get API process memory/CPU; backend requires administrator."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_show_mem()

    @agent.tool
    async def qcos_get_system_stats(ctx: RunContext[AiDeps]) -> str:
        """Get process and host CPU/memory/disk statistics; admin only."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_system_stats()

    @agent.tool
    async def qcos_list_workers(ctx: RunContext[AiDeps]) -> str:
        """List real Prefect workers; backend requires administrator."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_list_workers()

    @agent.tool
    async def qcos_get_worker(
        ctx: RunContext[AiDeps], worker_name: str
    ) -> str:
        """Get one Prefect worker; backend requires administrator."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_worker(worker_name=worker_name)

    @agent.tool
    async def qcos_list_work_pools(ctx: RunContext[AiDeps]) -> str:
        """List work pools and queues; backend requires administrator."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_list_work_pools()

    @agent.tool
    async def qcos_get_work_pools(
        ctx: RunContext[AiDeps], work_pool_names: list[str]
    ) -> str:
        """Get selected work pools by a non-empty list of names."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_work_pools(
                work_pool_names=work_pool_names
            )

    # ------------------------------------------------------------------
    # Resource, device, user, and system administration tools
    # ------------------------------------------------------------------

    @agent.tool
    async def qcos_create_flavor(
        ctx: RunContext[AiDeps],
        name: str,
        device_groups: list[str],
        description: str = "",
        is_public: bool = True,
        min_qubits: int = 0,
        max_qubits: int = 0,
        gate_fidelity_1q_min: float = 0.0,
        gate_fidelity_2q_min: float = 0.0,
        extra_properties: dict | None = None,
        project_id: str = "",
    ) -> str:
        """Create a flavor after the user explicitly provides its settings."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_create_flavor(
                name=name,
                device_groups=device_groups,
                description=description,
                is_public=is_public,
                min_qubits=min_qubits,
                max_qubits=max_qubits,
                gate_fidelity_1q_min=gate_fidelity_1q_min,
                gate_fidelity_2q_min=gate_fidelity_2q_min,
                extra_properties=extra_properties,
                project_id=project_id,
            )

    @agent.tool
    async def qcos_update_flavor(
        ctx: RunContext[AiDeps],
        flavor_id: str,
        name: str = "",
        description: str = "",
        is_public: bool | None = None,
        min_qubits: int = 0,
        max_qubits: int = 0,
        gate_fidelity_1q_min: float = 0.0,
        gate_fidelity_2q_min: float = 0.0,
        extra_properties: dict | None = None,
        device_groups: list[str] | None = None,
        project_id: str = "",
    ) -> str:
        """Update an existing flavor identified by a real UUID."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_update_flavor(
                flavor_id=flavor_id,
                name=name,
                description=description,
                is_public=is_public,
                min_qubits=min_qubits,
                max_qubits=max_qubits,
                gate_fidelity_1q_min=gate_fidelity_1q_min,
                gate_fidelity_2q_min=gate_fidelity_2q_min,
                extra_properties=extra_properties,
                device_groups=device_groups,
                project_id=project_id,
            )

    @agent.tool
    async def qcos_delete_flavors(
        ctx: RunContext[AiDeps], flavor_ids: list[str]
    ) -> str:
        """Delete user-confirmed flavors by UUID."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_delete_flavors(flavor_ids=flavor_ids)

    @agent.tool
    async def qcos_create_device_group(
        ctx: RunContext[AiDeps],
        name: str,
        device_names: list[str],
        description: str = "",
        is_public: bool = True,
        project_id: str = "",
    ) -> str:
        """Create a device group from explicitly provided device names."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_create_device_group(
                name=name,
                device_names=device_names,
                description=description,
                is_public=is_public,
                project_id=project_id,
            )

    @agent.tool
    async def qcos_update_device_group(
        ctx: RunContext[AiDeps],
        group_id: str,
        name: str = "",
        description: str = "",
        device_names: list[str] | None = None,
        is_public: bool | None = None,
        project_id: str = "",
    ) -> str:
        """Update an existing device group identified by a real UUID."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_update_device_group(
                group_id=group_id,
                name=name,
                description=description,
                device_names=device_names,
                is_public=is_public,
                project_id=project_id,
            )

    @agent.tool
    async def qcos_delete_device_groups(
        ctx: RunContext[AiDeps], group_ids: list[str]
    ) -> str:
        """Delete user-confirmed device groups by UUID."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_delete_device_groups(
                group_ids=group_ids
            )

    @agent.tool
    async def qcos_create_project(
        ctx: RunContext[AiDeps], project_name: str, description: str = ""
    ) -> str:
        """Create a project; backend requires administrator authorization."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_create_project(
                project_name=project_name, description=description
            )

    @agent.tool
    async def qcos_update_project(
        ctx: RunContext[AiDeps],
        project_id: str,
        project_name: str = "",
        description: str = "",
    ) -> str:
        """Update a project by its real UUID; backend requires admin."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_update_project(
                project_id=project_id,
                project_name=project_name,
                description=description,
            )

    @agent.tool
    async def qcos_delete_project(
        ctx: RunContext[AiDeps], project_id: str
    ) -> str:
        """Delete a user-confirmed project; backend requires admin."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_delete_project(project_id=project_id)

    @agent.tool
    async def qcos_set_device(
        ctx: RunContext[AiDeps],
        device_name: str,
        state: str = "",
        enable: bool | None = None,
        max_qubits: str = "",
        available_qubits: str = "",
    ) -> str:
        """Change device state or limits only on explicit user request."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_set_device(
                device_name=device_name,
                state=state,
                enable=enable,
                max_qubits=max_qubits,
                available_qubits=available_qubits,
            )

    @agent.tool
    async def qcos_calibrate_device(
        ctx: RunContext[AiDeps],
        device_name: str,
        method: str,
        options: dict | None = None,
    ) -> str:
        """Trigger real device calibration only on explicit user request."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_calibrate_device(
                device_name=device_name, method=method, options=options
            )

    @agent.tool
    async def qcos_get_calibrate_results(
        ctx: RunContext[AiDeps], device_name: str, method: str
    ) -> str:
        """Get real calibration results for a device and method."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_calibrate_results(
                device_name=device_name, method=method
            )

    @agent.tool
    async def qcos_set_device_options(
        ctx: RunContext[AiDeps],
        device_name: str,
        method: str,
        options: dict | None = None,
    ) -> str:
        """Set device-specific method options on explicit user request."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_set_device_options(
                device_name=device_name, method=method, options=options
            )

    @agent.tool
    async def qcos_get_device_options(
        ctx: RunContext[AiDeps], device_name: str, method: str
    ) -> str:
        """Get real device options for a specific method."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_device_options(
                device_name=device_name, method=method
            )

    @agent.tool
    async def qcos_get_user_mgmt(ctx: RunContext[AiDeps]) -> str:
        """Get authentication mode and password policy; admin only."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_user_mgmt()

    @agent.tool
    async def qcos_set_user_mgmt(
        ctx: RunContext[AiDeps], auth_mode: str
    ) -> str:
        """Change authentication mode only after explicit confirmation."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_set_user_mgmt(auth_mode=auth_mode)

    @agent.tool
    async def qcos_create_user(
        ctx: RunContext[AiDeps],
        user_name: str,
        password: str,
        roles: list[str] | None = None,
        project_id: str = "",
        password_expiry_days: int = 0,
        is_enabled: bool = True,
        is_locked: bool = False,
        description: str = "",
    ) -> str:
        """Create a user without logging or returning the password."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_create_user(
                user_name=user_name,
                password=password,
                roles=roles,
                project_id=project_id,
                password_expiry_days=password_expiry_days,
                is_enabled=is_enabled,
                is_locked=is_locked,
                description=description,
            )

    @agent.tool
    async def qcos_get_user(ctx: RunContext[AiDeps], user_id: str) -> str:
        """Get a user by UUID; backend requires administrator."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_user(user_id=user_id)

    @agent.tool
    async def qcos_get_users(
        ctx: RunContext[AiDeps],
        user_name: str = "",
        page_size: int = 0,
        page_num: int = 1,
    ) -> str:
        """List users with optional filters; backend requires administrator."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_users(
                user_name=user_name, page_size=page_size, page_num=page_num
            )

    @agent.tool
    async def qcos_update_user(
        ctx: RunContext[AiDeps],
        user_id: str,
        roles: list[str] | None = None,
        password_expiry_days: int = 0,
        is_enabled: bool | None = None,
        is_locked: bool | None = None,
        description: str = "",
    ) -> str:
        """Update a user by real UUID on explicit user request."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_update_user(
                user_id=user_id,
                roles=roles,
                password_expiry_days=password_expiry_days,
                is_enabled=is_enabled,
                is_locked=is_locked,
                description=description,
            )

    @agent.tool
    async def qcos_delete_user(
        ctx: RunContext[AiDeps], user_id: str, force: bool = False
    ) -> str:
        """Delete a confirmed user; force cascades related resources."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_delete_user(
                user_id=user_id, force=force
            )

    @agent.tool
    async def qcos_change_password(
        ctx: RunContext[AiDeps],
        user_id: str,
        new_password: str,
        old_password: str = "",
    ) -> str:
        """Change a password without logging or returning either password."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_change_password(
                user_id=user_id,
                new_password=new_password,
                old_password=old_password,
            )

    @agent.tool
    async def qcos_create_role(
        ctx: RunContext[AiDeps],
        role_name: str,
        permissions: list[str] | None = None,
        description: str = "",
    ) -> str:
        """Create a role with explicit permissions; admin only."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_create_role(
                role_name=role_name,
                permissions=permissions,
                description=description,
            )

    @agent.tool
    async def qcos_get_role(ctx: RunContext[AiDeps], role_id: str) -> str:
        """Get a role by UUID; backend requires administrator."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_role(role_id=role_id)

    @agent.tool
    async def qcos_get_roles(
        ctx: RunContext[AiDeps],
        role_name: str = "",
        page_size: int = 0,
        page_num: int = 1,
    ) -> str:
        """List roles with optional filters; backend requires administrator."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_roles(
                role_name=role_name, page_size=page_size, page_num=page_num
            )

    @agent.tool
    async def qcos_update_role(
        ctx: RunContext[AiDeps],
        role_id: str,
        permissions: list[str] | None = None,
        description: str = "",
    ) -> str:
        """Update role permissions or description on explicit request."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_update_role(
                role_id=role_id,
                permissions=permissions,
                description=description,
            )

    @agent.tool
    async def qcos_delete_role(ctx: RunContext[AiDeps], role_id: str) -> str:
        """Delete a user-confirmed role; backend requires administrator."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_delete_role(role_id=role_id)

    @agent.tool
    async def qcos_get_login_logs(
        ctx: RunContext[AiDeps],
        user_id: str = "",
        user_name: str = "",
        start_time: str = "",
        end_time: str = "",
        page_size: int = 0,
        page_num: int = 1,
    ) -> str:
        """Query login logs using at most one user identifier; admin only."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_login_logs(
                user_id=user_id,
                user_name=user_name,
                start_time=start_time,
                end_time=end_time,
                page_size=page_size,
                page_num=page_num,
            )

    @agent.tool
    async def qcos_clear_login_logs(
        ctx: RunContext[AiDeps], user_id: str = "", user_name: str = ""
    ) -> str:
        """Clear confirmed login logs; empty filters clear all logs."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_clear_login_logs(
                user_id=user_id, user_name=user_name
            )

    @agent.tool
    async def qcos_gc_mem(
        ctx: RunContext[AiDeps], generations: int = 2
    ) -> str:
        """Run API process garbage collection only on explicit request."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_gc_mem(generations=generations)

    @agent.tool
    async def qcos_restart_worker(
        ctx: RunContext[AiDeps], worker_name: str
    ) -> str:
        """Restart a confirmed Prefect worker; backend requires admin."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_restart_worker(
                worker_name=worker_name
            )

    @agent.tool
    async def qcos_read_file(
        ctx: RunContext[AiDeps],
        file_path: str,
        max_lines: int = 2000,
        offset: int = 1,
    ) -> str:
        """Read a local source code or documentation file.

        Args:
            ctx: Run context with injected dependencies.
            file_path: Path to the file relative to ``src/wy_qcos/``
                (e.g. ``"ai/agent.py"`` or
                ``"src/wy_qcos/ai/agent.py"`` - both work).
                If the exact path does not exist, a fuzzy search
                across ``src/wy_qcos/`` for a file with the same
                basename is performed, so short names like
                ``"config.py"`` usually resolve correctly.
                Absolute paths and ``..`` traversal are rejected
                for security.
            max_lines: Maximum number of lines to return (default 2000).
                Large files are truncated to prevent token overflow.
            offset: Line number to start reading from (1-based, default 1).

        Returns:
            File content as a string, with line numbers prepended.
        """
        with ctx.deps.auth_context():
            # Catch all validation/IO errors and return them as a
            # string instead of raising. Raising would bubble up to
            # pydantic-ai's tool_execute_error handler and crash the
            # whole SSE stream; returning a message lets the LLM read
            # the error and retry with a more precise path.
            try:
                return await _read_local_file(file_path, max_lines, offset)
            except (ValueError, FileNotFoundError) as e:
                logger.warning(f"qcos_read_file rejected: {e}")
                return (
                    f"ERROR: {e}\n"
                    f"Please retry with a more specific path under "
                    f"src/wy_qcos/ (e.g. 'ai/agent.py' instead of "
                    f"'agent.py')."
                )
            except Exception as e:
                logger.exception("qcos_read_file unexpected error")
                return f"ERROR: failed to read file '{file_path}': {e}"

    # ------------------------------------------------------------------
    # Reverse-proxy (observability) tools
    #
    # Bridge the proxy MCP tools registered on mcp_server so the AI
    # agent can answer questions about logs / metrics / alerts without
    # the WebUI having to expose those endpoints to the user.
    # ------------------------------------------------------------------

    @agent.tool
    async def qcos_proxy_get_health(ctx: RunContext[AiDeps]) -> str:
        """Get health status of all reverse-proxy upstream services.

        Probes Prometheus / Alertmanager / VictoriaLogs via the QCOS
        reverse proxy and returns a per-target status summary.
        """
        with ctx.deps.auth_context():
            return await mcp_server.qcos_proxy_get_health()

    @agent.tool
    async def qcos_get_proxy(ctx: RunContext[AiDeps], name: str) -> str:
        """Get one proxy target's health; backend requires administrator."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_get_proxy(name=name)

    @agent.tool
    async def qcos_proxy_query_metrics(
        ctx: RunContext[AiDeps],
        query: str,
        time: str = "",
        timeout: str = "",
    ) -> str:
        """Run an instant PromQL query against the proxied Prometheus.

        Args:
            ctx: Run context with injected dependencies.
            query: PromQL expression, e.g. ``up`` or
                ``rate(http_requests_total[5m])``.
            time: Optional RFC3339 or Unix timestamp evaluation time.
            timeout: Optional evaluation timeout (e.g. ``30s``).
        """
        with ctx.deps.auth_context():
            return await mcp_server.qcos_proxy_query_metrics(
                query=query, time=time, timeout=timeout
            )

    @agent.tool
    async def qcos_proxy_query_metrics_range(
        ctx: RunContext[AiDeps],
        query: str,
        start: str,
        end: str,
        step: str = "60s",
    ) -> str:
        """Run a range PromQL query against the proxied Prometheus."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_proxy_query_metrics_range(
                query=query, start=start, end=end, step=step
            )

    @agent.tool
    async def qcos_proxy_list_metric_names(ctx: RunContext[AiDeps]) -> str:
        """List all metric names known to the proxied Prometheus."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_proxy_list_metric_names()

    @agent.tool
    async def qcos_proxy_list_alerts(
        ctx: RunContext[AiDeps],
        status: str = "",
        silenced: bool | None = None,
        inhibited: bool | None = None,
    ) -> str:
        """List current alerts from the proxied Alertmanager.

        Args:
            ctx: Run context with injected dependencies.
            status: Optional filter: ``firing`` / ``pending`` /
                ``resolved``. Empty means no filter.
            silenced: Optional filter by silenced state.
            inhibited: Optional filter by inhibited state.
        """
        with ctx.deps.auth_context():
            return await mcp_server.qcos_proxy_list_alerts(
                status=status, silenced=silenced, inhibited=inhibited
            )

    @agent.tool
    async def qcos_proxy_list_silences(ctx: RunContext[AiDeps]) -> str:
        """List silence rules from the proxied Alertmanager."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_proxy_list_silences()

    @agent.tool
    async def qcos_proxy_query_logs(
        ctx: RunContext[AiDeps],
        query: str,
        limit: int = 100,
        start: str = "",
        end: str = "",
    ) -> str:
        """Run a LogsQL query against the proxied VictoriaLogs.

        Args:
            ctx: Run context with injected dependencies.
            query: LogsQL expression, e.g. ``_time:1h AND error``.
            limit: Max number of log entries (default 100).
            start: Optional RFC3339 start timestamp.
            end: Optional RFC3339 end timestamp.
        """
        with ctx.deps.auth_context():
            return await mcp_server.qcos_proxy_query_logs(
                query=query, limit=limit, start=start, end=end
            )

    @agent.tool
    async def qcos_proxy_log_tail(
        ctx: RunContext[AiDeps], lines: int = 100
    ) -> str:
        """Fetch the most recent log lines from the proxied VictoriaLogs."""
        with ctx.deps.auth_context():
            return await mcp_server.qcos_proxy_log_tail(lines=lines)


async def _read_local_file(
    file_path: str, max_lines: int = 2000, offset: int = 1
) -> str:
    """Read a local file and return its content with line numbers.

    Security constraints:
    - Only files under the project root directory are accessible.
    - Absolute paths are rejected.
    - Path traversal (../) is rejected.
    - Only files under src/wy_qcos/ are allowed.

    When the exact path does not exist, a fuzzy search is performed
    across src/wy_qcos/ for a file whose name matches the provided
    path's basename. If exactly one match is found it is used;
    otherwise an error listing the candidates is raised.
    """
    # Resolve source directory from config (src/wy_qcos/)
    src_dir = Path(Config.PROJECT_SRC_DIR).resolve()

    # Reject absolute paths and path traversal
    if Path(file_path).is_absolute():
        raise ValueError(f"Absolute paths are not allowed: {file_path}")
    if ".." in file_path:
        raise ValueError(f"Path traversal is not allowed: {file_path}")

    # Resolve the full path and ensure it's under src/wy_qcos/
    full_path = (src_dir / file_path).resolve()
    try:
        full_path.relative_to(src_dir)
    except ValueError:
        raise ValueError(
            f"File is outside source directory: {file_path}"
        ) from None

    if not full_path.exists():
        # Fuzzy fallback: search for a file with the same basename
        # anywhere under src/wy_qcos/. This lets the AI answer
        # questions like "看一下 config.py 中有哪些参数?" without
        # knowing the exact directory.
        basename = Path(file_path).name
        # Exclude hidden / cache / venv directories (e.g. .pytest_cache)
        # so unrelated boilerplate files don't confuse the fuzzy match.
        _EXCLUDE_PARTS = {
            ".pytest_cache",
            ".git",
            ".ruff_cache",
            "__pycache__",
            ".mypy_cache",
            ".tox",
            "node_modules",
            ".venv",
            "venv",
        }
        matches = sorted(
            m
            for m in src_dir.rglob(basename)
            if not any(part in _EXCLUDE_PARTS for part in m.parts)
        )
        if not matches:
            raise FileNotFoundError(
                f"File not found: {file_path} "
                f"(no file named '{basename}' under src/wy_qcos/)"
            )
        if len(matches) > 1:
            candidates = "\n".join(
                f"  - {m.relative_to(src_dir)}" for m in matches
            )
            raise FileNotFoundError(
                f"File not found: {file_path}. "
                f"Multiple files named '{basename}' exist:\n{candidates}"
            )
        full_path = matches[0]
        rel = full_path.relative_to(src_dir)
        logger.info(f"Fuzzy-matched '{file_path}' to '{rel}'")
    if not full_path.is_file():
        raise ValueError(f"Not a file: {file_path}")

    # Read file content with line numbers
    def _read_sync() -> str:
        with open(full_path, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()

        # Apply offset and max_lines
        start_idx = max(0, offset - 1)
        end_idx = start_idx + max_lines
        selected_lines = lines[start_idx:end_idx]

        # Format with line numbers
        result = []
        for i, line in enumerate(selected_lines, start=start_idx + 1):
            result.append(f"{i:4d} | {line.rstrip()}")

        content = "\n".join(result)
        if end_idx < len(lines):
            content += (
                f"\n... ({len(lines) - end_idx} more lines, "
                f"total {len(lines)})"
            )
        return content

    return await asyncio.to_thread(_read_sync)
