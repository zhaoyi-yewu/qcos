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

"""Quasiprobability decomposition gates."""

from __future__ import annotations

from collections.abc import Sequence

from wy_qcos.common.cmss.base_operation import BaseOperation
from wy_qcos.common.cmss.quantum_circuit import QuantumCircuit

from ..qpd_basis import QPDBasis
from ..operations import bind_operation, operation_name, operation_qubits


class BaseQPDGate(BaseOperation):
    """Base gate for quasiprobability decomposition."""

    def __init__(
        self,
        name: str,
        basis: QPDBasis,
        num_qubits: int,
        *,
        basis_id: int | None = None,
        label: str | None = None,
        targets: Sequence[int] | None = None,
    ):
        """Initialize a QPD gate.

        Args:
            name: Name of the QPD gate.
            basis: Available decomposition maps.
            num_qubits: Operation width.
            basis_id: Selected map index.
            label: Optional display label.
            targets: Bound target qubits, if any.
        """
        bound_targets = list(targets) if targets is not None else None
        super().__init__(name, bound_targets, operation_type=num_qubits)
        self.label = label
        self._definition: QuantumCircuit | None = None

        # Set class fields shared by all QPDGates
        self._set_basis(basis)
        # Checking performed in setter to ensure idx in range
        self.basis_id = basis_id

    @property
    def basis(self) -> QPDBasis:
        """Quasiprobability decomposition basis.

        Returns:
            The basis to which the gate should be decomposed
        """
        return self._basis

    def _set_basis(self, basis: QPDBasis) -> None:
        self._basis = basis

    @property
    def basis_id(self) -> int | None:
        """Index to basis used to decompose this gate.

        If set to None, a random basis will be chosen during decomposition.

        Returns:
            The basis index
        """
        return self._basis_id

    @basis_id.setter
    def basis_id(self, basis_id: int | None) -> None:
        """Set the index to the basis to which this gate should decompose.

        The index corresponds to self.basis.maps.

        Raises:
            ValueError: basis_id is out of range.
        """
        if basis_id is not None and basis_id not in range(
            0, len(self._basis.maps)
        ):
            raise ValueError("Basis ID out of range")
        self._basis_id = basis_id
        self._definition = None

    @property
    def num_qubits(self) -> int:
        """Return the operation width."""
        return int(self.operation_type)

    @property
    def definition(self) -> QuantumCircuit | None:
        """Return the local circuit selected by ``basis_id``."""
        if self._definition is None:
            self._define()
        return self._definition

    @definition.setter
    def definition(self, circuit: QuantumCircuit | None) -> None:
        self._definition = circuit

    def _define(self) -> None:
        """Set the operation definition in subclasses."""

    def __eq__(self, other):
        """Check equivalence for QPDGate class."""
        return (
            type(other) is type(self)
            and self.basis == other.basis
            and self.basis_id == other.basis_id
            and self.num_qubits == other.num_qubits
            and self.name == other.name
            and self.label == other.label
        )


class TwoQubitQPDGate(BaseQPDGate):
    """Two qubit gate to be decomposed using quasiprobability decomposition."""

    def __init__(
        self,
        basis: QPDBasis,
        *,
        basis_id: int | None = None,
        label: str | None = None,
        targets: Sequence[int] | None = None,
    ):
        """Initialize a two-qubit QPD gate.

        Args:
            basis: Available decomposition maps.
            basis_id: Selected map index.
            label: Optional display label.
            targets: Bound target qubits, if any.

        Raises:
            ValueError: The basis does not act on two qubits.
        """
        if basis.num_qubits != 2:
            raise ValueError("TwoQubitQPDGate requires a two-qubit basis.")
        super().__init__(
            "qpd_2q",
            basis,
            2,
            basis_id=basis_id,
            label=label,
            targets=targets,
        )

    def _define(self) -> None:
        qpd_gate1 = SingleQubitQPDGate(
            basis=self.basis,
            qubit_id=0,
            basis_id=self.basis_id,
            label=self.label,
            targets=[0],
        )
        qpd_gate2 = SingleQubitQPDGate(
            basis=self.basis,
            qubit_id=1,
            basis_id=self.basis_id,
            label=self.label,
            targets=[1],
        )
        self.definition = QuantumCircuit.from_ir([qpd_gate1, qpd_gate2], 2)

    @classmethod
    def from_instruction(cls, instruction: object, /):
        """Create a cut version of a native two-qubit operation."""
        decomposition = QPDBasis.from_instruction(instruction)
        return TwoQubitQPDGate(
            decomposition,
            label=f"cut_{operation_name(instruction)}",
            targets=operation_qubits(instruction) or None,
        )


class SingleQubitQPDGate(BaseQPDGate):
    """Single qubit gate to be decomposed using quasiprobability decomposition.

    This gate could be part of a larger decomposition on many qubits, or it
    could be a standalone single gate decomposition.
    """

    def __init__(
        self,
        basis: QPDBasis,
        qubit_id: int,
        *,
        basis_id: int | None = None,
        label: str | None = None,
        targets: Sequence[int] | None = None,
    ):
        """Initialize a single-qubit part of a QPD gate.

        Args:
            basis: Available decomposition maps.
            qubit_id: Relative qubit within the decomposition.
            basis_id: Selected map index.
            label: Optional display label.
            targets: Bound target qubits, if any.

        Raises:
            ValueError: qubit_id is out of range
        """
        super().__init__(
            name="qpd_1q",
            basis=basis,
            num_qubits=1,
            basis_id=basis_id,
            label=label,
            targets=targets,
        )
        self._set_qubit_id(qubit_id)

    @property
    def qubit_id(self) -> int:
        """Relative qubit index of this gate in the overall decomposition."""
        return self._qubit_id

    def _set_qubit_id(self, qubit_id: int) -> None:
        if qubit_id < 0 or qubit_id >= self.basis.num_qubits:
            raise ValueError(
                "'qubit_id' out of range. Basis acts on "
                f"{self.basis.num_qubits} qubits, "
                f"but 'qubit_id' is {qubit_id}."
            )
        self._qubit_id = qubit_id

    def _define(self) -> None:
        if self.basis_id is None:
            # With basis_id is not set, it does not make sense to define this
            # operation in terms of more fundamental instructions, so we have
            # self.definition remain as None.
            return
        base = self.basis.maps[self.basis_id]
        operations = [bind_operation(op, 0) for op in base[self.qubit_id]]
        self.definition = QuantumCircuit.from_ir(operations, 1)

    @property
    def _directive(self):
        """Return whether this gate has no selected map."""
        return self.basis_id is None

    def __eq__(self, other):
        """Check equivalence for SingleQubitQPDGate class."""
        return super().__eq__(other) and self.qubit_id == other.qubit_id
