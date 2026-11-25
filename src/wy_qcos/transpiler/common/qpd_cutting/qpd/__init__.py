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

# Reminder: update the RST file in docs/apidocs when adding new interfaces.
"""Main quasiprobability decomposition functionality."""

from .qpd_basis import QPDBasis
from .weights import (
    WeightType,
    generate_qpd_weights,
)
from .decompose import decompose_qpd_instructions
from .decompositions import qpdbasis_from_instruction
from .instructions import (
    BaseQPDGate,
    SingleQubitQPDGate,
    TwoQubitQPDGate,
    QPDMeasure,
)

__all__ = [
    "qpdbasis_from_instruction",
    "generate_qpd_weights",
    "decompose_qpd_instructions",
    "QPDBasis",
    "BaseQPDGate",
    "TwoQubitQPDGate",
    "SingleQubitQPDGate",
    "QPDMeasure",
    "WeightType",
]
