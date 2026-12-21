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

"""Unit tests for mcp_server module."""

import json
from unittest.mock import AsyncMock, patch

import pytest

from wy_qcos.ai.deps import AiDeps
from wy_qcos.common.library import _s
from wy_qcos.api.mcp import mcp_server
from wy_qcos.api.mcp.mcp_server import (
    qcos_get_version,
    qcos_list_devices,
    qcos_get_device_detail,
    qcos_submit_job,
    qcos_list_jobs,
    qcos_get_job_status,
    qcos_get_job_result,
    qcos_cancel_jobs,
    qcos_delete_jobs,
    qcos_update_job,
    qcos_get_flavors,
    qcos_get_drivers,
    qcos_get_transpilers,
    qcos_get_projects,
    qcos_get_current_user,
    qcos_get_system_health,
    qcos_ping,
    qcos_system_info,
    qcos_create_flavor,
    qcos_update_flavor,
    qcos_get_flavor,
    qcos_delete_flavors,
    qcos_create_device_group,
    qcos_update_device_group,
    qcos_get_device_group,
    qcos_get_device_groups,
    qcos_delete_device_groups,
    qcos_set_device,
    qcos_calibrate_device,
    qcos_get_calibrate_results,
    qcos_get_users,
    qcos_get_roles,
    qcos_get_login_logs,
    qcos_clear_login_logs,
    qcos_show_mem,
    qcos_gc_mem,
    qcos_list_workers,
    qcos_restart_worker,
    qcos_get_api_stats,
    qcos_get_job_stats,
    qcos_get_system_stats,
    qcos_get_worker,
    qcos_list_work_pools,
    qcos_get_work_pools,
    qcos_get_driver,
    qcos_get_transpiler,
    qcos_get_project,
    qcos_create_project,
    qcos_update_project,
    qcos_delete_project,
    qcos_get_user,
    qcos_create_user,
    qcos_update_user,
    qcos_delete_user,
    qcos_change_password,
    qcos_get_role,
    qcos_create_role,
    qcos_update_role,
    qcos_delete_role,
    qcos_get_user_mgmt,
    qcos_set_user_mgmt,
    qcos_set_device_options,
    qcos_get_device_options,
)


def test_mcp_server_instructions_forbid_fabricated_job_data():
    """MCP clients receive mandatory job integrity instructions."""
    server = getattr(
        mcp_server.mcp,
        "_lowlevel_server",
        getattr(mcp_server.mcp, "_mcp_server", None),
    )
    instructions = getattr(server, "instructions", "")
    assert "必须实际调用 qcos_submit_job" in instructions
    assert "严禁自行生成、猜测、补全或改写 job_id" in instructions
    assert "qcos_get_job_status" in instructions
    assert "qcos_get_job_result" in instructions
    assert "不得伪造执行过程" in instructions


@pytest.mark.asyncio
async def test_job_tool_descriptions_require_real_backend_data():
    """Tool discovery exposes anti-fabrication rules to external agents."""
    tools = await mcp_server.mcp.list_tools()
    descriptions = {tool.name: tool.description or "" for tool in tools}
    assert "performs the real submission" in descriptions["qcos_submit_job"]
    assert "never generate, guess" in descriptions["qcos_submit_job"]
    assert "Never invent an ID" in descriptions["qcos_get_job_status"]
    assert "Never derive alleged job" in descriptions["qcos_get_job_result"]
    expected_read_only = {
        "qcos_get_system_stats",
        "qcos_get_worker",
        "qcos_list_work_pools",
        "qcos_get_work_pools",
        "qcos_get_proxy",
    }
    assert expected_read_only <= descriptions.keys()
    assert len(tools) == 73


class TestMcpToolsNoAuth:
    """Test MCP tools that don't require authentication."""

    @pytest.mark.asyncio
    async def test_qcos_get_version(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"version": "1.8.0", "api_version": "v1"}
            result = await qcos_get_version(details=True)
            data = json.loads(result)
            assert data["version"] == "1.8.0"
            mock_call.assert_called_once_with(
                "/version", "version", {"details": True}
            )

    @pytest.mark.asyncio
    async def test_qcos_get_version_no_details(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"version": "1.8.0"}
            result = await qcos_get_version(details=False)
            data = json.loads(result)
            assert data["version"] == "1.8.0"
            mock_call.assert_called_once_with(
                "/version", "version", {"details": False}
            )

    @pytest.mark.asyncio
    async def test_qcos_ping(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"message": "pong"}
            result = await qcos_ping(message="hello")
            data = json.loads(result)
            assert data["message"] == "pong"

    @pytest.mark.asyncio
    async def test_qcos_system_info(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"total_jobs_count": 42}
            result = await qcos_system_info()
            data = json.loads(result)
            assert data["total_jobs_count"] == 42

    @pytest.mark.asyncio
    async def test_qcos_get_system_health(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"system_healthy": True}
            result = await qcos_get_system_health()
            data = json.loads(result)
            assert data["system_healthy"] is True


class TestMcpToolsWithAuth:
    """Test MCP tools that require authentication."""

    @pytest.mark.asyncio
    async def test_qcos_list_devices(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"dev1": {"alias_name": "Device 1"}}
            result = await qcos_list_devices(details=True)
            data = json.loads(result)
            assert "dev1" in data
            mock_call.assert_called_once_with(
                "/v1/device", "get_devices", {"details": True}
            )

    @pytest.mark.asyncio
    async def test_qcos_get_device_detail(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"name": "dev1", "status": "online"}
            result = await qcos_get_device_detail(name="dev1", details=True)
            data = json.loads(result)
            assert data["name"] == "dev1"
            mock_call.assert_called_once_with(
                "/v1/device", "get_device", {"name": "dev1", "details": True}
            )

    @pytest.mark.asyncio
    async def test_qcos_submit_job(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"job_id": "job-123"}
            result = await qcos_submit_job(
                source_code=["OPENQASM 2.0;"],
                code_type="qasm",
                backend="dev1",
                shots=1024,
            )
            data = json.loads(result)
            assert data["job_id"] == "job-123"
            mock_call.assert_called_once()

    @pytest.mark.asyncio
    async def test_qcos_submit_job_recovers_backend_at_mcp_entry(self):
        """Direct AI MCP calls recover the explicit backend via AiDeps."""
        deps = AiDeps(
            user_id="user-1",
            session_id="session-1",
            user_message=(
                "真实 提交下列量子线路到 qutip_sim , shots=4096\n"
                "制备一个5量子比特的GHZ态并应用QFT"
            ),
        )
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
            return_value={
                "job_id": "job-123",
                "backend": "qutip_sim",
                "shots": 1024,
            },
        ) as mock_call:
            with deps.auth_context():
                await qcos_submit_job(
                    source_code=["OPENQASM 2.0;"],
                    backend="",
                    flavor_id="",
                )
        assert mock_call.await_args.args[2]["backend"] == "qutip_sim"
        assert mock_call.await_args.args[2]["shots"] == 4096

    @pytest.mark.asyncio
    async def test_qcos_submit_job_without_ai_context_keeps_target_empty(self):
        """External MCP calls never infer a backend without AI context."""
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
            return_value={"job_id": "job-123"},
        ) as mock_call:
            await qcos_submit_job(
                source_code=["OPENQASM 2.0;"], backend="", flavor_id=""
            )
        params = mock_call.await_args.args[2]
        assert "backend" not in params
        assert "flavor_id" not in params

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "source_code",
        [
            ["OPENQASM 2.0;\nqreg q[1];"],
            [
                "OPENQASM 2.0;\nqreg q[1];",
                "OPENQASM 2.0;\nqreg q[2];",
            ],
        ],
    )
    async def test_qcos_submit_job_preserves_complete_source_items(
        self, source_code
    ):
        """Every list item remains one complete QASM program."""
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
            return_value={"job_id": "job-123"},
        ) as mock_call:
            await qcos_submit_job(source_code=source_code, backend="qutip_sim")
        assert mock_call.await_args.args[2]["source_code"] == source_code

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "source_code",
        [
            "OPENQASM 2.0;\nqreg q[1];",
            [{"code": "OPENQASM 2.0;"}],
            [{"code": 123}],
            {"code": "OPENQASM 2.0;"},
        ],
    )
    async def test_qcos_submit_job_rejects_non_list_or_non_string_items(
        self, source_code
    ):
        """Bare strings and non-string list items fail before submission."""
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            with pytest.raises(ValueError, match="source_code"):
                await qcos_submit_job(
                    source_code=source_code, backend="qutip_sim"
                )
        mock_call.assert_not_awaited()

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("raw_name", "expected_name"),
        [
            (
                "AI circuit image transcription",
                "AI_circuit_image_transcription",
            ),
            ("线路分析", "ai_job"),
            ("a" * 70, "a" * 64),
        ],
    )
    async def test_qcos_submit_job_normalizes_job_name(
        self, raw_name, expected_name
    ):
        """Model-provided names always satisfy the backend NAME_SCHEMA."""
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
            return_value={"job_id": "job-123"},
        ) as mock_call:
            await qcos_submit_job(
                source_code=["OPENQASM 2.0;"],
                backend="qutip_sim",
                job_name=raw_name,
            )
        params = mock_call.await_args.args[2]
        assert params["job_name"] == expected_name

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "backend_response",
        [
            {},
            {"job_id": ""},
            {"job_id": "   "},
            {"job_id": None},
            {"job_id": 123},
            [],
        ],
    )
    async def test_qcos_submit_job_rejects_unconfirmed_job_id(
        self, backend_response
    ):
        """A malformed response must never be presented as submission."""
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
            return_value=backend_response,
        ):
            with pytest.raises(
                RuntimeError, match="submission could not be confirmed"
            ):
                await qcos_submit_job(
                    source_code=["OPENQASM 2.0;"],
                    backend="dev1",
                )

    @pytest.mark.asyncio
    async def test_qcos_submit_job_propagates_real_submission_failure(self):
        """Backend errors propagate without a substitute ID or result."""
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
            side_effect=RuntimeError("backend unavailable"),
        ):
            with pytest.raises(RuntimeError, match="backend unavailable"):
                await qcos_submit_job(
                    source_code=["OPENQASM 2.0;"],
                    backend="dev1",
                )

    @pytest.mark.asyncio
    async def test_qcos_submit_job_with_flavor(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"job_id": "job-456"}
            result = await qcos_submit_job(
                source_code=["OPENQASM 2.0;"],
                code_type="qasm",
                flavor_id="flavor-123",
                shots=2048,
            )
            data = json.loads(result)
            assert data["job_id"] == "job-456"

    @pytest.mark.asyncio
    async def test_qcos_list_jobs(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"items": [], "total": 0}
            result = await qcos_list_jobs(
                job_status="running",
                backend="qutip_sim",
                page_size=20,
                page_num=3,
            )
            data = json.loads(result)
            assert "items" in data
            mock_call.assert_awaited_once_with(
                "/v1/job",
                "get_jobs",
                None,
                {
                    "filters": {
                        "job_status": "RUNNING",
                        "backend": "qutip_sim",
                    },
                    "pagination": {"page_size": 20, "page": 3},
                },
            )

    @pytest.mark.asyncio
    async def test_qcos_get_job_status(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"job_status": "RUNNING"}
            result = await qcos_get_job_status(job_id="job-123")
            data = json.loads(result)
            assert data["job_status"] == "RUNNING"

    @pytest.mark.asyncio
    async def test_qcos_get_job_result(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"counts": {"0": 512, "1": 512}}
            result = await qcos_get_job_result(job_id="job-123")
            data = json.loads(result)
            assert "counts" in data

    @pytest.mark.asyncio
    async def test_qasm2_image_job_chain_uses_real_server_data(self):
        """QASM2 image requests use real submission, status, and results."""
        source_code = (
            'OPENQASM 2.0;\ninclude "qelib1.inc";\n'
            "qreg q[2];\ncreg c[2];\nh q[0];\ncx q[0],q[1];\n"
            "measure q -> c;"
        )
        real_job_id = "d97a3d26-3f12-4c1f-bb0d-c85a2cb44b98"
        real_results = [{"data": {"counts": {"00": 513, "11": 511}}}]
        backend_responses = [
            {"job_id": real_job_id, "job_status": "QUEUED"},
            {"job_id": real_job_id, "job_status": "RUNNING"},
            {"job_id": real_job_id, "job_status": "COMPLETED"},
            {
                "job_id": real_job_id,
                "job_status": "COMPLETED",
                "results": real_results,
            },
        ]
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
            side_effect=backend_responses,
        ) as mock_call:
            submission = json.loads(
                await qcos_submit_job(
                    source_code=[source_code],
                    code_type="qasm2",
                    backend="qutip_sim",
                    shots=1024,
                )
            )
            job_id = submission["job_id"]
            running = json.loads(await qcos_get_job_status(job_id))
            assert running["job_status"] == "RUNNING"
            completed = json.loads(await qcos_get_job_status(job_id))
            assert completed["job_status"] == "COMPLETED"
            result_data = json.loads(await qcos_get_job_result(job_id))

        assert job_id == real_job_id
        assert result_data["results"] == real_results
        counts = result_data["results"][0]["data"]["counts"]
        assert sum(counts.values()) == 1024
        submit_call = mock_call.await_args_list[0]
        assert submit_call.args == (
            "/v1/job",
            "submit_job",
            {
                "source_code": [source_code],
                "code_type": "qasm2",
                "shots": 1024,
                "job_type": "sampling",
                "dry_run": False,
                "job_priority": 5,
                "backend": "qutip_sim",
            },
        )
        status_calls = mock_call.await_args_list[1:3]
        assert all(
            item.args
            == (
                "/v1/job",
                "get_job_status",
                {"job_id": real_job_id},
            )
            for item in status_calls
        )
        assert mock_call.await_args_list[3].args == (
            "/v1/job",
            "get_job_results",
            {"job_id": real_job_id},
        )

    @pytest.mark.asyncio
    async def test_qcos_cancel_jobs(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"cancelled": ["job-123"]}
            result = await qcos_cancel_jobs(job_ids=["job-123"])
            data = json.loads(result)
            assert "cancelled" in data

    @pytest.mark.asyncio
    async def test_qcos_delete_jobs(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"deleted": ["job-123"]}
            result = await qcos_delete_jobs(job_ids=["job-123"])
            data = json.loads(result)
            assert "deleted" in data

    @pytest.mark.asyncio
    async def test_qcos_get_flavors(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"flavor1": {"name": "flavor1"}}
            result = await qcos_get_flavors(
                flavor_name="flavor1",
                flavor_ids=["flavor-1"],
                page_size=10,
                page_num=2,
            )
            data = json.loads(result)
            assert "flavor1" in data
            mock_call.assert_awaited_once_with(
                "/v1/flavor",
                "get_flavors",
                {
                    "filters": {
                        "flavor_name": "flavor1",
                        "flavor_ids": ["flavor-1"],
                    }
                },
                {"pagination": {"page_size": 10, "page": 2}},
            )

    @pytest.mark.asyncio
    async def test_qcos_get_drivers(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"driver1": {"name": "driver1"}}
            result = await qcos_get_drivers()
            data = json.loads(result)
            assert "driver1" in data

    @pytest.mark.asyncio
    async def test_qcos_get_transpilers(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"cmss": {"alias_name": "CMSS"}}
            result = await qcos_get_transpilers()
            data = json.loads(result)
            assert "cmss" in data

    @pytest.mark.asyncio
    async def test_qcos_get_projects(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"proj1": {"name": "proj1"}}
            result = await qcos_get_projects(
                project_name="proj1", page_size=10, page_num=2
            )
            data = json.loads(result)
            assert "proj1" in data
            mock_call.assert_awaited_once_with(
                "/v1/project",
                "get_projects",
                None,
                {
                    "filters": {"name": "proj1"},
                    "pagination": {"page_size": 10, "page": 2},
                },
            )

    @pytest.mark.asyncio
    async def test_qcos_get_current_user(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"user_name": "admin"}
            result = await qcos_get_current_user()
            data = json.loads(result)
            assert data["user_name"] == "admin"

    @pytest.mark.asyncio
    async def test_qcos_update_job(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {
                "job_id": "job-123",
                "job_name": "new_name",
            }
            result = await qcos_update_job(
                job_id="job-123", job_name="new name"
            )
            data = json.loads(result)
            assert data["job_name"] == "new_name"
            mock_call.assert_called_once_with(
                "/v1/job",
                "update_job",
                {"job_id": "job-123", "job_name": "new_name"},
            )


class TestMcpFlavorTools:
    """Test flavor-related MCP tools."""

    @pytest.mark.asyncio
    async def test_qcos_create_flavor(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {
                "id": "flavor-123",
                "name": "test-flavor",
            }
            result = await qcos_create_flavor(
                name="test-flavor", device_groups=["dg-1"], min_qubits=1
            )
            data = json.loads(result)
            assert data["name"] == "test-flavor"
            mock_call.assert_called_once()

    @pytest.mark.asyncio
    async def test_qcos_update_flavor(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"id": "flavor-123", "name": "updated"}
            result = await qcos_update_flavor(
                flavor_id="flavor-123", name="updated"
            )
            data = json.loads(result)
            assert data["name"] == "updated"

    @pytest.mark.asyncio
    async def test_qcos_get_flavor(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"id": "flavor-123", "name": "test"}
            result = await qcos_get_flavor(flavor_id="flavor-123")
            data = json.loads(result)
            assert data["name"] == "test"

    @pytest.mark.asyncio
    async def test_qcos_delete_flavors(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"deleted": ["flavor-123"]}
            result = await qcos_delete_flavors(flavor_ids=["flavor-123"])
            data = json.loads(result)
            assert "deleted" in data


class TestMcpDeviceGroupTools:
    """Test device group related MCP tools."""

    @pytest.mark.asyncio
    async def test_qcos_create_device_group(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"id": "dg-123", "name": "test-group"}
            result = await qcos_create_device_group(
                name="test-group", device_names=["dev1"]
            )
            data = json.loads(result)
            assert data["name"] == "test-group"

    @pytest.mark.asyncio
    async def test_qcos_update_device_group(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"id": "dg-123", "name": "updated"}
            result = await qcos_update_device_group(
                group_id="dg-123", name="updated"
            )
            data = json.loads(result)
            assert data["name"] == "updated"

    @pytest.mark.asyncio
    async def test_qcos_get_device_group(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"id": "dg-123", "name": "test"}
            result = await qcos_get_device_group(group_id="dg-123")
            data = json.loads(result)
            assert data["name"] == "test"

    @pytest.mark.asyncio
    async def test_qcos_get_device_groups(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"dg-1": {"name": "group1"}}
            result = await qcos_get_device_groups(
                group_name="group1",
                group_ids=["dg-1"],
                page_size=10,
                page_num=2,
            )
            data = json.loads(result)
            assert "dg-1" in data
            mock_call.assert_awaited_once_with(
                "/v1/device_group",
                "get_device_groups",
                {
                    "filters": {
                        "group_name": "group1",
                        "group_ids": ["dg-1"],
                    }
                },
                {"pagination": {"page_size": 10, "page": 2}},
            )

    @pytest.mark.asyncio
    async def test_qcos_delete_device_groups(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"deleted": ["dg-123"]}
            result = await qcos_delete_device_groups(group_ids=["dg-123"])
            data = json.loads(result)
            assert "deleted" in data


class TestMcpDeviceOpsTools:
    """Test device operation MCP tools."""

    @pytest.mark.asyncio
    async def test_qcos_set_device(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"name": "dev1", "state": "online"}
            result = await qcos_set_device(device_name="dev1", state="online")
            data = json.loads(result)
            assert data["state"] == "online"

    @pytest.mark.asyncio
    async def test_qcos_calibrate_device(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"status": "started"}
            result = await qcos_calibrate_device(
                device_name="dev1", method="rabi"
            )
            data = json.loads(result)
            assert data["status"] == "started"

    @pytest.mark.asyncio
    async def test_qcos_get_calibrate_results(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"result": "success"}
            result = await qcos_get_calibrate_results(
                device_name="dev1", method="rabi"
            )
            data = json.loads(result)
            assert data["result"] == "success"

    @pytest.mark.asyncio
    async def test_qcos_set_device_options(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"status": "ok"}
            result = await qcos_set_device_options(
                device_name="dev1", method="rabi", options={"amp": 0.5}
            )
            data = json.loads(result)
            assert data["status"] == "ok"

    @pytest.mark.asyncio
    async def test_qcos_get_device_options(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"options": {"amp": 0.5}}
            result = await qcos_get_device_options(
                device_name="dev1", method="rabi"
            )
            data = json.loads(result)
            assert "options" in data


class TestMcpUserRoleProjectTools:
    """Test user/role/project MCP tools."""

    @pytest.mark.asyncio
    async def test_qcos_get_users(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"user1": {"user_name": "user1"}}
            result = await qcos_get_users(
                user_name="user1", page_size=10, page_num=2
            )
            data = json.loads(result)
            assert "user1" in data
            mock_call.assert_awaited_once_with(
                "/v1/user",
                "get_users",
                None,
                {
                    "filters": {"user_name": "user1"},
                    "pagination": {"page_size": 10, "page": 2},
                },
            )

    @pytest.mark.asyncio
    async def test_qcos_get_user(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"user_name": "admin"}
            result = await qcos_get_user(user_id="user-123")
            data = json.loads(result)
            assert data["user_name"] == "admin"

    @pytest.mark.asyncio
    async def test_qcos_create_user(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"user_name": "newuser"}
            result = await qcos_create_user(
                user_name="newuser", password=_s("pass123")
            )
            data = json.loads(result)
            assert data["user_name"] == "newuser"

    @pytest.mark.asyncio
    async def test_qcos_update_user(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"user_name": "updated"}
            result = await qcos_update_user(
                user_id="user-123", description="updated"
            )
            data = json.loads(result)
            assert data["user_name"] == "updated"

    @pytest.mark.asyncio
    async def test_qcos_delete_user(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"deleted": True}
            result = await qcos_delete_user(user_id="user-123")
            data = json.loads(result)
            assert data["deleted"] is True

    @pytest.mark.asyncio
    async def test_qcos_change_password(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"changed": True}
            result = await qcos_change_password(
                user_id="user-123", new_password=_s("newpass")
            )
            data = json.loads(result)
            assert data["changed"] is True

    @pytest.mark.asyncio
    async def test_qcos_get_roles(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"admin": {"role_name": "admin"}}
            result = await qcos_get_roles(
                role_name="admin", page_size=10, page_num=2
            )
            data = json.loads(result)
            assert "admin" in data
            mock_call.assert_awaited_once_with(
                "/v1/user",
                "get_roles",
                None,
                {
                    "filters": {"role_name": "admin"},
                    "pagination": {"page_size": 10, "page": 2},
                },
            )

    @pytest.mark.asyncio
    async def test_qcos_get_role(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"role_name": "admin"}
            result = await qcos_get_role(role_id="role-123")
            data = json.loads(result)
            assert data["role_name"] == "admin"

    @pytest.mark.asyncio
    async def test_qcos_create_role(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"role_name": "newrole"}
            result = await qcos_create_role(role_name="newrole")
            data = json.loads(result)
            assert data["role_name"] == "newrole"

    @pytest.mark.asyncio
    async def test_qcos_update_role(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"role_name": "updated"}
            result = await qcos_update_role(
                role_id="role-123", description="updated"
            )
            data = json.loads(result)
            assert data["role_name"] == "updated"

    @pytest.mark.asyncio
    async def test_qcos_delete_role(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"deleted": True}
            result = await qcos_delete_role(role_id="role-123")
            data = json.loads(result)
            assert data["deleted"] is True

    @pytest.mark.asyncio
    async def test_qcos_get_project(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"name": "proj1"}
            result = await qcos_get_project(project_id="proj-123")
            data = json.loads(result)
            assert data["name"] == "proj1"

    @pytest.mark.asyncio
    async def test_qcos_create_project(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"name": "newproj"}
            result = await qcos_create_project(project_name="newproj")
            data = json.loads(result)
            assert data["name"] == "newproj"

    @pytest.mark.asyncio
    async def test_qcos_update_project(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"name": "updated"}
            result = await qcos_update_project(
                project_id="proj-123", project_name="updated"
            )
            data = json.loads(result)
            assert data["name"] == "updated"

    @pytest.mark.asyncio
    async def test_qcos_delete_project(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"deleted": True}
            result = await qcos_delete_project(project_id="proj-123")
            data = json.loads(result)
            assert data["deleted"] is True

    @pytest.mark.asyncio
    async def test_qcos_get_user_mgmt(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"auth_mode": "jwt"}
            result = await qcos_get_user_mgmt()
            data = json.loads(result)
            assert data["auth_mode"] == "jwt"

    @pytest.mark.asyncio
    async def test_qcos_set_user_mgmt(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"auth_mode": "no"}
            result = await qcos_set_user_mgmt(auth_mode="no")
            data = json.loads(result)
            assert data["auth_mode"] == "no"


class TestMcpSystemTools:
    """Test system-related MCP tools."""

    @pytest.mark.asyncio
    async def test_qcos_get_login_logs(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"items": []}
            result = await qcos_get_login_logs(
                user_name="admin", page_size=10, page_num=2
            )
            data = json.loads(result)
            assert "items" in data
            mock_call.assert_awaited_once_with(
                "/v1/user",
                "get_login_logs",
                {"user_name": "admin"},
                {"pagination": {"page_size": 10, "page": 2}},
            )

    @pytest.mark.asyncio
    async def test_qcos_clear_login_logs(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"cleared": 10}
            result = await qcos_clear_login_logs()
            data = json.loads(result)
            assert data["cleared"] == 10

    @pytest.mark.asyncio
    async def test_qcos_show_mem(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"rss_mb": 128}
            result = await qcos_show_mem()
            data = json.loads(result)
            assert "rss_mb" in data

    @pytest.mark.asyncio
    async def test_qcos_gc_mem(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"collected": 100}
            result = await qcos_gc_mem(generations=2)
            data = json.loads(result)
            assert data["collected"] == 100

    @pytest.mark.asyncio
    async def test_qcos_list_workers(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"workers": []}
            result = await qcos_list_workers()
            data = json.loads(result)
            assert "workers" in data
            mock_call.assert_awaited_once_with(
                "/v1/workflows", "list_workers", None
            )

    @pytest.mark.asyncio
    async def test_qcos_get_worker(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"worker_name": "worker-1"}
            result = await qcos_get_worker(worker_name="worker-1")
            data = json.loads(result)
            assert data["worker_name"] == "worker-1"
            mock_call.assert_awaited_once_with(
                "/v1/workflows",
                "get_worker",
                {"worker_name": "worker-1"},
            )

    @pytest.mark.asyncio
    async def test_qcos_list_work_pools(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"work_pools": []}
            result = await qcos_list_work_pools()
            data = json.loads(result)
            assert "work_pools" in data
            mock_call.assert_awaited_once_with(
                "/v1/workflows", "list_work_pools", None
            )

    @pytest.mark.asyncio
    async def test_qcos_get_work_pools(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"work_pools": []}
            result = await qcos_get_work_pools(work_pool_names=["dev"])
            data = json.loads(result)
            assert "work_pools" in data
            mock_call.assert_awaited_once_with(
                "/v1/workflows",
                "get_work_pools",
                {"work_pool_names": ["dev"]},
            )

    @pytest.mark.asyncio
    async def test_qcos_restart_worker(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"restarted": True}
            result = await qcos_restart_worker(worker_name="worker-1")
            data = json.loads(result)
            assert data["restarted"] is True
            mock_call.assert_awaited_once_with(
                "/v1/workflows",
                "restart_worker",
                {"worker_name": "worker-1"},
            )

    @pytest.mark.asyncio
    async def test_qcos_get_api_stats(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"total_requests": 1000}
            result = await qcos_get_api_stats()
            data = json.loads(result)
            assert data["total_requests"] == 1000

    @pytest.mark.asyncio
    async def test_qcos_get_job_stats(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"completed": 100}
            result = await qcos_get_job_stats()
            data = json.loads(result)
            assert data["completed"] == 100

    @pytest.mark.asyncio
    async def test_qcos_get_system_stats(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"cpu_percent": 12.5}
            result = await qcos_get_system_stats()
            data = json.loads(result)
            assert data["cpu_percent"] == 12.5
            mock_call.assert_awaited_once_with(
                "/v1/metrics", "get_system_stats", None
            )

    @pytest.mark.asyncio
    async def test_qcos_get_driver(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"name": "driver1"}
            result = await qcos_get_driver(name="driver1")
            data = json.loads(result)
            assert data["name"] == "driver1"

    @pytest.mark.asyncio
    async def test_qcos_get_transpiler(self):
        with patch(
            "wy_qcos.api.mcp.mcp_server._jsonrpc_call",
            new_callable=AsyncMock,
        ) as mock_call:
            mock_call.return_value = {"name": "cmss"}
            result = await qcos_get_transpiler(name="cmss")
            data = json.loads(result)
            assert data["name"] == "cmss"
