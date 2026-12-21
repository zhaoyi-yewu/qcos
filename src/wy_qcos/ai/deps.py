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

"""AI Agent dependency injection context.

Uses contextvars to propagate user identity through async call chains
so that MCP tools can enforce per-user authorization.
"""

import contextvars
import re
from contextlib import contextmanager
from dataclasses import dataclass, field


# Explicit backend references in natural-language requests. The character
# class intentionally stops before Chinese text, e.g. "qutip_sim模拟器".
_BACKEND_REQUEST_RE = re.compile(
    r"(?:提交到|提交至|提交[^\n，。,;；]{0,40}?到|to\s+|backend\s*[=:]\s*)"
    r"\s*`?([A-Za-z0-9_.-]+)`?",
    re.IGNORECASE,
)


def extract_backend_from_message(message: str) -> str:
    """Extract only an explicitly specified backend from a user request."""
    match = _BACKEND_REQUEST_RE.search(message or "")
    return match.group(1) if match else ""


def extract_shots_from_message(message: str) -> int | None:
    """Extract an explicit positive shot count, otherwise return None."""
    match = re.search(r"shots\s*[=:]\s*(\d+)", message or "", re.IGNORECASE)
    if not match:
        return None
    shots = int(match.group(1))
    return shots if shots > 0 else None


# Context variable holding the current AiDeps instance
_ai_deps_var: contextvars.ContextVar["AiDeps | None"] = contextvars.ContextVar(
    "ai_deps", default=None
)


@dataclass
class AiDeps:
    """Dependencies injected into pydantic-ai tools."""

    user_id: str
    session_id: str
    project_id: str | None = None
    rag_context: str = ""
    history: list[dict] = field(default_factory=list)
    # Original user request for this turn; tools may use it to recover
    # explicitly specified parameters that the model omitted.
    user_message: str = ""

    @contextmanager
    def auth_context(self):
        """Context manager that sets this AiDeps as the current context."""
        token = _ai_deps_var.set(self)
        try:
            yield
        finally:
            _ai_deps_var.reset(token)


def get_current_deps() -> AiDeps | None:
    """Return the current AiDeps from contextvars, if any."""
    return _ai_deps_var.get()
