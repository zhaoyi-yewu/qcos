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

"""Unit tests for per-model Agent construction and orchestration.

These tests exercise the pinned pydantic-ai dependency graph with a
FunctionModel-driven agent; a green run always means the tool-chain
behavior was genuinely executed, never silently skipped.
"""

import json
from contextlib import nullcontext
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from pydantic_ai import Agent, BinaryContent
from pydantic_ai.messages import (
    ModelResponse,
    TextPart,
    ToolReturnPart,
    UserPromptPart,
)
from pydantic_ai.models.function import DeltaToolCall, FunctionModel

from wy_qcos.ai.agent import (
    AiAgent,
    _JobExecutionGuard,
    _latest_context_tokens,
    _with_runtime_context,
)
from wy_qcos.ai.llm.client import (
    build_text_agent,
    build_vision_agent,
    reset_agent_caches,
)
from wy_qcos.ai.session_store import SessionInfo
from wy_qcos.ai.tools.mcp_tools import register_mcp_tools
from wy_qcos.common.config import (
    AIAgentSection,
    Config,
    UnknownAIModelError,
)


@pytest.fixture(autouse=True)
def _multi_model_config():
    """Install a two-model configuration and restore global state."""
    section = AIAgentSection(
        MODELS=[
            {
                "ID": "a",
                "MODEL": "m-a",
                "BASE_URL": "http://a/v1",
                "API_KEY": "ka",
                "VISION_ENABLED": True,
            },
            {
                "ID": "b",
                "MODEL": "m-b",
                "BASE_URL": "http://b/v1",
                "API_KEY": "kb",
                "TIMEOUT": 5.0,
            },
        ]
    )
    previous_section = Config.AI_AGENT
    previous_ai_enabled = Config.AI.ENABLED
    # initialize() first so the fixture can patch the backing model.
    Config.initialize()
    previous_model = Config._model.AI_AGENT if Config._model else None
    # Avoid RagRetriever construction inside AiAgent.__init__.
    Config.AI.ENABLED = False
    Config.AI_AGENT = section
    if Config._model is not None:
        Config._model.AI_AGENT = section
    reset_agent_caches()
    yield section
    reset_agent_caches()
    Config.AI_AGENT = previous_section
    Config.AI.ENABLED = previous_ai_enabled
    if Config._model is not None and previous_model is not None:
        Config._model.AI_AGENT = previous_model


class TestAgentFactoryCache:
    def test_same_id_reuses_agent(self):
        assert build_text_agent("a") is build_text_agent("a")

    def test_default_and_explicit_default_share_cache(self):
        assert build_text_agent() is build_text_agent("a")

    def test_different_ids_are_isolated(self):
        agent_a = build_text_agent("a")
        agent_b = build_text_agent("b")
        assert agent_a is not agent_b

    def test_reset_caches(self):
        first = build_text_agent("a")
        reset_agent_caches()
        assert build_text_agent("a") is not first

    def test_reasoning_override_uses_isolated_cache_entries(self):
        default = build_text_agent("a")
        low = build_text_agent("a", reasoning_effort="low")
        assert low is build_text_agent("a", reasoning_effort="low")
        assert low is not default
        assert build_text_agent("a", reasoning_effort="high") is not low

    def test_unknown_id_rejected_before_build(self):
        with pytest.raises(UnknownAIModelError):
            build_text_agent("nope")

    def test_vision_disabled_model_rejected(self):
        with pytest.raises(ValueError, match="vision|image"):
            build_vision_agent("b")

    def test_vision_agent_cached_per_model(self):
        assert build_vision_agent("a") is build_vision_agent()


class TestAgentModelResolution:
    def test_explicit_invalid_id_fails_fast(self):
        with pytest.raises(UnknownAIModelError):
            AiAgent(user_id="u", model_id="nope")

    @pytest.mark.asyncio
    async def test_explicit_id_wins_over_session(self):
        agent = AiAgent(user_id="u", model_id="b")
        agent.session_store.get_session_info = self._info_with_model("a")
        assert await agent._resolve_session_model() == "b"

    @pytest.mark.asyncio
    async def test_session_model_restored(self):
        agent = AiAgent(user_id="u")
        agent.session_store.get_session_info = self._info_with_model("b")
        assert await agent._resolve_session_model() == "b"

    @pytest.mark.asyncio
    async def test_deleted_session_model_falls_back_to_default(self):
        agent = AiAgent(user_id="u")
        agent.session_store.get_session_info = self._info_with_model("gone")
        assert await agent._resolve_session_model() == "a"

    @pytest.mark.asyncio
    async def test_new_session_uses_default(self):
        agent = AiAgent(user_id="u")

        async def no_session():
            return None

        agent.session_store.get_session_info = no_session
        assert await agent._resolve_session_model() == "a"

    @pytest.mark.asyncio
    async def test_legacy_session_without_model_uses_default(self):
        agent = AiAgent(user_id="u")
        agent.session_store.get_session_info = self._info_with_model(None)
        assert await agent._resolve_session_model() == "a"

    @staticmethod
    def _info_with_model(model_id):
        async def get_info():
            return SessionInfo(
                session_id="s",
                created_at=1.0,
                title="t",
                message_count=0,
                model_id=model_id,
            )

        return get_info


class TestContextUsage:
    @staticmethod
    def _response(input_tokens, output_tokens):
        return ModelResponse(
            parts=[TextPart(content="response")],
            usage=SimpleNamespace(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
            ),
        )

    def test_only_latest_response_counts_toward_context(self):
        first = self._response(1000, 100)
        latest = self._response(1400, 200)
        run = SimpleNamespace(
            result=SimpleNamespace(all_messages=lambda: [first, latest])
        )
        assert _latest_context_tokens(run) == 1600

    def test_missing_latest_usage_does_not_reuse_older_response(self):
        first = self._response(1000, 100)
        latest = ModelResponse(parts=[TextPart(content="response")])
        latest.usage = None
        run = SimpleNamespace(
            result=SimpleNamespace(all_messages=lambda: [first, latest])
        )
        assert _latest_context_tokens(run) is None


class TestRuntimeContext:
    def test_current_time_is_fresh_iso_time_with_timezone(self):
        prompt = _with_runtime_context("当前设备状态")
        timestamp = prompt.split("本轮请求的当前时间：", 1)[1]
        timestamp = timestamp.split("。", 1)[0]
        parsed = datetime.fromisoformat(timestamp)
        assert parsed.tzinfo is not None
        assert prompt.endswith("当前设备状态")

    def test_image_prompt_keeps_original_parts(self):
        image = BinaryContent(data=b"\xff\xd8\xff", media_type="image/jpeg")
        prompt = _with_runtime_context(["当前设备状态", image])
        assert prompt[1] == "当前设备状态"
        assert prompt[2] is image


class TestMessageHistory:
    def test_image_attachment_nested_in_user_prompt(self):
        """Image content must not be a top-level ModelRequest part."""
        messages = AiAgent._build_message_history([
            {
                "role": "user",
                "content": "Describe this image",
                "attachments": [
                    {
                        "data": "/9j/",
                        "media_type": "image/jpeg",
                    }
                ],
            }
        ])

        assert len(messages) == 1
        assert len(messages[0].parts) == 1
        prompt = messages[0].parts[0]
        assert isinstance(prompt, UserPromptPart)
        assert isinstance(prompt.content, list)
        assert prompt.content[0] == "Describe this image"
        assert isinstance(prompt.content[1], BinaryContent)
        assert prompt.content[1].data == b"\xff\xd8\xff"
        assert prompt.content[1].media_type == "image/jpeg"

    def test_plain_text_prompt_remains_a_string(self):
        """Text-only history keeps the original provider payload shape."""
        messages = AiAgent._build_message_history([
            {"role": "user", "content": "Hello"}
        ])

        prompt = messages[0].parts[0]
        assert isinstance(prompt, UserPromptPart)
        assert prompt.content == "Hello"


QASM_FROM_CIRCUIT_IMAGE = """OPENQASM 2.0;
include "qelib1.inc";
qreg q[4];
creg c[1];
h q[0];
h q[1];
h q[2];
h q[3];
cz q[1],q[2];
rx(pi/4) q[1];
rx(pi/4) q[2];
cx q[0],q[2];
measure q[0] -> c[0];
"""


def _observe_real_submission(guard, job_id="real-job-123"):
    """Feed mock MCP events; no real job is submitted by these tests."""
    guard.observe({
        "type": "tool_call",
        "tool": "qcos_submit_job",
        "tool_call_id": "submit-call",
        "args": {
            "source_code": [QASM_FROM_CIRCUIT_IMAGE],
            "code_type": "qasm2",
            "backend": "qutip_sim",
            "shots": 1024,
        },
    })
    guard.observe({
        "type": "tool_result",
        "tool": "qcos_submit_job",
        "tool_call_id": "submit-call",
        "result": json.dumps({
            "job_id": job_id,
            "job_status": "QUEUED",
            "backend": "qutip_sim",
        }),
    })
    return job_id


def _serialize_stream_events(events):
    """Serialize SSE events without the random done-event message ID.

    The done event carries a random UUID ``message_id`` whose hex digits can
    coincidentally contain hallucination markers such as "600"; excluding it
    keeps the substring assertions deterministic.
    """
    scrubbed = [
        {key: value for key, value in event.items() if key != "message_id"}
        for event in events
    ]
    return json.dumps(scrubbed, ensure_ascii=False)


class TestJobExecutionGuard:
    def test_fallback_wraps_complete_qasm_as_one_source_item(self):
        """The image fallback must not send a raw string to MCP."""
        guard = _JobExecutionGuard("提交线路并分析结果")
        guard.model_text_parts.append(f"```qasm\n{QASM_FROM_CIRCUIT_IMAGE}```")
        args = guard.direct_submit_args(
            "解析线路并提交到qutip_sim，shots=1024"
        )
        # QASM extraction normalizes surrounding whitespace; the complete
        # circuit must remain intact as exactly one source-code item.
        assert args["source_code"] == [QASM_FROM_CIRCUIT_IMAGE.strip()]
        assert args["code_type"] == "qasm2"
        assert args["backend"] == "qutip_sim"
        assert args["shots"] == 1024

    def test_render_prefers_server_confirmed_target_fields(self):
        """The response shows server values after MCP backend recovery."""
        guard = _JobExecutionGuard("提交线路并分析结果")
        guard.observe({
            "type": "tool_call",
            "tool": "qcos_submit_job",
            "tool_call_id": "submit-call",
            "args": {"source_code": ["OPENQASM 2.0;"], "shots": 1024},
        })
        guard.observe({
            "type": "tool_result",
            "tool": "qcos_submit_job",
            "tool_call_id": "submit-call",
            "result": json.dumps({
                "job_id": "real-job-123",
                "job_status": "QUEUED",
                "backend": "qutip_sim",
                "shots": 2048,
            }),
        })
        response = guard.render_response()
        assert "后端：`qutip_sim`" in response
        assert "shots：`2048`" in response

    def test_image_circuit_prompt_requires_real_execution(self):
        guard = _JobExecutionGuard(
            "根据输入的量子计算线路图, 解析出qasm2.0文件, "
            "并提交到qutip_sim, shots=1024, 分析结果"
        )
        assert guard.submit_required is True
        assert guard.result_required is True
        response = guard.render_response()
        assert "本次未能真实提交量子作业" in response
        assert "模型未实际调用 qcos_submit_job" in response
        assert "fake-job" not in response
        assert "50%" not in response

    def test_informational_or_negative_prompts_are_not_execution(self):
        assert not _JobExecutionGuard("如何提交 QASM 作业？").submit_required
        assert not _JobExecutionGuard("解析线路但不要提交").submit_required
        assert not _JobExecutionGuard("这张图片是什么？").submit_required

    def test_task_wording_requires_real_result_analysis(self):
        """The exact task wording must activate the guarded result chain."""
        guard = _JobExecutionGuard("提交任务并分析结果")
        assert guard.submit_required is True
        assert guard.result_required is True

    def test_retry_only_when_submit_was_never_called(self):
        guard = _JobExecutionGuard("提交线路并分析结果")
        assert guard.should_retry(retried=False) is True
        guard.submit_attempted = True
        assert guard.should_retry(retried=False) is False
        _observe_real_submission(guard)
        assert guard.should_retry(retried=False) is False

    def test_render_uses_only_real_submission_and_measurements(self):
        guard = _JobExecutionGuard("解析图片，提交线路并分析结果")
        job_id = _observe_real_submission(guard)
        guard.observe({
            "type": "tool_call",
            "tool": "qcos_get_job_result",
            "tool_call_id": "result-call",
            "args": {"job_id": job_id},
        })
        guard.observe({
            "type": "tool_result",
            "tool": "qcos_get_job_result",
            "tool_call_id": "result-call",
            "result": json.dumps({
                "job_id": job_id,
                "job_status": "COMPLETED",
                "results": [{"results": {"0": 513, "1": 511}}],
            }),
        })

        response = guard.render_response()
        assert job_id in response
        assert "qutip_sim" in response
        assert "shots：`1024`" in response
        assert "COMPLETED" in response
        assert "| `0` | 513 | 50.10% |" in response
        assert "| `1` | 511 | 49.90% |" in response
        assert "占比最高的测量态为 `0`" in response
        assert "fake-job" not in response
        assert "600" not in response

    def test_completed_result_without_measurements_is_explicit(self):
        guard = _JobExecutionGuard("提交线路并分析结果")
        job_id = _observe_real_submission(guard)
        guard.observe({
            "type": "tool_call",
            "tool": "qcos_get_job_result",
            "tool_call_id": "result-call",
            "args": {"job_id": job_id},
        })
        guard.observe({
            "type": "tool_result",
            "tool": "qcos_get_job_result",
            "tool_call_id": "result-call",
            "result": json.dumps({
                "job_id": job_id,
                "job_status": "COMPLETED",
                "results": [],
            }),
        })
        assert "`results` 为空" in guard.render_response()

    def test_mismatched_job_result_is_rejected(self):
        guard = _JobExecutionGuard("提交线路并分析结果")
        job_id = _observe_real_submission(guard)
        guard.observe({
            "type": "tool_call",
            "tool": "qcos_get_job_result",
            "tool_call_id": "result-call",
            "args": {"job_id": job_id},
        })
        guard.observe({
            "type": "tool_result",
            "tool": "qcos_get_job_result",
            "tool_call_id": "result-call",
            "result": json.dumps({
                "job_id": "another-job",
                "job_status": "COMPLETED",
                "results": [{"results": {"0": 600, "1": 424}}],
            }),
        })
        assert job_id not in guard.job_results
        assert "600" not in guard.render_response()

    @pytest.mark.asyncio
    async def test_backend_polls_real_status_then_reads_result(self):
        guard = _JobExecutionGuard("提交线路并分析结果")
        job_id = _observe_real_submission(guard)
        agent = AiAgent.__new__(AiAgent)
        deps = SimpleNamespace(auth_context=lambda: nullcontext())
        real_statuses = [
            {"job_id": job_id, "job_status": "RUNNING"},
            {"job_id": job_id, "job_status": "COMPLETED"},
        ]
        with (
            patch(
                "wy_qcos.ai.agent.mcp_server.qcos_get_job_status",
                new_callable=AsyncMock,
                side_effect=[json.dumps(item) for item in real_statuses],
            ) as mock_status,
            patch(
                "wy_qcos.ai.agent.mcp_server.qcos_get_job_result",
                new_callable=AsyncMock,
                return_value=json.dumps({
                    "job_id": job_id,
                    "job_status": "COMPLETED",
                    "results": [{"results": {"0": 1024}}],
                }),
            ) as mock_result,
            patch("wy_qcos.ai.agent.asyncio.sleep", new_callable=AsyncMock),
        ):
            events = [
                event
                async for event in agent._complete_job_execution(guard, deps)
            ]

        assert mock_status.await_count == 2
        mock_result.assert_awaited_once_with(job_id=job_id)
        assert len(events) == 6
        assert "100.00%" in guard.render_response()
        assert guard.current_status == "COMPLETED"


class _FakeEventStream:
    def __init__(self, events):
        self.events = events

    async def __aenter__(self):
        return self._iterate()

    async def __aexit__(self, *_args):
        return False

    async def _iterate(self):
        for event in self.events:
            yield event


class _FakeModelNode:
    def __init__(self, events):
        self.events = events

    def stream(self, _ctx):
        return _FakeEventStream(self.events)


class _FakeToolNode(_FakeModelNode):
    pass


class _FakeAgentRun:
    def __init__(self, nodes):
        self.nodes = nodes
        self.ctx = object()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return False

    def __aiter__(self):
        return self._iterate()

    async def _iterate(self):
        for node in self.nodes:
            yield node

    def usage(self):
        return None


class _FakeAgent:
    """Return one hallucinated turn, then one genuine submit tool turn."""

    def __init__(self):
        self.prompts = []

    def iter(self, prompt, **_kwargs):
        self.prompts.append(prompt)
        if len(self.prompts) == 1:
            nodes = [
                _FakeModelNode(["已提交 fake-job，结果 {'0': 600, '1': 424}"])
            ]
        else:
            tool_call = {
                "type": "tool_call",
                "tool": "qcos_submit_job",
                "tool_call_id": "real-submit-call",
                "args": {
                    "source_code": [QASM_FROM_CIRCUIT_IMAGE],
                    "code_type": "qasm2",
                    "backend": "qutip_sim",
                    "shots": 1024,
                },
            }
            tool_result = {
                "type": "tool_result",
                "tool": "qcos_submit_job",
                "tool_call_id": "real-submit-call",
                "result": json.dumps({
                    "job_id": "real-job-123",
                    "job_status": "QUEUED",
                }),
            }
            nodes = [
                _FakeModelNode([tool_call]),
                _FakeToolNode([tool_result]),
                _FakeModelNode(["伪造完成状态和 fake-job 结果 600"]),
            ]
        return _FakeAgentRun(nodes)


class TestJobExecutionStreamIntegrity:
    @pytest.mark.asyncio
    async def test_hallucinated_text_never_reaches_frontend(self):
        agent = AiAgent(user_id="u")
        fake_agent = _FakeAgent()
        agent._text_agent = fake_agent
        agent.session_store.get_messages = AsyncMock(return_value=[])
        agent.session_store.get_session_info = AsyncMock(return_value=None)
        agent.session_store.append = AsyncMock()

        async def no_poll(_guard, _deps):
            if False:
                yield {}

        agent._complete_job_execution = no_poll
        with (
            patch("wy_qcos.ai.agent._ModelRequestNode", _FakeModelNode),
            patch("wy_qcos.ai.agent._CallToolsNode", _FakeToolNode),
            patch("wy_qcos.ai.agent._End", object()),
            patch(
                "wy_qcos.ai.agent._extract_text_delta",
                side_effect=lambda event: (
                    event if isinstance(event, str) else ""
                ),
            ),
            patch(
                "wy_qcos.ai.agent._tool_event_to_sse",
                side_effect=lambda event: (
                    event if isinstance(event, dict) else None
                ),
            ),
        ):
            events = [
                event
                async for event in agent.chat_stream(
                    "解析线路，提交到qutip_sim，shots=1024，分析结果",
                    enable_rag=False,
                )
            ]

        serialized = _serialize_stream_events(events)
        assert len(fake_agent.prompts) == 2
        assert "本轮请求的当前时间：" in fake_agent.prompts[0]
        assert "不得使用训练知识中的日期代替" in fake_agent.prompts[0]
        assert (
            "必须根据用户线路实际调用 qcos_submit_job" in fake_agent.prompts[1]
        )
        assert "fake-job" not in serialized
        assert "600" not in serialized
        assert "real-job-123" in serialized
        assert "阶段进展" in serialized
        assert "正在提交作业并等待服务端确认" in serialized
        assert "尚未从 qcos_get_job_result 获得真实执行结果" in serialized
        assistant = agent.session_store.append.await_args_list[-1].args[1]
        assert "fake-job" not in assistant
        assert "real-job-123" in assistant
        assert "阶段进展" not in assistant
        assert all(
            "阶段进展" not in event.get("delta", "")
            for event in events
            if event["type"] == "chunk"
        )

    @pytest.mark.asyncio
    async def test_real_pydantic_tool_events_supply_job_evidence(self):
        """Real pydantic-ai events, not fake sentinels, drive the guard."""

        async def model_function(messages, _info):
            has_tool_result = any(
                isinstance(part, ToolReturnPart)
                for message in messages
                for part in message.parts
            )
            if has_tool_result:
                yield "fake-job 已完成，伪造计数 600"
                return
            yield {
                0: DeltaToolCall(
                    name="qcos_submit_job",
                    json_args=json.dumps({
                        "source_code": [QASM_FROM_CIRCUIT_IMAGE],
                        "code_type": "qasm2",
                        "backend": "qutip_sim",
                        "shots": 1024,
                    }),
                    tool_call_id="pydantic-submit-call",
                )
            }

        pydantic_agent = Agent(
            model=FunctionModel(stream_function=model_function)
        )
        register_mcp_tools(pydantic_agent)
        agent = AiAgent(user_id="u")
        agent._text_agent = pydantic_agent
        agent.session_store.get_messages = AsyncMock(return_value=[])
        agent.session_store.get_session_info = AsyncMock(return_value=None)
        agent.session_store.append = AsyncMock()

        async def no_poll(_guard, _deps):
            if False:
                yield {}

        agent._complete_job_execution = no_poll
        with patch(
            "wy_qcos.ai.tools.mcp_tools.mcp_server.qcos_submit_job",
            new_callable=AsyncMock,
            return_value=json.dumps({
                "job_id": "pydantic-real-job",
                "job_status": "QUEUED",
            }),
        ) as mock_submit:
            events = [
                event
                async for event in agent.chat_stream(
                    "解析线路并提交到qutip_sim，shots=1024，分析结果",
                    enable_rag=False,
                )
            ]

        mock_submit.assert_awaited_once()
        assert mock_submit.await_args.kwargs["backend"] == "qutip_sim"
        assert mock_submit.await_args.kwargs["shots"] == 1024
        tool_calls = [
            event for event in events if event["type"] == "tool_call"
        ]
        assert [event["tool"] for event in tool_calls] == ["qcos_submit_job"]
        serialized = _serialize_stream_events(events)
        assert "pydantic-real-job" in serialized
        assert "OPENQASM 2.0" in serialized
        assert "fake-job" not in serialized
        assert "600" not in serialized

    @pytest.mark.asyncio
    async def test_text_only_vision_model_uses_real_submit_fallback(self):
        """A model without tool support still produces a real MCP call."""
        model_calls = 0

        async def model_function(_messages, _info):
            nonlocal model_calls
            model_calls += 1
            yield (
                f"```qasm\n{QASM_FROM_CIRCUIT_IMAGE}```\n"
                "已提交 fake-job，伪造计数 600"
            )

        pydantic_agent = Agent(
            model=FunctionModel(stream_function=model_function)
        )
        register_mcp_tools(pydantic_agent)
        agent = AiAgent(user_id="u")
        agent._text_agent = pydantic_agent
        agent.session_store.get_messages = AsyncMock(return_value=[])
        agent.session_store.get_session_info = AsyncMock(return_value=None)
        agent.session_store.append = AsyncMock()

        async def no_poll(_guard, _deps):
            if False:
                yield {}

        agent._complete_job_execution = no_poll
        with patch(
            "wy_qcos.ai.tools.mcp_tools.mcp_server.qcos_submit_job",
            new_callable=AsyncMock,
            return_value=json.dumps({
                "job_id": "vision-fallback-real-job",
                "job_status": "QUEUED",
            }),
        ) as mock_submit:
            events = [
                event
                async for event in agent.chat_stream(
                    "解析线路并提交到qutip_sim，shots=1024，分析结果",
                    enable_rag=False,
                )
            ]

        assert model_calls == 1
        mock_submit.assert_awaited_once()
        assert mock_submit.await_args.kwargs["code_type"] == "qasm2"
        assert mock_submit.await_args.kwargs["backend"] == "qutip_sim"
        assert mock_submit.await_args.kwargs["shots"] == 1024
        assert mock_submit.await_args.kwargs["job_name"] == "ai_circuit_image"
        assert any(event["type"] == "thinking" for event in events)
        assert any(event["type"] == "tool_call" for event in events)
        serialized = _serialize_stream_events(events)
        assert "vision-fallback-real-job" in serialized
        assert "fake-job" not in serialized
        assert "600" not in serialized
