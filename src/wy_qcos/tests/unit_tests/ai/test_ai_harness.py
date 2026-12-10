#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ----------------------------------------------------------------------
# Copyright© 2024-2026 China Mobile (SuZhou) Software Technology Co.,Ltd.
#
# qcos is licensed under Mulan PSL v2.
# You can use this software according to the terms and conditions
# of the Mulan PSL v2.
# You may obtain a copy of MulanPSL v2 at:
#         http://license.coscl.org.cn/MulanPSL2
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS,
#     WITHOUT WARRANTIES OF ANY KIND,
# EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
# MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
# See the Mulan PSL v2 for more details.
# ----------------------------------------------------------------------

"""Unit tests for the pydantic-ai-harness integration."""

import sys
import types
from contextlib import nullcontext
from unittest.mock import AsyncMock

import pytest

# pydantic-ai and pydantic-ai-harness are pinned requirements
# (requirements/req.txt); importing them unconditionally keeps this
# suite from silently skipping in broken environments - a green CI
# run must always mean the harness integration was actually tested.
from pydantic_ai import ToolDefinition
from pydantic_ai.messages import ToolCallPart
from pydantic_ai.models.test import TestModel
from pydantic_ai_harness import ToolOutputLimits

from wy_qcos.ai.llm import client
from wy_qcos.ai.tools import mcp_tools
from wy_qcos.common.config import AIAgentSection


@pytest.fixture(autouse=True)
def clear_agent_caches():
    """Keep cached agents from leaking between tests."""
    client.reset_agent_caches()
    yield
    client.reset_agent_caches()


def _has_capability(agent, capability_type) -> bool:
    """Find a capability in the agent's composed capability tree."""
    pending = [agent.root_capability]
    while pending:
        capability = pending.pop()
        if isinstance(capability, capability_type):
            return True
        pending.extend(getattr(capability, "capabilities", ()))
    return False


def test_custom_prompt_cannot_override_chinese_reasoning_instructions():
    """Reasoning language stays mandatory with a custom system prompt."""
    section = AIAgentSection(
        SYSTEM_PROMPT="Use English for all responses.",
        MODELS=[{"ID": "main", "MODEL": "test-model"}],
    )

    kwargs = client._build_agent_kwargs(section.resolve_model("main"))

    instructions = kwargs["instructions"]
    assert instructions == client._REASONING_LANGUAGE_INSTRUCTIONS
    assert "简体中文" in instructions
    assert "thinking/reasoning" in instructions


def test_openai_reasoning_effort_does_not_enable_sampling():
    """Reasoning effort is independent from optional sampling settings."""
    section = AIAgentSection(
        MODELS=[
            {"ID": "main", "MODEL": "test-model", "REASONING_EFFORT": "high"}
        ]
    )

    kwargs = client._build_agent_kwargs(section.resolve_model("main"))

    settings = kwargs["model_settings"]
    assert settings["extra_body"] == {"reasoning_effort": "high"}
    assert "temperature" not in settings
    assert "max_tokens" not in settings

    override = client._build_agent_kwargs(
        section.resolve_model("main"), reasoning_effort="low"
    )
    assert override["model_settings"]["extra_body"] == {
        "reasoning_effort": "low"
    }


def test_invalid_reasoning_effort_override_rejected():
    section = AIAgentSection(MODELS=[{"ID": "main", "MODEL": "test-model"}])
    with pytest.raises(ValueError, match="unsupported reasoning effort"):
        client._build_agent_kwargs(
            section.resolve_model("main"), reasoning_effort="extreme"
        )
    """Anthropic high effort leaves enough tokens for the visible answer."""
    section = AIAgentSection(
        LLM_MODEL_SETTINGS_ENABLED=True,
        MODELS=[
            {
                "ID": "main",
                "MODEL": "claude-test",
                "PROVIDER": "anthropic",
                "REASONING_EFFORT": "high",
            }
        ],
    )

    kwargs = client._build_agent_kwargs(section.resolve_model("main"))

    settings = kwargs["model_settings"]
    assert settings["extra_body"] == {
        "thinking": {"type": "enabled", "budget_tokens": 4096}
    }
    assert settings["max_tokens"] == 5120
    assert "temperature" not in settings


def test_text_and_vision_agents_mount_harness(monkeypatch):
    """Both agents mount MCP tools with bounded tool output.

    The vision agent needs the same real tool chain as the text
    agent so image turns can submit jobs for real.
    """
    monkeypatch.setattr(client, "_TOOL_OUTPUT_MAX_CHARS", 8000)
    cfg = AIAgentSection(
        MODELS=[
            {
                "ID": "main",
                "MODEL": "text-model",
                "BASE_URL": "http://localhost/v1",
                "API_KEY": "",
                "VISION_ENABLED": True,
            }
        ]
    )
    registered_agents = []
    mcp_tools = types.ModuleType("wy_qcos.ai.tools.mcp_tools")
    mcp_tools.register_mcp_tools = registered_agents.append
    monkeypatch.setitem(sys.modules, mcp_tools.__name__, mcp_tools)
    monkeypatch.setattr(client, "get_ai_config", lambda: cfg)
    monkeypatch.setattr(client, "_build_model", lambda *args: TestModel())
    monkeypatch.setattr(
        client, "build_system_prompt", lambda *args, **kwargs: "text"
    )
    monkeypatch.setattr(
        client, "build_vision_system_prompt", lambda *args, **kwargs: "vision"
    )

    text_agent = client.build_text_agent()
    vision_agent = client.build_vision_agent()

    assert _has_capability(text_agent, ToolOutputLimits)
    assert _has_capability(vision_agent, ToolOutputLimits)
    assert registered_agents == [text_agent, vision_agent]


def test_tool_output_limit_can_be_disabled(monkeypatch):
    """Zero disables the limit so detailed tool responses pass through."""
    monkeypatch.setattr(client, "_TOOL_OUTPUT_MAX_CHARS", 0)
    assert client._build_harness_capabilities() == []


@pytest.mark.asyncio
async def test_tool_output_limits_preserve_small_and_truncate_large(
    monkeypatch,
):
    """Existing small results pass through and large results are bounded."""
    monkeypatch.setattr(client, "_TOOL_OUTPUT_MAX_CHARS", 8000)
    capability = client._build_harness_capabilities()[0]
    call = ToolCallPart(tool_name="qcos_list_devices")
    tool_def = ToolDefinition(name="qcos_list_devices")

    small_result = await capability.after_tool_execute(
        None,
        call=call,
        tool_def=tool_def,
        args={},
        result="small result",
    )
    large_result = await capability.after_tool_execute(
        None,
        call=call,
        tool_def=tool_def,
        args={},
        result="x" * (client._TOOL_OUTPUT_MAX_CHARS + 100),
    )

    assert small_result == "small result"
    assert len(large_result) <= client._TOOL_OUTPUT_MAX_CHARS
    assert large_result != "x" * (client._TOOL_OUTPUT_MAX_CHARS + 100)
    assert capability.get_toolset() is None


@pytest.mark.parametrize("details", [None, True, False])
@pytest.mark.asyncio
async def test_device_list_supports_detailed_and_summary_responses(
    monkeypatch, details
):
    """The AI list tool defaults to details and accepts summary requests."""

    class ToolRegistry:
        def __init__(self):
            self.tools = {}

        def tool(self, func):
            self.tools[func.__name__] = func
            return func

    registry = ToolRegistry()
    mcp_tools.register_mcp_tools(registry)
    response = '{"dev1": {"name": "dev1"}}'
    mock_list = AsyncMock(return_value=response)
    monkeypatch.setattr(mcp_tools.mcp_server, "qcos_list_devices", mock_list)
    ctx = types.SimpleNamespace(
        deps=types.SimpleNamespace(auth_context=nullcontext)
    )
    kwargs = {} if details is None else {"details": details}

    result = await registry.tools["qcos_list_devices"](ctx, **kwargs)

    expected_details = True if details is None else details
    assert result == response
    mock_list.assert_awaited_once_with(details=expected_details)


@pytest.mark.asyncio
async def test_ai_agent_registers_every_mcp_tool():
    """Every MCP tool is registered, including explicit admin operations."""

    class ToolRegistry:
        def __init__(self):
            self.tools = {}

        def tool(self, func):
            self.tools[func.__name__] = func
            return func

    registry = ToolRegistry()
    mcp_tools.register_mcp_tools(registry)
    mcp_tools_list = await mcp_tools.mcp_server.mcp.list_tools()
    expected_mcp = {tool.name for tool in mcp_tools_list}
    assert expected_mcp <= registry.tools.keys()
    assert registry.tools.keys() - expected_mcp == {"qcos_read_file"}
    assert len(registry.tools) == 74
    assert {
        "qcos_login",
        "qcos_delete_jobs",
        "qcos_update_job",
        "qcos_set_device",
        "qcos_create_user",
        "qcos_change_password",
        "qcos_set_user_mgmt",
        "qcos_restart_worker",
        "qcos_gc_mem",
    } <= registry.tools.keys()


@pytest.mark.asyncio
async def test_ai_tools_forward_expanded_job_and_workflow_parameters(
    monkeypatch,
):
    """AI wrappers forward all supported parameters to real MCP tools."""

    class ToolRegistry:
        def __init__(self):
            self.tools = {}

        def tool(self, func):
            self.tools[func.__name__] = func
            return func

    registry = ToolRegistry()
    mcp_tools.register_mcp_tools(registry)
    mock_submit = AsyncMock(return_value='{"job_id": "real-job"}')
    mock_pools = AsyncMock(return_value='{"work_pools": []}')
    mock_delete = AsyncMock(return_value='{"deleted": ["job-1"]}')
    mock_update = AsyncMock(return_value='{"job_id": "job-1"}')
    monkeypatch.setattr(mcp_tools.mcp_server, "qcos_submit_job", mock_submit)
    monkeypatch.setattr(
        mcp_tools.mcp_server, "qcos_get_work_pools", mock_pools
    )
    monkeypatch.setattr(mcp_tools.mcp_server, "qcos_delete_jobs", mock_delete)
    monkeypatch.setattr(mcp_tools.mcp_server, "qcos_update_job", mock_update)
    ctx = types.SimpleNamespace(
        deps=types.SimpleNamespace(auth_context=nullcontext)
    )

    await registry.tools["qcos_submit_job"](
        ctx,
        source_code=["OPENQASM 2.0;"],
        code_type="qasm2",
        backend="",
        flavor_id="flavor-1",
        extra_specs={"min_qubits": 2},
        shots=1024,
        job_name="image-job",
        description="from image",
        transpiler="cmss",
        dry_run=False,
        job_priority=3,
    )
    await registry.tools["qcos_get_work_pools"](
        ctx, work_pool_names=["dev", "mon"]
    )
    await registry.tools["qcos_delete_jobs"](ctx, job_ids=["job-1"])
    await registry.tools["qcos_update_job"](
        ctx,
        job_id="job-1",
        job_name="renamed",
        description="updated",
        job_priority=2,
    )

    mock_submit.assert_awaited_once_with(
        source_code=["OPENQASM 2.0;"],
        code_type="qasm2",
        backend="",
        flavor_id="flavor-1",
        extra_specs={"min_qubits": 2},
        shots=1024,
        job_name="image-job",
        description="from image",
        transpiler="cmss",
        dry_run=False,
        job_priority=3,
    )
    mock_pools.assert_awaited_once_with(work_pool_names=["dev", "mon"])
    mock_delete.assert_awaited_once_with(job_ids=["job-1"])
    mock_update.assert_awaited_once_with(
        job_id="job-1",
        job_name="renamed",
        description="updated",
        job_priority=2,
    )


@pytest.mark.asyncio
async def test_submit_job_recovers_explicit_backend_from_user_message(
    monkeypatch,
):
    """A missing backend is recovered only from an explicit user request."""

    class ToolRegistry:
        def __init__(self):
            self.tools = {}

        def tool(self, func):
            self.tools[func.__name__] = func
            return func

    registry = ToolRegistry()
    mcp_tools.register_mcp_tools(registry)
    mock_submit = AsyncMock(return_value='{"job_id": "real-job"}')
    monkeypatch.setattr(mcp_tools.mcp_server, "qcos_submit_job", mock_submit)
    ctx = types.SimpleNamespace(
        deps=types.SimpleNamespace(
            auth_context=nullcontext,
            user_message="提交到qutip_sim模拟器, 真实提交",
        )
    )

    await registry.tools["qcos_submit_job"](
        ctx,
        source_code=["OPENQASM 2.0;"],
        code_type="qasm2",
        backend="",
        flavor_id="",
    )
    assert mock_submit.await_args.kwargs["backend"] == "qutip_sim"

    # An explicit flavor_id must not be overridden by backend recovery.
    mock_submit.reset_mock()
    await registry.tools["qcos_submit_job"](
        ctx,
        source_code=["OPENQASM 2.0;"],
        backend="",
        flavor_id="flavor-1",
    )
    assert mock_submit.await_args.kwargs["flavor_id"] == "flavor-1"
    assert mock_submit.await_args.kwargs["backend"] == ""

    # No device in the request: leave backend empty and let the backend
    # return its own validation error instead of inventing a device.
    mock_submit.reset_mock()
    ctx.deps.user_message = "随便提交一个作业"
    await registry.tools["qcos_submit_job"](
        ctx,
        source_code=["OPENQASM 2.0;"],
        backend="",
        flavor_id="",
    )
    assert mock_submit.await_args.kwargs["backend"] == ""


@pytest.mark.asyncio
async def test_submit_job_recovers_backend_and_shots_from_long_request(
    monkeypatch,
):
    """Object phrases and whitespace do not hide explicit job settings."""

    class ToolRegistry:
        def __init__(self):
            self.tools = {}

        def tool(self, func):
            self.tools[func.__name__] = func
            return func

    registry = ToolRegistry()
    mcp_tools.register_mcp_tools(registry)
    mock_submit = AsyncMock(return_value='{"job_id": "real-job"}')
    monkeypatch.setattr(mcp_tools.mcp_server, "qcos_submit_job", mock_submit)
    ctx = types.SimpleNamespace(
        deps=types.SimpleNamespace(
            auth_context=nullcontext,
            user_message=(
                "真实 提交下列量子线路到 qutip_sim , shots=4096\n"
                "制备一个5量子比特的GHZ态，然后对前3个量子比特应用QFT"
            ),
        )
    )

    await registry.tools["qcos_submit_job"](
        ctx,
        source_code=["OPENQASM 2.0;"],
        code_type="qasm2",
        backend="",
        flavor_id="",
        shots=1024,
    )
    assert mock_submit.await_args.kwargs["backend"] == "qutip_sim"
    assert mock_submit.await_args.kwargs["shots"] == 4096
