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

import shlex
import subprocess
from collections.abc import Iterator

import pytest


def pytest_addoption(parser: pytest.Parser) -> None:
    """Register scripts to run around the test session."""
    parser.addini(
        "pre_script",
        "Script to execute before the test session.",
        default="",
    )
    parser.addini(
        "post_script",
        "Script to execute after the test session.",
        default="",
    )


def _run_script(config: pytest.Config, option: str) -> None:
    """Run a configured script from the pytest root directory."""
    script = config.getini(option)
    if not script:
        return

    script_path = config.rootpath / script
    command = f"source {shlex.quote(script_path.as_posix())}"
    subprocess.run(
        ["bash", "-c", command],
        cwd=config.rootpath,
        check=True,
    )


@pytest.fixture(scope="session", autouse=True)
def run_session_scripts(
    pytestconfig: pytest.Config,
) -> Iterator[None]:
    """Run pre-session and post-session scripts."""
    _run_script(pytestconfig, "pre_script")
    yield
    _run_script(pytestconfig, "post_script")
