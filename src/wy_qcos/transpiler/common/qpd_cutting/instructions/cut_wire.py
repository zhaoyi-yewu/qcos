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

"""Single-qubit instruction to denote a wire cut location."""

from __future__ import annotations

from wy_qcos.common.cmss.base_operation import BaseOperation

from .._wire_cutting_core import Circuit


class CutWire(BaseOperation):
    """An instruction for denoting a wire cut location."""

    def __init__(self, label: str | None = None):
        """Create CutWire instruction."""
        super().__init__("cut_wire", operation_type=1)
        self.label = label
        self.definition: Circuit | None = None
        self._define()

    def _define(self):
        self.definition = Circuit(1)
