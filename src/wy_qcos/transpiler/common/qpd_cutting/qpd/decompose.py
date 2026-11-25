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

"""Replace QPD markers with native local operations and measurements."""

from __future__ import annotations

from copy import deepcopy
from collections.abc import Sequence

from wy_qcos.common.cmss.measure import Measure
from wy_qcos.common.cmss.quantum_circuit import QuantumCircuit
from wy_qcos.common.cmss.register import ClassicalRegister

from .instructions import BaseQPDGate, TwoQubitQPDGate
from .operations import bind_operation


def decompose_qpd_instructions(
    circuit: QuantumCircuit,
    instruction_ids: Sequence[Sequence[int]],
    map_ids: Sequence[int] | None = None,
    *,
    inplace: bool = False,
) -> QuantumCircuit:
    """Replace every selected QPD gate with native local operations.

    ``instruction_ids`` groups one or two QPD gates which must use the same
    sampled map. When ``map_ids`` is omitted, every gate must already have a
    ``basis_id`` assigned by the caller.
    """
    _validate_qpd_instructions(circuit, instruction_ids)
    if not inplace:
        circuit = deepcopy(circuit)

    if map_ids is not None:
        if len(instruction_ids) != len(map_ids):
            raise ValueError(
                f"The number of map IDs ({len(map_ids)}) must equal the "
                f"number of decompositions ({len(instruction_ids)})."
            )
        for map_id, decomposition_ids in zip(
            map_ids, instruction_ids, strict=True
        ):
            for gate_id in decomposition_ids:
                circuit.get_operations()[gate_id].basis_id = map_id

    _decompose_qpd_instructions(circuit, instruction_ids)
    return circuit


def _validate_qpd_instructions(
    circuit: QuantumCircuit,
    instruction_ids: Sequence[Sequence[int]],
) -> None:
    """Validate QPD indices and shared decomposition bases."""
    operations = circuit.get_operations()
    for decomposition_ids in instruction_ids:
        if len(decomposition_ids) not in (1, 2):
            raise ValueError(
                "Each decomposition must contain either one or two elements; "
                f"found {len(decomposition_ids)}."
            )
        first = operations[decomposition_ids[0]]
        if not isinstance(first, BaseQPDGate):
            raise ValueError(
                f"Circuit index {decomposition_ids[0]} is not a QPD gate."
            )
        for gate_id in decomposition_ids:
            gate = operations[gate_id]
            if not isinstance(gate, BaseQPDGate):
                raise ValueError(f"Circuit index {gate_id} is not a QPD gate.")
            if gate.basis != first.basis:
                raise ValueError(
                    "Gates in one decomposition must share an equivalent "
                    "basis."
                )

    expected = sum(len(ids) for ids in instruction_ids)
    actual = sum(isinstance(op, BaseQPDGate) for op in operations)
    if actual != expected:
        raise ValueError(
            f"Specified {expected} QPD gates, but the circuit contains "
            f"{actual}."
        )


def _decompose_qpd_measurements(
    circuit: QuantumCircuit,
    inplace: bool = True,
) -> QuantumCircuit:
    """Replace QPD measurement markers and add their classical register."""
    if not inplace:
        circuit = deepcopy(circuit)
    operations = circuit.get_operations()
    measurement_ids = [
        index
        for index, operation in enumerate(operations)
        if operation.name.lower() == "qpd_measure"
    ]
    register = ClassicalRegister(
        max(1, len(measurement_ids)), name="qpd_measurements"
    )
    circuit.add_register(register)
    for register_index, operation_index in enumerate(measurement_ids):
        marker = operations[operation_index]
        measurement = Measure(targets=list(marker.targets))
        setattr(measurement, "clbits", [register[register_index]])
        operations[operation_index] = measurement
    return circuit


def _decompose_qpd_instructions(
    circuit: QuantumCircuit,
    instruction_ids: Sequence[Sequence[int]],
    inplace: bool = True,
) -> QuantumCircuit:
    """Decompose all QPD gates, leaving measurement conversion to the end."""
    if not inplace:
        circuit = deepcopy(circuit)
    operations = circuit.get_operations()

    two_qubit_ids = sorted(
        decomposition[0]
        for decomposition in instruction_ids
        if len(decomposition) == 1
        and isinstance(operations[decomposition[0]], TwoQubitQPDGate)
    )
    offset = 0
    for gate_id in two_qubit_ids:
        gate = operations[gate_id + offset]
        targets = list(gate.targets or [])
        if len(targets) != 2:
            raise ValueError("A two-qubit QPD gate must have two targets.")
        definition = gate.definition
        if definition is None:
            raise ValueError(
                "A QPD map must be selected before decomposition."
            )
        local_gates = definition.get_operations()
        local_gates[0].targets = [targets[0]]
        local_gates[1].targets = [targets[1]]
        operations[gate_id + offset : gate_id + offset + 1] = local_gates
        offset += 1

    qpd_ids = [
        index
        for index, operation in enumerate(operations)
        if isinstance(operation, BaseQPDGate)
    ]
    offset = 0
    for gate_id in qpd_ids:
        gate = operations[gate_id + offset]
        targets = list(gate.targets or [])
        if len(targets) != 1:
            raise ValueError("A local QPD gate must have exactly one target.")
        definition = gate.definition
        if definition is None:
            raise ValueError(
                "A QPD map must be selected before decomposition."
            )
        replacements = [
            bind_operation(operation, targets[0])
            for operation in definition.get_operations()
        ]
        operations[gate_id + offset : gate_id + offset + 1] = replacements
        offset += len(replacements) - 1

    _decompose_qpd_measurements(circuit)
    return circuit


__all__ = ["decompose_qpd_instructions"]
