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

"""Unit tests for configurable AI system prompts."""

import pytest

from wy_qcos.ai.llm.prompts import (
    build_system_prompt,
    build_vision_system_prompt,
)
from wy_qcos.common.config import AIAgentSection, Config


def test_prompts_forbid_fabricated_job_data():
    """Prompts must force real MCP data for jobs/devices."""
    text = build_system_prompt()
    vision = build_vision_system_prompt()
    # Text agent: real submit -> status -> result tool chain.
    assert "qcos_submit_job" in text
    assert "qcos_get_job_result" in text
    assert "禁止捏造" in text or "严禁" in text
    # Vision agent has the same MCP tools and must run the real chain.
    assert "qcos_submit_job" in vision
    assert "qcos_get_job_status" in vision
    assert "qcos_get_job_result" in vision
    assert "严禁" in vision


def test_vision_prompt_covers_qasm2_image_submission_chain():
    """Circuit-image requests must execute the requested real job chain."""
    prompt = build_vision_system_prompt()
    section = prompt.split("【线路图转 QASM2 并真实提交分析】", 1)[1]
    assert "不得只展示 QASM" in section
    assert "图片不清晰或无法可靠辨认时" in section
    assert "严禁猜测线路后提交" in section
    assert 'code_type="qasm2"' in section
    assert "qutip_sim、shots=1024" in section
    assert "禁止裸字符串及按行或字符拆分" in section
    submit_pos = section.index("实际调用 qcos_submit_job")
    status_pos = section.index("qcos_get_job_status", submit_pos)
    result_pos = section.index("qcos_get_job_result", status_pos)
    assert submit_pos < status_pos < result_pos
    assert "真实 job_id、真实最终状态和真实结果来源" in section


def test_default_prompt_lists_full_mcp_tool_set():
    """The prompt exposes read-only and explicitly managed capabilities."""
    prompt = build_system_prompt()
    expected = {
        "qcos_get_flavors",
        "qcos_get_device_groups",
        "qcos_get_drivers",
        "qcos_get_transpilers",
        "qcos_get_projects",
        "qcos_get_system_stats",
        "qcos_get_worker",
        "qcos_list_work_pools",
        "qcos_get_proxy",
        "qcos_login",
        "qcos_delete_jobs",
        "qcos_update_job",
        "qcos_set_device",
        "qcos_create_user",
        "qcos_update_role",
        "qcos_clear_login_logs",
        "qcos_restart_worker",
    }
    assert all(name in prompt for name in expected)
    assert "flavor_id, extra_specs" in prompt
    assert "dry_run, job_priority" in prompt
    assert "source_code 必须是 list[str]" in prompt
    assert "禁止猜测 ID 或扩大操作范围" in prompt
    assert "不得尝试绕过权限" in prompt


def test_model_identity_injected_into_prompts():
    """Resolved model identity is appended for self-introduction."""
    text = build_system_prompt(
        override=None, display_name="GLM-5.3", upstream_model="moma/glm-5.3"
    )
    assert "GLM-5.3" in text
    assert "moma/glm-5.3" in text
    assert "当前模型身份" in text
    vision = build_vision_system_prompt(
        override=None, display_name="Kimi-K3", upstream_model="moma/kimi-k3"
    )
    assert "Kimi-K3" in vision
    assert "moma/kimi-k3" in vision
    # No identity provided: prompts stay unchanged (legacy behaviour).
    assert "当前模型身份" not in build_system_prompt()


@pytest.fixture(autouse=True)
def restore_prompt_config():
    """Restore global prompt settings after each test."""
    Config.initialize()
    text_prompt = Config.AI_AGENT.SYSTEM_PROMPT
    vision_prompt = Config.AI_AGENT.VISION_SYSTEM_PROMPT
    yield
    Config.AI_AGENT.SYSTEM_PROMPT = text_prompt
    Config.AI_AGENT.VISION_SYSTEM_PROMPT = vision_prompt


def test_prompt_fields_default_to_empty():
    """Empty values preserve compatibility with existing deployments."""
    section = AIAgentSection()
    assert section.SYSTEM_PROMPT == ""
    assert section.VISION_SYSTEM_PROMPT == ""


def test_empty_prompts_use_builtin_defaults():
    """Built-in templates are used when no override is configured."""
    Config.AI_AGENT.SYSTEM_PROMPT = ""
    Config.AI_AGENT.VISION_SYSTEM_PROMPT = ""
    assert "AI 智能体" in build_system_prompt()
    assert "图像分析" in build_vision_system_prompt()


def test_default_prompt_requires_mermaid_for_diagrams():
    """Diagram guidance mandates Mermaid and forbids PlantUML fences."""
    Config.AI_AGENT.SYSTEM_PROMPT = ""
    prompt = build_system_prompt()
    assert "```mermaid" in prompt
    assert "禁止输出 PlantUML" in prompt


def test_default_prompt_guides_real_log_analysis():
    """Log analysis requests must use the real observability tools."""
    prompt = build_system_prompt()
    assert "VictoriaLogs 日志" in prompt
    assert "qcos_proxy_log_tail(lines)" in prompt
    assert "qcos_proxy_query_logs" in prompt
    assert "LogsQL 示例" in prompt
    assert "日志、指标、告警" in prompt
    assert "不得编造日志内容" in prompt


def test_model_settings_are_opt_in_by_default():
    """Strict model gateways receive no optional sampling parameters."""
    assert AIAgentSection().LLM_MODEL_SETTINGS_ENABLED is False


def test_custom_prompts_keep_mandatory_job_integrity_rules():
    """Custom prompts cannot disable real job submission and reporting."""
    Config.AI_AGENT.SYSTEM_PROMPT = "第一行\n第二行"
    Config.AI_AGENT.VISION_SYSTEM_PROMPT = "视觉提示词"
    text = build_system_prompt()
    vision = build_vision_system_prompt()
    assert text.startswith("第一行\n第二行")
    assert vision.startswith("视觉提示词")
    for prompt in (text, vision):
        assert "作业真实性硬性约束" in prompt
        assert "不可被自定义提示词覆盖" in prompt
        assert "必须实际调用 qcos_submit_job" in prompt
        assert "严禁自行生成、猜测、补全或" in prompt
        assert "qcos_get_job_status" in prompt
        assert "qcos_get_job_result" in prompt
        assert "提交任务并分析结果" in prompt
        assert "占比最高测量态" in prompt
