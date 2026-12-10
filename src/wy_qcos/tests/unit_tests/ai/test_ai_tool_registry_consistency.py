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

"""Consistency lock for the three hand-maintained tool inventories.

QCOS AI tooling keeps three parallel lists of MCP tools:

1. ``api/mcp/mcp_server.py`` - the MCP server implementations,
2. ``ai/tools/mcp_tools.py`` - the pydantic-ai ``@agent.tool``
   wrappers the WebUI agent actually registers,
3. the tool catalogue sections inside ``DEFAULT_AI_SYSTEM_PROMPT`` -
   what the model is told it can call.

Nothing forces these to stay in sync, so a new tool can silently miss
the prompt (the model never calls it) or the prompt can describe a
tool that is not registered (the model hallucinates calls). These
tests fail CI the moment the three lists drift apart.
"""

import ast
import re
from pathlib import Path

import pytest

from wy_qcos.common.constant import DEFAULT_AI_SYSTEM_PROMPT

# ``qcos_read_file`` is a WebUI-agent-only convenience tool (reading
# local source/docs); it has no MCP-server counterpart by design.
AGENT_ONLY_TOOLS = {"qcos_read_file"}

_REPO_ROOT = Path(__file__).resolve().parents[5]
_MCP_SERVER = _REPO_ROOT / "src" / "wy_qcos" / "api" / "mcp" / "mcp_server.py"
_MCP_TOOLS = _REPO_ROOT / "src" / "wy_qcos" / "ai" / "tools" / "mcp_tools.py"

_TOOL_NAME_RE = re.compile(r"qcos_[a-z0-9_]+", re.IGNORECASE)

# Section titles that introduce the tool catalogue in the system
# prompt. Only these sections list callable tools; other parts of the
# prompt contain qcos_* metric names in LogsQL examples, which are not
# tools and must not participate in the comparison.
_TOOL_CATALOGUE_SECTIONS = (
    "【可用工具 - 必须通过 function calling 调用，禁止只用文字描述】",
    "【可观测性工具 - 代理到 Prometheus / Alertmanager / VictoriaLogs】",
    "【管理、变更与诊断工具 - 已全量注册 MCP 能力】",
)
_CATALOGUE_END_MARKERS = (
    "【日志与可观测性分析使用指引】",
    "【变更操作约束】",
)


def _qcos_functions(path: Path) -> set[str]:
    """Return every ``qcos_*`` function defined anywhere in a module."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return {
        node.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and re.fullmatch(r"qcos_[a-z0-9_]+", node.name)
    }


def _prompt_catalogue_tools() -> set[str]:
    """Extract tool names from the catalogue sections of the prompt."""
    sections: list[str] = []
    remaining = DEFAULT_AI_SYSTEM_PROMPT
    for title in _TOOL_CATALOGUE_SECTIONS:
        start = remaining.find(title)
        assert start >= 0, f"catalogue section missing from prompt: {title}"
        body_start = start + len(title)
        end = len(remaining)
        for marker in _CATALOGUE_END_MARKERS:
            marker_at = remaining.find(marker, body_start)
            if marker_at >= 0:
                end = min(end, marker_at)
        sections.append(remaining[body_start:end])
    return set(_TOOL_NAME_RE.findall("\n".join(sections)))


def _agent_tools() -> set[str]:
    return _qcos_functions(_MCP_TOOLS)


def _server_tools() -> set[str]:
    return _qcos_functions(_MCP_SERVER)


def test_agent_and_mcp_server_inventories_match():
    """Every MCP server tool must be wrapped and registered for the agent."""
    assert _agent_tools() - AGENT_ONLY_TOOLS == _server_tools()


def test_prompt_documents_every_registered_tool():
    """The model must be told about every tool it can actually call."""
    missing = _agent_tools() - _prompt_catalogue_tools()
    assert not missing, (
        "Registered agent tools missing from the prompt catalogue; "
        f"the model cannot discover them: {sorted(missing)}"
    )


def test_prompt_does_not_describe_unregistered_tools():
    """The catalogue must not advertise tools that are not registered."""
    advertised = _prompt_catalogue_tools() - _agent_tools()
    assert not advertised, (
        "Prompt catalogue describes tools that are not registered; "
        f"the model will hallucinate calls to them: {sorted(advertised)}"
    )


def test_catalogue_extraction_finds_the_expected_sections():
    """Sanity-check the parser against the real prompt content."""
    tools = _prompt_catalogue_tools()
    assert "qcos_submit_job" in tools
    assert "qcos_proxy_query_logs" in tools
    # Metric names appear only outside the catalogue sections.
    assert "qcos_system_cpu_count" not in tools


def test_files_exist():
    """Fail with a clear path message if the module layout moves."""
    assert _MCP_SERVER.is_file(), f"missing: {_MCP_SERVER}"
    assert _MCP_TOOLS.is_file(), f"missing: {_MCP_TOOLS}"


@pytest.mark.parametrize("module_path", [_MCP_SERVER, _MCP_TOOLS])
def test_no_duplicate_tool_definitions(module_path: Path):
    """Each tool function must be defined exactly once per module."""
    tree = ast.parse(module_path.read_text(encoding="utf-8"))
    names = [
        node.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name.startswith("qcos_")
    ]
    duplicates = {name for name in names if names.count(name) > 1}
    assert not duplicates, f"duplicate tool definitions: {duplicates}"
