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

"""QCOS AI Agent orchestration.

Combines LLM (text + vision), RAG retrieval, and MCP tool calling
into a single streaming chat pipeline.
"""

import asyncio
import base64
import json
import logging
import re
import time
import uuid
from collections.abc import AsyncGenerator
from datetime import datetime

from pydantic_ai import BinaryContent
from pydantic_ai.messages import (
    FunctionToolCallEvent,
    FunctionToolResultEvent,
    ModelMessage,
    ModelRequest,
    ModelResponse,
    PartDeltaEvent,
    PartStartEvent,
    TextPart,
    TextPartDelta,
    UserPromptPart,
)

# Agent-graph node classes used by the ``Agent.iter()`` code path. We
# need to distinguish three node kinds when manually driving the run:
# - ModelRequestNode: an LLM call is happening, stream its events
# - CallToolsNode: pydantic-ai is executing tool calls, surface them
# - End: run finished, stop iterating
# Older pydantic-ai releases place these under ``_agent_graph`` (private)
# or re-export them at the package root; try both so the import is
# version-tolerant.
try:
    from pydantic_ai import CallToolsNode as _CallToolsNode
    from pydantic_ai import End as _End
    from pydantic_ai import ModelRequestNode as _ModelRequestNode
except ImportError:  # pragma: no cover
    try:
        from pydantic_ai._agent_graph import (
            CallToolsNode as _CallToolsNode,
        )
        from pydantic_ai._agent_graph import (
            End as _End,
        )
        from pydantic_ai._agent_graph import (
            ModelRequestNode as _ModelRequestNode,
        )
    except ImportError:
        _CallToolsNode = ()
        _End = ()
        _ModelRequestNode = ()

# Older pydantic-ai releases named the thinking part differently or
# lacked it entirely; tolerate both so the import never fails.
try:
    from pydantic_ai.messages import (
        ThinkingPart as _ThinkingPart,
        ThinkingPartDelta as _ThinkingPartDelta,
    )
except ImportError:  # pragma: no cover
    _ThinkingPart = ()  # isinstance(x, ()) is always False
    _ThinkingPartDelta = ()

from wy_qcos.ai.deps import (
    AiDeps,
    extract_backend_from_message,
    extract_shots_from_message,
)
from wy_qcos.ai.llm.client import build_text_agent, build_vision_agent
from wy_qcos.ai.rag.retriever import RagRetriever, format_chunks_for_prompt
from wy_qcos.ai.session_store import RedisSessionStore
from wy_qcos.api.mcp import mcp_server
from wy_qcos.common.config import Config, UnknownAIModelError
from wy_qcos.common.constant import Constant

logger = logging.getLogger(__name__)


def _describe_llm_error(exc: Exception, model: str | None = None) -> str:
    """Return a readable detail for an LLM provider failure.

    pydantic-ai wraps provider HTTP errors in ``ModelHTTPError`` whose
    ``body`` carries the vendor payload (typically an OpenAI-style
    ``{"error": {"message": ...}}``). Surfacing the vendor message
    keeps quota / auth / rate-limit failures readable in the chat
    bubble instead of dumping the raw exception repr.

    Gateway (nginx / LB) failures return an HTML error page instead of
    JSON; that raw HTML must never be dumped into the chat bubble - it
    is converted into an actionable message naming the model, the HTTP
    status and the next step (retry / switch model).
    """
    body = getattr(exc, "body", None)
    status_code = getattr(exc, "status_code", None)
    model_name = model or getattr(exc, "model_name", None) or "当前模型"
    if isinstance(body, str) and "<html" in body.lower():
        status_part = f"HTTP {status_code}" if status_code else "上游错误"
        title_match = re.search(
            r"<title>(.*?)</title>", body, re.IGNORECASE | re.DOTALL
        )
        if title_match:
            status_part += f" {title_match.group(1).strip()}"
        return (
            f"上游模型网关错误（{status_part}，模型 {model_name}）。"
            "模型后端可能未启动、已崩溃或网关无法连接后端，"
            "请稍后重试，或在模型菜单切换到其他可用模型。"
        )
    if isinstance(body, str):
        # Some providers hand the raw JSON text over; parse it so the
        # vendor message can still be extracted.
        try:
            body = json.loads(body)
        except ValueError:
            body = {"message": body}
    vendor_message = ""
    if isinstance(body, dict):
        error = body.get("error")
        if isinstance(error, dict):
            vendor_message = str(error.get("message") or "").strip()
        elif isinstance(error, str):
            vendor_message = error.strip()
        if not vendor_message:
            vendor_message = str(body.get("message") or "").strip()
    if vendor_message:
        # Bound the detail so a pathological vendor payload cannot
        # flood the chat bubble.
        vendor_message = vendor_message[:500]
        prefix = f"HTTP {status_code}: " if status_code else ""
        return f"{prefix}{vendor_message}"
    return str(exc).strip() or type(exc).__name__


def _extract_text_delta(event) -> str:
    """Extract the text delta carried by a pydantic-ai stream event.

    Returns an empty string for events that carry no user-visible
    text (tool events, final-result events, thinking parts).
    """
    if isinstance(event, PartStartEvent):
        part = event.part
        if _ThinkingPart and isinstance(part, _ThinkingPart):
            return ""
        if isinstance(part, TextPart):
            return part.content or ""
        return ""
    if isinstance(event, PartDeltaEvent) and isinstance(
        event.delta, TextPartDelta
    ):
        # pydantic-ai >= 0.7 renamed TextPartDelta.delta ->
        # TextPartDelta.content_delta (matching ThinkingPartDelta).
        # Older versions only expose `delta`. Try both.
        return (
            getattr(event.delta, "content_delta", None)
            or getattr(event.delta, "delta", "")
            or ""
        )
    return ""


def _extract_thinking_delta(event) -> str:
    """Extract the chain-of-thought (thinking) delta, if any.

    CoT arrives as PartStartEvent(ThinkingPart) at the start of the
    thinking section, followed by PartDeltaEvent(ThinkingPartDelta)
    for each subsequent token batch. Returns an empty string when
    the event carries no thinking content.
    """
    if not _ThinkingPart:
        return ""
    if isinstance(event, PartStartEvent) and isinstance(
        event.part, _ThinkingPart
    ):
        logger.debug(
            "AI thinking PartStartEvent: %s",
            event.part.content[:50] if event.part.content else "",
        )
        return event.part.content or ""
    if (
        _ThinkingPartDelta
        and isinstance(event, PartDeltaEvent)
        and isinstance(event.delta, _ThinkingPartDelta)
    ):
        # ThinkingPartDelta exposes the new text on `content_delta`
        # (newer pydantic-ai) or `delta` (older); tolerate both.
        delta = (
            getattr(event.delta, "content_delta", None)
            or getattr(event.delta, "delta", "")
            or ""
        )
        logger.debug(
            "AI thinking PartDeltaEvent: %s", delta[:50] if delta else ""
        )
        return delta
    return ""


def _tool_call_field(event, field: str, default=None):
    """Read a field from a FunctionTool(Call|Result)Event.

    Tolerates both the legacy flat layout (event.tool_name /
    event.args / event.tool_call_id) and the new nested layout where
    those live on ``event.part`` (pydantic-ai >= 0.7).
    """
    if hasattr(event, field):
        return getattr(event, field)
    part = getattr(event, "part", None)
    if part is not None and hasattr(part, field):
        return getattr(part, field)
    return default


def _tool_result_content(event: FunctionToolResultEvent) -> str:
    """Return the string content of a tool result event."""
    content = getattr(event, "content", None)
    if content is None:
        # Current pydantic-ai stores the payload in part.content.
        part = getattr(event, "part", None)
        content = getattr(part, "content", None)
    if content is None:
        # Older releases used result.content; some stored result directly.
        result = getattr(event, "result", None)
        if result is not None and not hasattr(result, "content"):
            content = result
        else:
            content = (
                getattr(result, "content", "") if result is not None else ""
            )
    if not isinstance(content, str):
        return json.dumps(content, ensure_ascii=False, default=str)
    return content


def _tool_event_to_sse(event) -> dict | None:
    """Convert a tool call/result event into an SSE event dict.

    Shared by the ModelRequestNode and CallToolsNode branches so the
    tool-event mapping is defined exactly once for both text and
    vision turns. Returns ``None`` for non-tool events.
    """
    if isinstance(event, FunctionToolCallEvent):
        return {
            "type": "tool_call",
            "tool": _tool_call_field(event, "tool_name", ""),
            "args": _tool_call_field(event, "args", {}),
            "tool_call_id": _tool_call_field(event, "tool_call_id", ""),
        }
    if isinstance(event, FunctionToolResultEvent):
        return {
            "type": "tool_result",
            "tool": _tool_call_field(event, "tool_name", ""),
            "tool_call_id": _tool_call_field(event, "tool_call_id", ""),
            "result": _tool_result_content(event),
        }
    return None


def _iter_chunk_events(delta: str):
    """Yield chunk SSE events for a text delta.

    Large deltas are split into ~2 character pieces for a smoother
    typewriter effect on the frontend. Shared by the run_stream
    fallback and the graph-driven branch.
    """
    if len(delta) > 2:
        for i in range(0, len(delta), 2):
            yield {"type": "chunk", "delta": delta[i : i + 2]}
    else:
        yield {"type": "chunk", "delta": delta}


def _latest_context_tokens(agent_run) -> int | None:
    """Read prompt + output tokens from the latest provider response."""
    result = getattr(agent_run, "result", None)
    all_messages = getattr(result, "all_messages", None)
    if not callable(all_messages):
        return None
    messages = all_messages()
    for message in reversed(messages):
        if not isinstance(message, ModelResponse):
            continue
        usage_value = getattr(message, "usage", None)
        usage = usage_value() if callable(usage_value) else usage_value
        if usage is None:
            return None
        input_tokens = getattr(usage, "input_tokens", 0) or 0
        output_tokens = getattr(usage, "output_tokens", 0) or 0
        return input_tokens + output_tokens
    return None


_JOB_ACTION_RE = re.compile(
    r"提交|执行|运行|submit|execute|run", re.IGNORECASE
)
_JOB_TARGET_RE = re.compile(
    r"作业|任务|线路|电路|qasm|job|task|circuit|quantum", re.IGNORECASE
)
_JOB_NEGATIVE_RE = re.compile(
    r"不要提交|不提交|无需提交|不用提交|不要执行|不执行|不要运行|"
    r"如何提交|怎么提交|提交步骤|提交方法|仅.{0,8}不提交|"
    r"do not submit|don't submit|how to submit",
    re.IGNORECASE,
)
_JOB_RESULT_RE = re.compile(
    r"分析|结果|测量|统计|概率|counts?|analy[sz]e|results?|measurement",
    re.IGNORECASE,
)
_JOB_RESULT_WAIT_SECONDS = 60.0
_JOB_RESULT_POLL_INTERVAL_SECONDS = 0.5


def _is_job_execution_request(message: str) -> bool:
    """Return whether the user explicitly asks to execute quantum work."""
    text = message or ""
    return bool(
        _JOB_ACTION_RE.search(text)
        and _JOB_TARGET_RE.search(text)
        and not _JOB_NEGATIVE_RE.search(text)
    )


def _with_runtime_context(prompt):
    """Add fresh request time without changing the persisted user message."""
    now = datetime.now().astimezone()
    context = (
        "【运行时上下文】\n"
        f"- 本轮请求的当前时间：{now.isoformat(timespec='seconds')}。\n"
        "- 回答当前时间、今天、最新等时间相关表述时，必须以上述时间为准，"
        "不得使用训练知识中的日期代替。设备当前状态仍须以 MCP 工具的真实"
        "返回为准。"
    )
    if isinstance(prompt, list):
        return [context, *prompt]
    return f"{context}\n\n{prompt}"


_TOOL_PROGRESS_TEXT = {
    "qcos_list_devices": (
        "正在查询设备清单和实时状态。",
        "设备数据已返回，正在整理设备状态。",
    ),
    "qcos_get_device_detail": (
        "正在查询指定设备的实时状态。",
        "设备详情已返回，正在整理设备状态。",
    ),
    "qcos_submit_job": (
        "正在提交作业并等待服务端确认。",
        "提交接口已返回，正在核验作业 ID 和后续执行状态。",
    ),
    "qcos_get_job_status": (
        "正在查询作业执行状态。",
        "作业状态已更新。",
    ),
    "qcos_get_job_result": (
        "正在获取真实作业结果。",
        "作业结果已返回，正在生成测量数据分析。",
    ),
}


def _tool_progress_text(event: dict) -> str:
    """Return a safe operational milestone for a tool event."""
    tool = event.get("tool")
    if not isinstance(tool, str):
        return ""
    texts = _TOOL_PROGRESS_TEXT.get(tool)
    if not texts:
        return ""
    return texts[0] if event.get("type") == "tool_call" else texts[1]


def _decode_tool_result(content) -> dict | list | str:
    """Decode a JSON tool payload, including one extra encoded layer."""
    value = content
    for _ in range(2):
        if not isinstance(value, str):
            break
        try:
            value = json.loads(value)
        except (TypeError, ValueError):
            break
    return value


def _decode_tool_args(args) -> dict:
    """Decode JSON-string tool arguments emitted by pydantic-ai."""
    if isinstance(args, dict):
        return args
    if isinstance(args, str):
        try:
            decoded = json.loads(args)
        except ValueError:
            return {}
        return decoded if isinstance(decoded, dict) else {}
    return {}


# Job IDs are server-generated UUIDs; wirecut engines append short
# suffixes for sub-jobs (`<uuid>_s0`). Models that fabricate IDs also
# commonly invent `job-xxx`-shaped tokens. Well-known JSON field names
# (job_id, job_name, ...) must never be treated as an ID token.
_JOB_ID_TOKEN_RE = re.compile(
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
    r"(?:_[0-9a-z]+)?"
    r"|\bjob[-_](?!id|name|status|type|priority|stats|result|results)"
    r"[0-9a-z][0-9a-z_-]{2,}\b",
    re.IGNORECASE,
)


def _extract_job_id_tokens(text) -> set[str]:
    """Return job-id-like tokens found in a text or JSON payload.

    Matching is case-insensitive: the backend emits lowercase UUIDs
    but models may echo them in any case.
    """
    if not text:
        return set()
    if not isinstance(text, str):
        text = json.dumps(text, ensure_ascii=False, default=str)
    return {
        match.group(0).lower() for match in _JOB_ID_TOKEN_RE.finditer(text)
    }


def _unverified_job_ids_in(text: str, verified: set[str]) -> list[str]:
    """Return sorted job-id tokens in ``text`` missing from ``verified``."""
    return sorted(_extract_job_id_tokens(text) - verified)


def _unverified_job_id_warning(unverified: list[str]) -> str:
    """Render the user-visible caution appended below an unverified answer."""
    listed = "、".join(f"`{job_id}`" for job_id in unverified)
    return (
        "\n\n【作业数据核验提示】上述回答中出现的作业 ID "
        f"{listed} 未对应本轮任何真实 MCP 工具返回，"
        "可能为模型推测，请勿直接采信；"
        '可通过"查询我的作业列表"核实真实作业 ID 与状态。'
    )


class _JobExecutionGuard:
    """Collect real MCP evidence and render a non-fabricable job response."""

    def __init__(self, user_message: str):
        self.submit_required = _is_job_execution_request(user_message)
        self.result_required = self.submit_required and bool(
            _JOB_RESULT_RE.search(user_message or "")
        )
        self.submit_attempted = False
        self.submit_calls: list[dict] = []
        self.submit_results: list[dict | list | str] = []
        self.submissions: dict[str, dict] = {}
        self.statuses: dict[str, dict] = {}
        self.job_results: dict[str, dict] = {}
        self.calls: dict[str, dict] = {}
        self.model_text_parts: list[str] = []
        # Every job-id-like token that genuinely flowed through a real
        # tool call or tool result this turn, regardless of the tool.
        # Used by the post-output verifier below.
        self.evidence_job_ids: set[str] = set()

    def observe(self, event: dict) -> None:
        """Record only genuine tool-call and tool-result SSE events."""
        event_type = event.get("type")
        tool = event.get("tool", "")
        call_id = str(event.get("tool_call_id") or "")
        if event_type == "tool_call":
            event = {**event, "args": _decode_tool_args(event.get("args"))}
            self.evidence_job_ids.update(
                _extract_job_id_tokens(event.get("args"))
            )
            if call_id:
                self.calls[call_id] = event
            if tool == "qcos_submit_job":
                self.submit_attempted = True
                self.submit_calls.append(event.get("args") or {})
            return
        if event_type != "tool_result":
            return

        self.evidence_job_ids.update(
            _extract_job_id_tokens(event.get("result", ""))
        )
        call = self.calls.get(call_id, {})
        args = call.get("args") or {}
        payload = _decode_tool_result(event.get("result", ""))
        if tool == "qcos_submit_job":
            self.submit_results.append(payload)
            if not isinstance(payload, dict):
                return
            job_id = payload.get("job_id")
            if not isinstance(job_id, str) or not job_id.strip():
                return
            job_id = job_id.strip()
            self.submissions[job_id] = {"result": payload, "args": args}
            if payload.get("job_status"):
                self.statuses[job_id] = payload
            return

        if tool not in ("qcos_get_job_status", "qcos_get_job_result"):
            return
        if not isinstance(payload, dict) or payload.get("error"):
            return
        expected_id = args.get("job_id")
        actual_id = payload.get("job_id") or expected_id
        if not isinstance(actual_id, str) or not actual_id:
            return
        if expected_id and actual_id != expected_id:
            return
        if actual_id not in self.submissions:
            return
        if tool == "qcos_get_job_status":
            self.statuses[actual_id] = payload
        else:
            self.job_results[actual_id] = payload
            if payload.get("job_status"):
                self.statuses[actual_id] = payload

    @property
    def job_id(self) -> str | None:
        """Return the first server-confirmed ID from this run."""
        return next(iter(self.submissions), None)

    @property
    def submission_args(self) -> dict:
        job_id = self.job_id
        if job_id is None:
            return {}
        return self.submissions.get(job_id, {}).get("args", {})

    @property
    def current_status(self) -> str:
        job_id = self.job_id
        if job_id is None:
            return "UNKNOWN"
        payload = self.statuses.get(job_id, {})
        return str(payload.get("job_status") or "UNKNOWN")

    def should_retry(self, retried: bool) -> bool:
        """Retry only when submission was never attempted; avoid duplicates."""
        return (
            self.submit_required
            and not retried
            and not self.submit_attempted
            and not self.submissions
        )

    @staticmethod
    def retry_prompt(prompt):
        """Add a mandatory tool-call instruction to the retry turn."""
        instruction = (
            "上一次响应没有调用 qcos_submit_job，因此未提交任何作业。"
            "现在必须根据用户线路实际调用 qcos_submit_job；"
            "OPENQASM 2.0 使用 code_type='qasm2'，backend 和 shots "
            "严格采用用户指定值。"
            "禁止直接输出作业 ID、提交成功、状态或测量结果。"
        )
        if isinstance(prompt, list):
            return [f"{prompt[0]}\n\n{instruction}", *prompt[1:]]
        return f"{prompt}\n\n{instruction}"

    def extract_qasm(self) -> str:
        """Extract a complete QASM 2.0 circuit from the model's draft."""
        text = "".join(self.model_text_parts).replace("\r\n", "\n")
        candidates = re.findall(r"```[^\n]*\n([\s\S]*?)```", text)
        if re.match(r"^\s*OPENQASM\s+2\.0\s*;", text, re.IGNORECASE):
            candidates.append(text)
        for candidate in candidates:
            qasm = candidate.strip()
            if not re.match(r"^OPENQASM\s+2\.0\s*;", qasm, re.IGNORECASE):
                continue
            if not re.search(r"\bqreg\s+\w+\[\d+\]\s*;", qasm, re.IGNORECASE):
                continue
            return qasm
        return ""

    def direct_submit_args(self, user_message: str) -> dict | None:
        """Build real submit arguments only from QASM and explicit settings."""
        qasm = self.extract_qasm()
        if not qasm:
            return None
        backend = extract_backend_from_message(user_message)
        shots = extract_shots_from_message(user_message)
        args = {
            "source_code": [qasm],
            "code_type": "qasm2",
            "shots": shots if shots is not None else 1024,
            "job_name": "ai_circuit_image",
        }
        if backend:
            args["backend"] = backend
        return args

    def _submit_error(self) -> str:
        if not self.submit_results:
            return ""
        payload = self.submit_results[-1]
        if isinstance(payload, dict):
            detail = payload.get("error") or payload.get("message") or ""
        else:
            detail = str(payload)
        return str(detail).strip()[:500]

    @staticmethod
    def _find_counts(value) -> dict | None:
        """Find a bitstring-to-count mapping in a real result payload."""
        if isinstance(value, list):
            for item in value:
                found = _JobExecutionGuard._find_counts(item)
                if found is not None:
                    return found
            return None
        if not isinstance(value, dict):
            return None
        if value and all(
            re.fullmatch(r"[01]+", str(key))
            and isinstance(count, (int, float))
            for key, count in value.items()
        ):
            return value
        for key in ("results", "counts", "data"):
            if key in value:
                found = _JobExecutionGuard._find_counts(value[key])
                if found is not None:
                    return found
        return None

    def render_response(self) -> str:
        """Render only server-confirmed submission fields and measurements."""
        job_id = self.job_id
        if not job_id:
            error = self._submit_error()
            if self.submit_attempted:
                detail = (
                    f"工具返回错误：{error}"
                    if error
                    else ("工具未返回服务端确认的非空 job_id。")
                )
            else:
                detail = (
                    "模型未实际调用 qcos_submit_job，未生成任何真实 job_id。"
                )
            return (
                "本次未能真实提交量子作业。为防止伪造数据，未展示模型生成的"
                f"作业 ID、完成状态或测量结果。\n\n{detail}\n\n"
                "请确认当前使用的是支持 MCP 工具调用的内置视觉模型，"
                "并检查 qutip_sim 设备状态后重试。"
            )

        args = self.submission_args
        submitted = self.submissions[job_id]["result"]
        source_code = (
            submitted.get("source_code") or args.get("source_code") or ""
        )
        if isinstance(source_code, list):
            source_code = "\n\n".join(str(item) for item in source_code)
        lines = [
            "以下作业信息来自本轮真实 QCOS MCP 调用，并非模型推测。",
            "",
        ]
        if source_code:
            lines.extend([
                "### 实际提交的 QASM 2.0（由模型从图片转录）",
                "",
                "```qasm",
                source_code,
                "```",
                "",
            ])
        lines.extend([
            f"- 作业 ID：`{job_id}`",
            f"- 当前真实状态：`{self.current_status}`",
        ])
        backend = submitted.get("backend") or args.get("backend")
        flavor_id = submitted.get("flavor_id") or args.get("flavor_id")
        shots = submitted.get("shots", args.get("shots"))
        if backend:
            lines.append(f"- 后端：`{backend}`")
        if flavor_id:
            lines.append(f"- Flavor ID：`{flavor_id}`")
        if shots is not None:
            lines.append(f"- shots：`{shots}`")

        result = self.job_results.get(job_id)
        if result is None:
            if self.result_required:
                lines.extend([
                    "",
                    "尚未从 qcos_get_job_result 获得真实执行结果，"
                    "因此未生成测量计数或概率分析。",
                ])
            return "\n".join(lines)

        counts = self._find_counts(result.get("results"))
        lines.extend(["", "### 真实测量结果分析"])
        if counts:
            total = sum(counts.values())
            lines.extend([
                "",
                "| 测量态 | 真实次数 | 真实概率 |",
                "|---|---:|---:|",
            ])
            for state, count in sorted(counts.items()):
                probability = count / total if total else 0
                lines.append(f"| `{state}` | {count} | {probability:.2%} |")
            lines.append(f"\n测量态总数：{len(counts)}；总计数：{total}。")
            top_state, top_count = max(
                counts.items(), key=lambda item: item[1]
            )
            top_probability = top_count / total if total else 0
            lines.append(
                f"占比最高的测量态为 `{top_state}`，真实计数 {top_count}，"
                f"占比 {top_probability:.2%}。"
            )
        elif result.get("results"):
            lines.extend([
                "",
                "```json",
                json.dumps(
                    result["results"],
                    ensure_ascii=False,
                    indent=2,
                    default=str,
                ),
                "```",
            ])
        else:
            lines.append("\n作业结果中的 `results` 为空，未生成测量统计。")
        return "\n".join(lines)


class AiAgent:
    """Orchestrates a single AI chat session."""

    def __init__(
        self,
        user_id: str,
        session_id: str | None = None,
        model_id: str | None = None,
        reasoning_effort: str | None = None,
    ):
        self.user_id = user_id
        self.session_store = RedisSessionStore(user_id, session_id)
        self.session_id = self.session_store.session_id
        self.rag = RagRetriever() if Config.is_ai_agent_enabled() else None

        # Model selection priority: explicit request ID -> model saved
        # on the session (if still configured) -> first configured
        # entry. An explicitly requested unknown ID fails fast here,
        # before any streaming starts; session-saved IDs are resolved
        # lazily in chat_stream because Redis access is async.
        self._requested_model_id = model_id
        if model_id is not None:
            Config.AI_AGENT.resolve_model(model_id)
        self.model_id: str | None = model_id
        if reasoning_effort not in (None, "low", "medium", "high"):
            raise ValueError(
                f"unsupported reasoning effort: {reasoning_effort}"
            )
        self._reasoning_effort_override = reasoning_effort
        # Actual upstream model name used for the current turn
        # (text MODEL or vision VISION_MODEL-or-MODEL).
        self._upstream_model: str | None = None

        # Build agents lazily to avoid import-time side effects
        self._text_agent = None
        self._vision_agent = None

    async def _resolve_session_model(self) -> str:
        """Resolve the effective model ID for this turn.

        Explicit request IDs win; otherwise the session-saved model is
        reused when it still exists in the configuration (a deleted
        model safely falls back to the default and is repaired on the
        next append); new sessions use the first configured entry.
        """
        if self._requested_model_id is not None:
            return self._requested_model_id
        try:
            info = await self.session_store.get_session_info()
        except Exception:
            logger.debug("Failed to read session model", exc_info=True)
            info = None
        if info and info.model_id:
            try:
                Config.AI_AGENT.resolve_model(info.model_id)
                return info.model_id
            except UnknownAIModelError:
                logger.info(
                    "Session model %s is no longer configured; "
                    "falling back to the default model",
                    info.model_id,
                )
        return Config.AI_AGENT.default_model().ID

    @property
    def text_agent(self):
        if self._text_agent is None:
            self._text_agent = build_text_agent(
                self.model_id,
                reasoning_effort=self._reasoning_effort_override,
            )
        return self._text_agent

    @property
    def vision_agent(self):
        if self._vision_agent is None:
            # The vision agent DOES get MCP tools (same set as the
            # text agent) so "analyse this image then submit it" can
            # run the real tool chain instead of fabricating results.
            self._vision_agent = build_vision_agent(
                self.model_id,
                reasoning_effort=self._reasoning_effort_override,
            )
        return self._vision_agent

    @staticmethod
    def _build_message_history(
        history: list[dict], include_images: bool = True
    ) -> list[ModelMessage]:
        """Convert Redis-stored messages into pydantic-ai message_history.

        The session store persists plain ``{role, content, created_at,
        [attachments]}`` dicts. Pydantic-ai expects a list of
        ``ModelRequest`` (user prompts) and ``ModelResponse`` (assistant
        replies) objects wrapping typed parts. We rebuild the simplest
        possible message per turn: a ``UserPromptPart`` for user
        messages and a ``TextPart`` for assistant messages.

        ``include_images`` reflects the CURRENT model's vision
        capability: when the user switches to a model without image
        support, historical attachments must NOT be inlined as
        ``BinaryContent`` - the provider would reject the whole
        request (e.g. HTTP 400 "model does not support image input").
        In that case the text context is kept and attachments are
        replaced with a small placeholder note.

        Tool-call messages are intentionally NOT replayed: they are
        re-derivable from the model's tool-use + our persistence layer
        on the next turn, and replaying them risks confusing models
        that don't expect raw tool payloads in user-visible history.
        """
        messages: list[ModelMessage] = []
        for msg in history:
            role = msg.get("role")
            content = msg.get("content") or ""
            attachments = msg.get("attachments") or []
            if role == "user":
                content_parts: list = []
                if content:
                    content_parts.append(content)
                if attachments and not include_images:
                    content_parts.append(
                        f"[历史消息附加了 {len(attachments)} 张图片，"
                        "当前模型不支持图片输入，已省略图片内容]"
                    )
                else:
                    for att in attachments:
                        try:
                            image_bytes = base64.b64decode(att.get("data", ""))
                        except Exception as e:
                            # Skip malformed attachments rather than
                            # crash the whole history rebuild.
                            logger.debug(
                                "Skipping malformed attachment in history: %s",
                                e,
                            )
                            continue
                        content_parts.append(
                            BinaryContent(
                                data=image_bytes,
                                media_type=att.get("media_type", "image/png"),
                            )
                        )
                if not content_parts:
                    # Skip empty user turns - pydantic-ai rejects empty
                    # part lists.
                    continue
                # BinaryContent is user content, not a ModelRequest part.
                # Keep plain text prompts as strings for compatibility.
                prompt_content = (
                    content_parts[0]
                    if len(content_parts) == 1
                    and isinstance(content_parts[0], str)
                    else content_parts
                )
                messages.append(
                    ModelRequest(
                        parts=[UserPromptPart(content=prompt_content)]
                    )
                )
            elif role == "assistant":
                if not content:
                    continue
                messages.append(
                    ModelResponse(parts=[TextPart(content=content)])
                )
            # Other roles (system / tool) are not persisted to the
            # session store, so we silently ignore them.
        return messages

    async def _retrieve_rag_context(self, query: str) -> str:
        """Retrieve relevant documentation chunks via RAG."""
        if not self.rag or not Config.is_ai_agent_enabled():
            return ""
        try:
            from wy_qcos.ai.rag.embedder import embed_single

            embedding = await embed_single(query)
            if not embedding:
                return ""
            chunks = await self.rag.retrieve(embedding)
            return format_chunks_for_prompt(chunks)
        except Exception as e:
            logger.warning(f"RAG retrieval failed, degrading to no-RAG: {e}")
            return ""

    def _validate_attachments(
        self, attachments: list[dict] | None
    ) -> list[dict]:
        """Validate and normalize image attachments."""
        if not attachments:
            return []
        cfg = Config.AI_AGENT
        if len(attachments) > cfg.IMAGE_MAX_COUNT_PER_MESSAGE:
            raise ValueError(
                f"Too many attachments: max {cfg.IMAGE_MAX_COUNT_PER_MESSAGE}"
            )
        validated = []
        for att in attachments:
            if att.get("kind") != "image":
                continue
            data = att.get("data", "")
            # base64 size approximation: 4/3 of raw bytes
            estimated_bytes = len(data) * 3 // 4
            if estimated_bytes > cfg.IMAGE_MAX_BYTES_PER_IMAGE:
                raise ValueError(
                    f"Image too large: max "
                    f"{cfg.IMAGE_MAX_BYTES_PER_IMAGE} bytes"
                )
            media_type = att.get("media_type", "image/png")
            if media_type not in (
                "image/png",
                "image/jpeg",
                "image/webp",
                "image/gif",
            ):
                raise ValueError(f"Unsupported image type: {media_type}")
            validated.append({
                "kind": "image",
                "media_type": media_type,
                "data": data,
                "size_bytes": estimated_bytes,
            })
        return validated

    @staticmethod
    async def _call_job_tool(
        tool_name: str,
        args: dict,
        deps: AiDeps,
        guard: _JobExecutionGuard,
    ) -> tuple[list[dict], bool]:
        """Call a real MCP job tool and convert its response to SSE events."""
        call_id = str(uuid.uuid4())
        call_event = {
            "type": "tool_call",
            "tool": tool_name,
            "args": args,
            "tool_call_id": call_id,
        }
        guard.observe(call_event)
        try:
            with deps.auth_context():
                tool = getattr(mcp_server, tool_name)
                content = await tool(**args)
            succeeded = True
        except Exception as exc:
            content = json.dumps({"error": str(exc)}, ensure_ascii=False)
            succeeded = False
            logger.warning("Automatic %s failed: %s", tool_name, exc)
        result_event = {
            "type": "tool_result",
            "tool": tool_name,
            "tool_call_id": call_id,
            "result": content,
        }
        guard.observe(result_event)
        return [call_event, result_event], succeeded

    async def _submit_extracted_qasm(
        self,
        guard: _JobExecutionGuard,
        deps: AiDeps,
        user_message: str,
    ) -> list[dict]:
        """Use a real MCP submit call when a vision model cannot call tools."""
        if guard.submit_attempted or guard.submissions:
            return []
        args = guard.direct_submit_args(user_message)
        if args is None:
            return []
        logger.warning(
            "Vision/model response contained QASM but no tool call; "
            "submitting the extracted circuit through qcos_submit_job"
        )
        events, _succeeded = await self._call_job_tool(
            "qcos_submit_job", args, deps, guard
        )
        return events

    async def _complete_job_execution(
        self, guard: _JobExecutionGuard, deps: AiDeps
    ) -> AsyncGenerator[dict, None]:
        """Poll and fetch real results when the user requested analysis."""
        job_id = guard.job_id
        if not job_id or not guard.result_required:
            return
        terminal_errors = {
            Constant.JOB_STATUS_FAILED,
            Constant.JOB_STATUS_CANCELLED,
            Constant.JOB_STATUS_DELETED,
        }
        deadline = time.monotonic() + _JOB_RESULT_WAIT_SECONDS
        while job_id not in guard.job_results:
            status = guard.current_status
            if status in terminal_errors:
                return
            if status == Constant.JOB_STATUS_COMPLETED:
                events, succeeded = await self._call_job_tool(
                    "qcos_get_job_result", {"job_id": job_id}, deps, guard
                )
                for event in events:
                    yield event
                if not succeeded:
                    return
                continue
            if time.monotonic() >= deadline:
                return
            events, succeeded = await self._call_job_tool(
                "qcos_get_job_status", {"job_id": job_id}, deps, guard
            )
            for event in events:
                yield event
            if not succeeded:
                return
            if guard.current_status not in (
                Constant.JOB_STATUS_COMPLETED,
                *terminal_errors,
            ):
                await asyncio.sleep(_JOB_RESULT_POLL_INTERVAL_SECONDS)

    async def chat_stream(
        self,
        user_message: str,
        enable_rag: bool = True,
        attachments: list[dict] | None = None,
    ) -> AsyncGenerator[dict, None]:
        """Stream a chat response as SSE events.

        Yields dicts with keys:
            - type: "chunk" | "tool_call" | "tool_result" | "done" | "error"
            - delta: text chunk (for type="chunk")
            - tool / args / result: tool call info
            - message_id: final message ID (for type="done")
            - usage: token usage dict (for type="done"), when available
        """
        # Resolve the effective model first: explicit invalid IDs and
        # vision-incompatible attachments must fail before streaming.
        self.model_id = await self._resolve_session_model()
        resolved_model = Config.AI_AGENT.resolve_model(self.model_id)
        self._upstream_model = resolved_model.model
        attachments = self._validate_attachments(attachments)
        has_images = bool(attachments)
        if has_images:
            vision = Config.AI_AGENT.resolve_vision(self.model_id)
            if vision is None:
                raise ValueError(
                    f"AI model '{self.model_id}' does not support "
                    "image attachments"
                )
            # Record the actual upstream vision model for this turn.
            self._upstream_model = vision.model
        # Populated from the agent_run's ``usage()`` once the run ends
        # successfully. ``None`` means the backend did not report
        # token statistics (e.g. local providers without a usage API).
        token_usage: dict | None = None
        t_start = time.monotonic()
        logger.info(
            "AI chat_stream start: user=%s session=%s model=%s images=%s",
            self.user_id,
            self.session_id,
            self.model_id,
            len(attachments),
        )

        # 1. Load history
        t_history = time.monotonic()
        history = await self.session_store.get_messages()
        logger.info(
            "AI chat_stream history loaded in %.3fs: %d msgs",
            time.monotonic() - t_history,
            len(history),
        )
        # Convert the raw Redis dicts into pydantic-ai's typed
        # ``message_history`` so the LLM sees prior turns. Historical
        # image attachments are only inlined when the CURRENT model
        # supports vision - otherwise the provider would reject the
        # request with "model does not support image input".
        vision_capable = (
            Config.AI_AGENT.resolve_vision(self.model_id) is not None
        )
        message_history = self._build_message_history(
            history, include_images=vision_capable
        )

        # 2. Optional RAG (skip for image messages)
        rag_context = ""
        if enable_rag and not has_images:
            t_rag = time.monotonic()
            rag_context = await self._retrieve_rag_context(user_message)
            logger.info(
                "AI chat_stream RAG retrieved in %.3fs: %d chars",
                time.monotonic() - t_rag,
                len(rag_context),
            )

        # 3. Build deps
        deps = AiDeps(
            user_id=self.user_id,
            session_id=self.session_id,
            rag_context=rag_context,
            history=history,
            user_message=user_message,
        )
        logger.debug(
            "AI chat_stream deps ready: rag_context=%d chars",
            len(rag_context),
        )

        # 4. Route to text or vision agent. BOTH turn types share the
        # same Agent.iter() graph below, so an image turn can also run
        # the real submit/status/result tool chain after transcribing
        # the picture - the model no longer has to fabricate a job id
        # and counts because it has real tools available.
        final_response_parts: list[str] = []
        progress_seen: set[tuple] = set()
        has_thinking = False
        job_guard = _JobExecutionGuard(user_message)
        try:
            prompt: str | list[str | BinaryContent]
            if has_images:
                prompt = [user_message]
                for att in attachments:
                    image_bytes = base64.b64decode(att["data"])
                    prompt.append(
                        BinaryContent(
                            data=image_bytes,
                            media_type=att["media_type"],
                        )
                    )
                active_agent = self.vision_agent
            else:
                prompt = user_message
                active_agent = self.text_agent
            t_run_stream = time.monotonic()
            logger.info(
                "AI chat_stream agent ready at +%.3fs (vision=%s)",
                time.monotonic() - t_start,
                has_images,
            )

            def progress_event(text: str) -> dict:
                """Show safe milestones in the collapsible thinking panel."""
                return {
                    "type": "thinking",
                    "delta": f"【阶段进展】{text}\n",
                }

            def tool_progress_event(event: dict) -> dict | None:
                """Create at most one milestone for each tool event."""
                text = _tool_progress_text(event)
                if not text:
                    return None
                key = (
                    event.get("type"),
                    event.get("tool"),
                    event.get("tool_call_id"),
                )
                if key in progress_seen:
                    return None
                progress_seen.add(key)
                return progress_event(text)

            async def stream_agent_turn(turn_prompt):
                """Stream one model turn and record real tool evidence."""
                nonlocal token_usage, has_thinking
                # Drive the graph manually so tool events are visible. For
                # job-execution turns, model prose is deliberately withheld;
                # the final answer is rendered from tool evidence instead.
                if not (_ModelRequestNode and _CallToolsNode and _End):
                    async with active_agent.run_stream(
                        turn_prompt,
                        deps=deps,
                        message_history=message_history,
                    ) as result:
                        async for chunk in result.stream_text(delta=True):
                            if job_guard.submit_required:
                                job_guard.model_text_parts.append(chunk)
                                continue
                            final_response_parts.append(chunk)
                            for chunk_event in _iter_chunk_events(chunk):
                                yield chunk_event
                    return

                first_node_logged = False
                async with active_agent.iter(
                    turn_prompt,
                    deps=deps,
                    message_history=message_history,
                ) as agent_run:
                    async for node in agent_run:
                        if not first_node_logged:
                            logger.info(
                                "AI chat_stream first agent node at "
                                "+%.3fs: %s",
                                time.monotonic() - t_run_stream,
                                type(node).__name__,
                            )
                            first_node_logged = True

                        if isinstance(node, _ModelRequestNode):
                            async with node.stream(agent_run.ctx) as stream:
                                async for event in stream:
                                    thinking_delta = _extract_thinking_delta(
                                        event
                                    )
                                    text_delta = _extract_text_delta(event)
                                    if thinking_delta:
                                        has_thinking = True
                                        # Keep genuine reasoning visible even
                                        # when final job data is guarded.
                                        yield {
                                            "type": "thinking",
                                            "delta": thinking_delta,
                                        }
                                    elif text_delta:
                                        if job_guard.submit_required:
                                            # Keep the draft internally for
                                            # QASM extraction, never stream
                                            # its unverified job claims.
                                            job_guard.model_text_parts.append(
                                                text_delta
                                            )
                                        else:
                                            final_response_parts.append(
                                                text_delta
                                            )
                                            for (
                                                chunk_event
                                            ) in _iter_chunk_events(
                                                text_delta
                                            ):
                                                yield chunk_event
                                    else:
                                        tool_event = _tool_event_to_sse(event)
                                        if tool_event:
                                            job_guard.observe(tool_event)
                                            progress = tool_progress_event(
                                                tool_event
                                            )
                                            if progress:
                                                yield progress
                                            yield tool_event
                        elif isinstance(node, _CallToolsNode):
                            async with node.stream(agent_run.ctx) as stream:
                                async for event in stream:
                                    tool_event = _tool_event_to_sse(event)
                                    if tool_event:
                                        job_guard.observe(tool_event)
                                        progress = tool_progress_event(
                                            tool_event
                                        )
                                        if progress:
                                            yield progress
                                        yield tool_event
                    try:
                        usage_value = getattr(agent_run, "usage", None)
                        usage_obj = (
                            usage_value()
                            if callable(usage_value)
                            else usage_value
                        )
                        if usage_obj is not None:
                            token_usage = {
                                "input_tokens": getattr(
                                    usage_obj, "input_tokens", 0
                                )
                                or 0,
                                "output_tokens": getattr(
                                    usage_obj, "output_tokens", 0
                                )
                                or 0,
                                "total_tokens": getattr(
                                    usage_obj, "total_tokens", 0
                                )
                                or 0,
                                "context_window": (
                                    resolved_model.context_window
                                ),
                                "context_tokens": _latest_context_tokens(
                                    agent_run
                                ),
                            }
                    except Exception:
                        logger.debug(
                            "Failed to read agent_run.usage()",
                            exc_info=True,
                        )

            if job_guard.submit_required:
                has_thinking = True
                yield {
                    "type": "thinking",
                    "delta": "正在解析线路并准备真实提交。作业 ID、状态和结果"
                    "仅以 QCOS MCP 工具返回为准。\n",
                }
                yield progress_event("正在解析线路并准备真实提交。")
            base_prompt = _with_runtime_context(prompt)
            turn_prompt = base_prompt
            retried = False
            while True:
                async for event in stream_agent_turn(turn_prompt):
                    yield event
                if (
                    job_guard.submit_required
                    and not job_guard.submit_attempted
                ):
                    fallback_events = await self._submit_extracted_qasm(
                        job_guard, deps, user_message
                    )
                    for event in fallback_events:
                        progress = tool_progress_event(event)
                        if progress:
                            yield progress
                        yield event
                    if fallback_events:
                        break
                # A retry is safe only when the graph confirms that no
                # submission call was made. Never retry after a failed or
                # malformed submit response, since the backend may have
                # accepted the job despite the missing response.
                can_observe_tools = bool(
                    _ModelRequestNode and _CallToolsNode and _End
                )
                if can_observe_tools and job_guard.should_retry(retried):
                    retried = True
                    turn_prompt = job_guard.retry_prompt(base_prompt)
                    logger.warning(
                        "AI job execution produced no submit call; retrying "
                        "with mandatory qcos_submit_job instruction"
                    )
                    continue
                break

            if job_guard.submit_required and job_guard.job_id:
                async for event in self._complete_job_execution(
                    job_guard, deps
                ):
                    progress = tool_progress_event(event)
                    if progress:
                        yield progress
                    yield event
        except Exception as exc:
            logger.exception("AI agent stream failed")
            error_detail = _describe_llm_error(exc, self._upstream_model)
            failure_message = f"抱歉，AI 智能体思考失败：{error_detail}"
            partial_response = "".join(final_response_parts)
            response_delta = (
                f"\n\n{failure_message}"
                if partial_response
                else failure_message
            )
            failed_response = f"{partial_response}{response_delta}"
            # Send the visible answer before persistence so provider errors
            # (for example HTTP 429) are not hidden by a slow session store.
            yield {"type": "chunk", "delta": response_delta}
            try:
                await self.session_store.append(
                    "user",
                    user_message,
                    attachments=attachments,
                    model_id=self.model_id,
                )
                await self.session_store.append(
                    "assistant",
                    failed_response,
                    model_id=self.model_id,
                    model=self._upstream_model,
                )
            except Exception:
                logger.exception("Failed to persist AI agent failure")
            yield {"type": "error", "error": error_detail}
            return

        # 5. Persist messages. Job-execution turns use only a deterministic
        # response rendered from genuine tool results; model-generated job
        # IDs, completion claims, and counts are never persisted or shown.
        if job_guard.submit_required:
            final_response = job_guard.render_response()
            yield {"type": "chunk", "delta": final_response}
        else:
            final_response = "".join(final_response_parts)
            if not final_response.strip():
                if has_thinking:
                    final_response = (
                        "抱歉，AI 智能体在思考阶段未生成最终回复，可能是输出 "
                        "Token 已耗尽。请增大模型 Token 限额或缩短输入后重试。"
                    )
                else:
                    final_response = (
                        "抱歉，AI 智能体未生成回复，请检查模型配置或稍后重试。"
                    )
                yield {"type": "chunk", "delta": final_response}

        # 5b. Post-output job-id verification (structural backstop for the
        # prompt-level integrity rules). Chunks were already streamed to
        # the frontend, so fabrication cannot be silently deleted here;
        # instead the answer is visibly flagged and the caution is
        # persisted so the next turn sees it. Verified IDs are those that
        # genuinely flowed through a real tool call/result this turn, plus
        # IDs the user supplied verbatim (this turn or in history).
        verified_ids = set(job_guard.evidence_job_ids)
        verified_ids.update(_extract_job_id_tokens(user_message))
        for history_message in history:
            if history_message.get("role") == "user":
                verified_ids.update(
                    _extract_job_id_tokens(history_message.get("content"))
                )
        unverified_ids = _unverified_job_ids_in(final_response, verified_ids)
        if unverified_ids:
            logger.warning(
                "AI response contained job ids with no tool evidence; "
                "appending verification caution: %s",
                unverified_ids,
            )
            caution = _unverified_job_id_warning(unverified_ids)
            yield {"type": "chunk", "delta": caution}
            final_response = f"{final_response}{caution}"

        await self.session_store.append(
            "user",
            user_message,
            attachments=attachments,
            model_id=self.model_id,
        )
        await self.session_store.append(
            "assistant",
            final_response,
            model_id=self.model_id,
            model=self._upstream_model,
        )

        done_event: dict = {
            "type": "done",
            "message_id": self.session_id,
            "model_id": self.model_id,
            "model": self._upstream_model,
        }
        if token_usage:
            done_event["usage"] = token_usage
        yield done_event
