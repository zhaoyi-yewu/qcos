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
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS, WITHOUT WARRANTIES OF
# ANY KIND,
# EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
# MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
# See the Mulan PSL v2 for more details.
# ----------------------------------------------------------------------

"""Behavioral regression tests for job-id claim verification.

Locks two guarantees the prompt-level integrity rules cannot enforce
on their own:

1. The submit tool chain is wired through the real pydantic-ai graph
   and job ids in answers come from real tool returns (existing
   coverage in test_ai_model_agents.py, extended here).
2. The post-output verifier: any job-id-like token in the final
   answer that did not flow through a real tool call/result this turn
   (and was not supplied verbatim by the user) is visibly flagged as
   unverified instead of silently trusted.
"""

import json
from typing import cast
from unittest.mock import AsyncMock, patch

import pytest

from pydantic_ai import Agent
from pydantic_ai.messages import ToolReturnPart
from pydantic_ai.models.function import DeltaToolCall, FunctionModel

from wy_qcos.ai.agent import (
    AiAgent,
    _extract_job_id_tokens,
    _JobExecutionGuard,
    _unverified_job_ids_in,
    _unverified_job_id_warning,
)
from wy_qcos.ai.session_store import RedisSessionStore
from wy_qcos.ai.tools.mcp_tools import register_mcp_tools
from wy_qcos.common.config import AIAgentSection, Config

UUID_A = "d97a3d26-3f12-4c1f-bb0d-c85a2cb44b98"
UUID_B = "0b3a2c19-77e4-4a44-9c1a-52f0d613b7a1"


@pytest.fixture(autouse=True)
def _minimal_ai_config():
    """Install a minimal model config and restore global state."""
    section = AIAgentSection(MODELS=[{"ID": "main", "MODEL": "test-model"}])
    previous_section = Config.AI_AGENT
    previous_ai_enabled = Config.AI.ENABLED
    Config.initialize()
    previous_model = Config._model.AI_AGENT if Config._model else None
    Config.AI.ENABLED = False
    Config.AI_AGENT = section
    if Config._model is not None:
        Config._model.AI_AGENT = section
    yield section
    Config.AI_AGENT = previous_section
    Config.AI.ENABLED = previous_ai_enabled
    if Config._model is not None and previous_model is not None:
        Config._model.AI_AGENT = previous_model


class TestJobIdTokenExtraction:
    def test_extracts_uuid_and_wirecut_derivative(self):
        text = f"作业 {UUID_A} 与子作业 {UUID_A}_s0 均已完成。"
        assert _extract_job_id_tokens(text) == {UUID_A, f"{UUID_A}_s0"}

    def test_extracts_prefixed_ids_case_insensitively(self):
        tokens = _extract_job_id_tokens("JOB-ABC-999 与 job_test_id 已完成")
        assert "job-abc-999" in tokens
        assert "job_test_id" in tokens

    def test_ignores_field_names_and_tool_names(self):
        text = (
            "job_id、job_name、job_status、job_type、job_priority、"
            "job_stats、job_result、job_results 都是字段名；"
            "qcos_list_jobs / qcos_get_job_stats 是工具名，不是作业 ID。"
        )
        assert _extract_job_id_tokens(text) == set()

    def test_short_prefixed_ids_are_not_tokens(self):
        assert _extract_job_id_tokens("作业 job-1 未完成") == set()

    def test_empty_and_non_string_inputs(self):
        assert _extract_job_id_tokens("") == set()
        assert _extract_job_id_tokens(None) == set()
        assert UUID_A in _extract_job_id_tokens({"job_id": UUID_A})


class TestGuardEvidenceCollection:
    def test_evidence_collected_from_any_tool_result(self):
        """qcos_list_jobs payloads carry ids for many jobs at once."""
        guard = _JobExecutionGuard("列出我的作业")
        guard.observe({
            "type": "tool_call",
            "tool": "qcos_list_jobs",
            "tool_call_id": "call-1",
            "args": {},
        })
        guard.observe({
            "type": "tool_result",
            "tool": "qcos_list_jobs",
            "tool_call_id": "call-1",
            "result": json.dumps({
                "jobs": [
                    {"job_id": UUID_A, "job_status": "RUNNING"},
                    {"job_id": UUID_B, "job_status": "COMPLETED"},
                ]
            }),
        })
        assert guard.evidence_job_ids == {UUID_A, UUID_B}

    def test_evidence_includes_ids_from_tool_args(self):
        """A queried id echoed back in prose is verified, not flagged."""
        guard = _JobExecutionGuard("查询作业状态")
        guard.observe({
            "type": "tool_call",
            "tool": "qcos_get_job_status",
            "tool_call_id": "call-1",
            "args": {"job_id": UUID_A},
        })
        assert UUID_A in guard.evidence_job_ids

    def test_rendered_submission_response_passes_verification(self):
        """The guarded submit flow renders only evidence-backed ids."""
        guard = _JobExecutionGuard("提交线路并分析结果")
        guard.observe({
            "type": "tool_call",
            "tool": "qcos_submit_job",
            "tool_call_id": "submit-call",
            "args": {
                "source_code": ["OPENQASM 2.0;"],
                "code_type": "qasm2",
                "shots": 1024,
            },
        })
        guard.observe({
            "type": "tool_result",
            "tool": "qcos_submit_job",
            "tool_call_id": "submit-call",
            "result": json.dumps({
                "job_id": "job-real-123",
                "job_status": "QUEUED",
                "backend": "qutip_sim",
            }),
        })
        response = guard.render_response()
        assert _unverified_job_ids_in(response, guard.evidence_job_ids) == []


def _stream_agent(model_function):
    agent = Agent(model=FunctionModel(stream_function=model_function))
    register_mcp_tools(agent)
    return agent


def _mocked_session_store(agent: AiAgent):
    session_store = AsyncMock(spec=RedisSessionStore)
    session_store.get_messages.return_value = []
    session_store.get_session_info.return_value = None
    agent.session_store = cast(RedisSessionStore, session_store)


async def _collect_events(agent: AiAgent, message: str):
    return [
        event async for event in agent.chat_stream(message, enable_rag=False)
    ]


class TestPostOutputVerification:
    @pytest.mark.asyncio
    async def test_fabricated_job_id_is_flagged_not_trusted(self):
        """A model that invents an id without any tool call is exposed."""

        async def model_function(_messages, _info):
            yield (
                "您最近的作业 job-fake-999 已经完成，"
                f"同一批次中的作业 {UUID_A} 也在运行。"
            )

        agent = AiAgent(user_id="u")
        agent._text_agent = _stream_agent(model_function)
        _mocked_session_store(agent)

        events = await _collect_events(agent, "查一下我最近的作业情况")

        caution_chunks = [
            event
            for event in events
            if event["type"] == "chunk"
            and "作业数据核验提示" in event["delta"]
        ]
        assert len(caution_chunks) == 1
        persisted = agent.session_store.append.await_args_list[-1].args[1]
        assert "job-fake-999" in persisted
        assert UUID_A in persisted
        assert "【作业数据核验提示】" in persisted
        assert not any(event["type"] == "tool_call" for event in events)

    @pytest.mark.asyncio
    async def test_tool_returned_ids_are_not_flagged(self):
        """Ids that genuinely flowed through a tool stay unflagged."""

        async def model_function(messages, _info):
            has_tool_result = any(
                isinstance(part, ToolReturnPart)
                for message in messages
                for part in message.parts
            )
            if has_tool_result:
                yield f"您的作业 job-real-123（{UUID_A}）正在运行。"
                return
            yield {
                0: DeltaToolCall(
                    name="qcos_list_jobs",
                    json_args=json.dumps({}),
                    tool_call_id="list-call",
                )
            }

        agent = AiAgent(user_id="u")
        agent._text_agent = _stream_agent(model_function)
        _mocked_session_store(agent)

        with patch(
            "wy_qcos.ai.tools.mcp_tools.mcp_server.qcos_list_jobs",
            new_callable=AsyncMock,
            return_value=json.dumps({
                "jobs": [
                    {"job_id": "job-real-123", "job_status": "RUNNING"},
                    {"job_id": UUID_A, "job_status": "COMPLETED"},
                ]
            }),
        ) as mock_list:
            events = await _collect_events(agent, "列出我的作业")

        mock_list.assert_awaited_once()
        serialized = json.dumps(events, ensure_ascii=False)
        assert "job-real-123" in serialized
        assert "作业数据核验提示" not in serialized
        persisted = agent.session_store.append.await_args_list[-1].args[1]
        assert "作业数据核验提示" not in persisted

    @pytest.mark.asyncio
    async def test_user_supplied_id_is_not_flagged(self):
        """Echoing back an id the user provided verbatim is fine."""

        async def model_function(_messages, _info):
            yield f"作业 {UUID_A} 正在运行，预计很快完成。"

        agent = AiAgent(user_id="u")
        agent._text_agent = _stream_agent(model_function)
        _mocked_session_store(agent)

        events = await _collect_events(agent, f"查一下作业 {UUID_A} 的状态")

        answer = "".join(
            event["delta"] for event in events if event["type"] == "chunk"
        )
        assert UUID_A in answer
        assert "作业数据核验提示" not in answer

    @pytest.mark.asyncio
    async def test_historical_user_id_is_not_flagged(self):
        """Ids typed by the user in earlier turns stay whitelisted."""

        async def model_function(_messages, _info):
            yield f"如前所述，作业 {UUID_A} 正在运行。"

        agent = AiAgent(user_id="u")
        agent._text_agent = _stream_agent(model_function)
        agent.session_store.get_messages = AsyncMock(
            return_value=[
                {"role": "user", "content": f"帮我提交作业，编号 {UUID_A}"},
                {"role": "assistant", "content": "已提交。"},
            ]
        )
        agent.session_store.get_session_info = AsyncMock(return_value=None)
        agent.session_store.append = AsyncMock()

        events = await _collect_events(agent, "现在状态怎么样了")

        answer = "".join(
            event["delta"] for event in events if event["type"] == "chunk"
        )
        assert UUID_A in answer
        assert "作业数据核验提示" not in answer

    @pytest.mark.asyncio
    async def test_warning_lists_each_unverified_id(self):
        """The caution enumerates every unverified token exactly once."""
        warning = _unverified_job_id_warning(["job-fake-999", UUID_A])
        assert "job-fake-999" in warning
        assert UUID_A in warning
        assert warning.count("`") == 4
        assert "未对应本轮任何真实 MCP 工具返回" in warning
