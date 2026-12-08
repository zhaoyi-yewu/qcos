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

"""Two-qubit instruction representing a swap + single-qubit reset."""

from __future__ import annotations

from wy_qcos.common.cmss.base_operation import BaseOperation
from wy_qcos.common.cmss.gate_operation import SWAP
from wy_qcos.common.cmss.quantum_circuit import QuantumCircuit
from wy_qcos.common.cmss.reset import Reset


class Move(BaseOperation):
    """Reset the second qubit and then swap the two qubits.

    **Circuit Symbol:**

    .. parsed-literal::

            ┌───────┐
       q_0: ┤0      ├       q_0: ──────X─
            │  Move │   =              │
       q_1: ┤1      ├       q_1: ─|0>──X─
            └───────┘

    The desired effect of this instruction, typically, is to move the state of
    the first qubit to the second qubit.  For this to work as expected, the
    second incoming qubit must share no entanglement with the remainder of the
    system.  If this qubit *is* entangled, then performing the reset operation
    will in turn implement a quantum channel on the other qubit(s) with which
    it is entangled, resulting in the partial collapse of those qubits.

    The simplest way to ensure that the second (i.e., destination) qubit shares
    no entanglement with the remainder of the system is to use a fresh qubit
    which has not been used since initialization.

    Another valid destination is a qubit whose preceding use was as the source
    of a :class:`Move` operation.

    The following circuit contains two :class:`Move` operations, corresponding
    to each of the aforementioned cases:

    .. plot::
       :alt: Output from the previous code.
       :include-source:

       import numpy as np
       from wy_qcos.common.cmss.quantum_circuit import QuantumCircuit
       from wy_qcos.transpiler.common.qpd_cutting.instructions import Move

       qc = QuantumCircuit(4)
       qc.ryy(np.pi / 4, 0, 1)
       qc.rx(np.pi / 4, 3)
       qc.append(Move(), [1, 2])
       qc.rz(np.pi / 4, 0)
       qc.ryy(np.pi / 4, 2, 3)
       qc.append(Move(), [2, 1])
       qc.ryy(np.pi / 4, 0, 1)
       qc.rx(np.pi / 4, 3)
       qc.draw("mpl")

    """

    def __init__(self, label: str | None = None):
        """Create a :class:`Move` instruction."""
        super().__init__("move", operation_type=2)
        self.label = label
        self.definition: QuantumCircuit | None = None
        self._define()

    def _define(self):
        """Set definition to equivalent circuit."""
        qc = QuantumCircuit(2)
        qc.append(Reset(targets=[1]))
        qc.append(SWAP(targets=[0, 1]))
        self.definition = qc
