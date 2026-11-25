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

"""Conversions between native circuits and the cut-finder representation."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast
from collections.abc import Callable

import numpy as np

from wy_qcos.common.cmss.gate_operation import create_gate
from wy_qcos.common.cmss.quantum_circuit import QuantumCircuit

from .._wire_cutting_core import Circuit, Operation, WireCut
from ..qpd import QPDBasis
from ..qpd.operations import (
    operation_matrix,
    operation_name,
    operation_num_qubits,
    operation_params,
    operation_qubits,
)
from .best_first_search import BestFirstSearch
from .circuit_interface import CircuitElement, SimpleGateList
from .disjoint_subcircuits_state import DisjointSubcircuitsState
from .optimization_settings import OptimizationSettings
from .search_space_generator import SearchFunctions

if TYPE_CHECKING:
    from .cut_optimization import CutOptimizationFuncArgs


def qc_to_cco_circuit(
    circuit: Circuit | QuantumCircuit,
) -> list[str | CircuitElement]:
    """Convert a project circuit into the cut finder's simple gate list."""
    if isinstance(circuit, Circuit):
        operations = circuit.instructions
        num_qubits = circuit.num_qubits
    elif isinstance(circuit, QuantumCircuit):
        operations = circuit.get_operations()
        num_qubits = circuit.num_qubits
    else:
        raise TypeError("Expected a native Circuit or QuantumCircuit.")

    circuit_list: list[str | CircuitElement] = []
    for operation in operations:
        if isinstance(operation, WireCut):
            circuit_list.append(
                CircuitElement("cut_wire", [], [operation.qubit], None)
            )
            continue
        qubits = list(operation_qubits(operation))
        if any(qubit < 0 or qubit >= num_qubits for qubit in qubits):
            raise ValueError("Operation target is outside the circuit.")
        gamma = None
        if operation_num_qubits(operation) == 2:
            gamma = QPDBasis.from_instruction(operation).kappa
        params = operation_params(operation)
        name = operation_name(operation)
        if isinstance(operation, Operation):
            name = "unitary"
            params = [np.asarray(operation.matrix, dtype=np.complex128)]
        circuit_qubits: list[int | tuple[str, int]] = [
            qubit for qubit in qubits
        ]
        circuit_list.append(
            CircuitElement(name, params, circuit_qubits, gamma)
        )
    return circuit_list


def cco_to_qc_circuit(interface: SimpleGateList) -> Circuit:
    """Convert an uncut optimizer result into the native ``Circuit`` model."""
    exported = interface.export_cut_circuit(name_mapping=None)
    cut_types = interface.cut_type
    circuit = Circuit(interface.get_num_wires())
    for index, operation in enumerate(exported):
        if cut_types[index] is not None:
            continue
        if isinstance(operation, str):
            continue
        if not isinstance(operation, CircuitElement):
            raise ValueError(
                "Wire-cut optimizer output is not a gate operation."
            )
        if operation.name == "unitary":
            if len(operation.params) != 1:
                raise ValueError(
                    "A unitary operation must contain one matrix."
                )
            matrix = np.asarray(operation.params[0], dtype=np.complex128)
        else:
            gate = create_gate(
                operation.name,
                list(operation.qubits),
                list(operation.params),
            )
            matrix = operation_matrix(gate)
        qubits = []
        for qubit in operation.qubits:
            if not isinstance(qubit, int):
                raise ValueError("Circuit export contains a nonnumeric wire.")
            qubits.append(qubit)
        circuit.unitary(matrix, qubits)
    return circuit


def select_search_engine(
    stage_of_optimization: str,
    optimization_settings: OptimizationSettings,
    search_space_funcs: SearchFunctions,
    stop_at_first_min: bool = False,
) -> BestFirstSearch:
    """Select the configured best-first search implementation."""
    engine = optimization_settings.get_engine_selection(stage_of_optimization)
    if engine == "BestFirst":
        return BestFirstSearch(
            optimization_settings,
            search_space_funcs,
            stop_at_first_min=stop_at_first_min,
        )
    raise ValueError(f"Search engine {engine} is not supported.")


def greedy_best_first_search(
    state: DisjointSubcircuitsState,
    search_space_funcs: SearchFunctions,
    *args: CutOptimizationFuncArgs,
) -> None | DisjointSubcircuitsState:
    """Run greedy best-first search until a goal or dead end is reached."""
    search_space_funcs.goal_state_func = cast(
        Callable, search_space_funcs.goal_state_func
    )
    search_space_funcs.cost_func = cast(Callable, search_space_funcs.cost_func)
    search_space_funcs.next_state_func = cast(
        Callable, search_space_funcs.next_state_func
    )
    while not search_space_funcs.goal_state_func(state, *args):
        best = min(
            [
                (
                    search_space_funcs.cost_func(candidate, *args),
                    index,
                    candidate,
                )
                for index, candidate in enumerate(
                    search_space_funcs.next_state_func(state, *args)
                )
            ],
            default=(None, None, None),
        )
        if best[-1] is None:  # pragma: no cover
            return None
        state = best[-1]
    return state


__all__ = [
    "cco_to_qc_circuit",
    "greedy_best_first_search",
    "qc_to_cco_circuit",
    "select_search_engine",
]
