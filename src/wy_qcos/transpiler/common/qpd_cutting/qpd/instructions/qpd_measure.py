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

"""Quasiprobability decomposition measure marker instruction."""

from __future__ import annotations

from wy_qcos.common.cmss.base_operation import BaseOperation


class QPDMeasure(BaseOperation):
    """An instruction for denoting a QPD measurement location."""

    def __init__(self, label: str | None = None):
        """Mark a probabilistic mid-circuit measurement."""
        super().__init__("qpd_measure", operation_type=1)
        self.label = label
