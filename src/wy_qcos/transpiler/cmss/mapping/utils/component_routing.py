#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ----------------------------------------------------------------------
# Copyright© 2024-2026 China Mobile (SuZhou) Software Technology Co.,Ltd.
#
# qcos is licensed under Mulan PSL v2.
# You may use this software according to the terms and conditions
# of the Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
#         http://license.coscl.org.cn/MulanPSL2
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS,
#     WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND,
# EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
# MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
# See the Mulan PSL v2 for more details.
# ----------------------------------------------------------------------
"""Initial mapping across multiple physical coupling components."""

from collections import deque
from dataclasses import dataclass
import copy

from wy_qcos.common.cmss.gate_operation import GateOperation
from wy_qcos.transpiler.cmss.mapping.init_mapping.sc_initial_mapping import (
    fidelity_aware_initial_mapping,
)


@dataclass
class ComponentEdges:
    """Edges and aligned fidelities inside one physical component."""

    edges: list[tuple[int, int]]
    fidelities: list[float]


@dataclass
class ComponentLayoutTask:
    """One physical component and the logical qubits assigned to it."""

    logic_qubits: list[int]
    phy_qubits: list[int]


def split_components(
    edges: list[tuple[int, int]],
    nodes: list[int],
) -> list[list[int]]:
    """Split an undirected graph into deterministic components.

    Components and the qubits inside each component are sorted by their
    minimum qubit ID. Isolated nodes supplied through ``nodes`` remain
    singleton components.
    """
    all_nodes = set(nodes)
    adjacency: dict[int, list[int]] = {}
    for node_a, node_b in edges:
        if node_a == node_b:
            continue
        all_nodes.add(node_a)
        all_nodes.add(node_b)
        adjacency.setdefault(node_a, []).append(node_b)
        adjacency.setdefault(node_b, []).append(node_a)

    components: list[list[int]] = []
    visited: set[int] = set()
    for start_node in sorted(all_nodes):
        if start_node in visited:
            continue

        component: list[int] = []
        bfs_queue = deque([start_node])
        visited.add(start_node)
        while bfs_queue:
            current_node = bfs_queue.popleft()
            component.append(current_node)
            for neighbor in adjacency.get(current_node, []):
                if neighbor not in visited:
                    visited.add(neighbor)
                    bfs_queue.append(neighbor)

        component.sort()
        components.append(component)

    components.sort(key=lambda component: component[0])
    return components


def split_phy_components(
    coupling_list: list[tuple[int, int]],
    phy_nodes: list[int] | None = None,
) -> list[list[int]]:
    """Split physical coupling edges into connected components."""
    return split_components(coupling_list, phy_nodes or [])


def split_logic_components(
    gate_ops: list[GateOperation],
    logic_qubit_num: int,
) -> list[list[int]]:
    """Split logical qubits by their gate interaction graph."""
    if logic_qubit_num <= 0:
        return []

    interaction_edges: list[tuple[int, int]] = []
    for gate in gate_ops:
        for i in range(len(gate.targets) - 1):
            interaction_edges.append((gate.targets[i], gate.targets[i + 1]))

    logic_nodes = list(range(logic_qubit_num))
    return split_components(interaction_edges, logic_nodes)


def assign_logic_components(
    logic_sets: list[list[int]],
    phy_sets: list[list[int]],
) -> list[int] | None:
    """Assign each logical component to one large physical component."""
    assignment = [-1] * len(logic_sets)
    if not logic_sets:
        return assignment
    if not phy_sets:
        return None

    logic_order = list(range(len(logic_sets)))
    logic_order.sort(
        key=lambda index: (
            -len(logic_sets[index]),
            logic_sets[index][0],
        )
    )
    phy_order = list(range(len(phy_sets)))
    phy_order.sort(
        key=lambda index: (
            -len(phy_sets[index]),
            phy_sets[index][0],
        )
    )

    remaining_capacity = [len(phy_set) for phy_set in phy_sets]
    suffix_demand = [0] * (len(logic_order) + 1)
    for order_index in range(len(logic_order) - 1, -1, -1):
        logic_index = logic_order[order_index]
        suffix_demand[order_index] = suffix_demand[order_index + 1] + len(
            logic_sets[logic_index]
        )

    total_remaining = sum(remaining_capacity)
    failed_states: set[tuple[int, tuple[int, ...]]] = set()

    def place(order_index: int, remaining_total: int) -> bool:
        if order_index == len(logic_order):
            return True
        if suffix_demand[order_index] > remaining_total:
            return False

        state = tuple(sorted(remaining_capacity))
        if (order_index, state) in failed_states:
            return False

        logic_index = logic_order[order_index]
        item_size = len(logic_sets[logic_index])
        tried_capacity: set[int] = set()
        for phy_index in phy_order:
            capacity = remaining_capacity[phy_index]
            if capacity < item_size or capacity in tried_capacity:
                continue
            tried_capacity.add(capacity)

            remaining_capacity[phy_index] -= item_size
            assignment[logic_index] = phy_index
            if place(order_index + 1, remaining_total - item_size):
                return True

            remaining_capacity[phy_index] += item_size
            assignment[logic_index] = -1

        failed_states.add((order_index, state))
        return False

    if not place(0, total_remaining):
        return None
    return assignment


def select_phy_component_candidates(
    phy_sets: list[list[int]],
    logic_qubit_num: int,
) -> list[list[int]]:
    """Select physical components used by the capacity assignment."""
    if not phy_sets:
        raise ValueError(
            "Cannot map circuit onto an empty physical coupling graph"
        )

    total_capacity = sum(len(phy_set) for phy_set in phy_sets)
    largest_index = 0
    for index, phy_set in enumerate(phy_sets):
        if len(phy_set) > len(phy_sets[largest_index]):
            largest_index = index

    if logic_qubit_num > total_capacity:
        raise ValueError(
            f"Circuit requires {logic_qubit_num} qubits, but disconnected "
            f"coupling graph only provides {total_capacity} available qubits"
        )

    if logic_qubit_num <= len(phy_sets[largest_index]):
        return [phy_sets[largest_index]]
    return phy_sets


def group_logic_components(
    logic_sets: list[list[int]],
    assignment: list[int],
    phy_count: int,
) -> list[list[int]]:
    """Group logical qubits by their assigned physical component."""
    grouped_qubits: list[list[int]] = [[] for _ in range(phy_count)]
    for logic_index, logic_set in enumerate(logic_sets):
        phy_index = assignment[logic_index]
        grouped_qubits[phy_index].extend(logic_set)

    for qubits in grouped_qubits:
        qubits.sort()
    return grouped_qubits


def collect_phy_layout_tasks(
    phy_sets: list[list[int]],
    logic_groups: list[list[int]],
) -> list[ComponentLayoutTask]:
    """Keep only physical components that receive logical qubits."""
    if len(phy_sets) != len(logic_groups):
        raise RuntimeError(
            "Grouped logical qubits do not match physical component candidates"
        )

    phy_tasks: list[ComponentLayoutTask] = []
    for phy_qubits, logic_qubits in zip(phy_sets, logic_groups):
        if not logic_qubits:
            continue
        phy_tasks.append(
            ComponentLayoutTask(
                logic_qubits=logic_qubits,
                phy_qubits=phy_qubits,
            )
        )
    return phy_tasks


def localize_gate_ops(
    gate_ops: list[GateOperation],
    to_local: dict[int, int],
) -> list[GateOperation]:
    """Rewrite gates for one logical component to local logical IDs."""
    local_gates: list[GateOperation] = []
    for gate in gate_ops:
        if any(target not in to_local for target in gate.targets):
            continue

        local_gate = copy.deepcopy(gate)
        local_gate.targets = [to_local[target] for target in gate.targets]
        local_gates.append(local_gate)
    return local_gates


def extract_component_edges(
    coupling_list: list[tuple[int, int]],
    edge_fidelities: list[float],
    phy_qubits: list[int],
) -> ComponentEdges:
    """Extract coupling edges and fidelities inside one component."""
    component_set = set(phy_qubits)
    component_edges = ComponentEdges(edges=[], fidelities=[])
    for edge_index, (qubit_a, qubit_b) in enumerate(coupling_list):
        if qubit_a not in component_set or qubit_b not in component_set:
            continue

        component_edges.edges.append((qubit_a, qubit_b))
        if edge_fidelities:
            if edge_index >= len(edge_fidelities):
                raise ValueError(
                    "edge_fidelities size is smaller than coupling_list"
                )
            component_edges.fidelities.append(edge_fidelities[edge_index])
    return component_edges


def select_singleton_qubit(
    phy_qubits: list[int],
    single_qubit_fidelities: list[float],
) -> int:
    """Select the highest-fidelity physical qubit for one logical qubit."""
    best_phy = phy_qubits[0]
    best_fidelity = -1.0
    for phy in phy_qubits:
        fidelity = -1.0
        if 0 <= phy < len(single_qubit_fidelities):
            fidelity = single_qubit_fidelities[phy]
        if fidelity > best_fidelity:
            best_fidelity = fidelity
            best_phy = phy
    return best_phy


def merge_component_layout(
    initial_layout: list[int],
    logic_qubits: list[int],
    local_layout: list[int],
    phy_qubits: list[int],
) -> None:
    """Merge and validate one local layout into the global mapping."""
    if len(local_layout) != len(logic_qubits):
        raise RuntimeError("Component layout returned an invalid mapping size")

    component_set = set(phy_qubits)
    assigned_phy_qubits = {
        existing_phy for existing_phy in initial_layout if existing_phy != -1
    }
    for local, logic in enumerate(logic_qubits):
        if logic < 0 or logic >= len(initial_layout):
            raise RuntimeError(
                "Component layout selected a logical qubit outside the circuit"
            )
        if initial_layout[logic] != -1:
            raise RuntimeError(
                "Component layout assigned the same logical qubit twice"
            )

        phy = local_layout[local]
        if phy < 0 or phy not in component_set:
            raise RuntimeError(
                "Component layout selected a qubit outside its physical "
                "component"
            )
        if phy in assigned_phy_qubits:
            raise RuntimeError(
                "Component layout assigned the same physical qubit twice"
            )
        assigned_phy_qubits.add(phy)
        initial_layout[logic] = phy


def solve_component_layout(
    local_gates: list[GateOperation],
    local_edges: list[tuple[int, int]],
    edge_fids: list[float],
    single_qubit_fidelities: list[float],
    layout_method: str,
    fidelity_weight: float,
    logic_qubit_num: int,
    phy_qubits: list[int],
) -> list[int]:
    """Solve the initial layout inside one physical component."""
    if not phy_qubits:
        raise ValueError("Physical component contains no qubits")
    if logic_qubit_num <= 0 or logic_qubit_num > len(phy_qubits):
        raise ValueError("Invalid logical component size")

    if logic_qubit_num == 1:
        return [
            select_singleton_qubit(
                phy_qubits,
                single_qubit_fidelities,
            )
        ]

    local_layout = fidelity_aware_initial_mapping(
        local_gates,
        local_edges,
        edge_fids,
        single_qubit_fidelities,
        logic_qubit_num,
        fidelity_weight,
        layout_method,
    )
    if len(local_layout) != logic_qubit_num:
        raise RuntimeError(
            f"Component layout size is {len(local_layout)}, expected "
            f"{logic_qubit_num} (physical component {phy_qubits})"
        )
    return local_layout


def build_component_initial_mapping(
    gate_ops: list[GateOperation],
    coupling_list: list[tuple[int, int]],
    edge_fidelities: list[float],
    single_qubit_fidelities: list[float],
    phy_sets: list[list[int]],
    layout_method: str,
    fidelity_weight: float,
    logic_qubit_num: int,
) -> list[int]:
    """Build a global initial mapping over physical components."""
    if logic_qubit_num <= 0:
        return []
    if edge_fidelities and len(edge_fidelities) != len(coupling_list):
        raise ValueError(
            f"edge_fidelities size ({len(edge_fidelities)})"
            f" != coupling_list size ({len(coupling_list)})"
        )

    logic_sets = split_logic_components(gate_ops, logic_qubit_num)
    candidate_phy_sets = select_phy_component_candidates(
        phy_sets,
        logic_qubit_num,
    )

    assignment = assign_logic_components(logic_sets, candidate_phy_sets)
    if assignment is None:
        raise ValueError(
            "Circuit logical components cannot be assigned to any "
            "combination of physical connected components"
        )

    logic_groups = group_logic_components(
        logic_sets,
        assignment,
        len(candidate_phy_sets),
    )
    phy_tasks = collect_phy_layout_tasks(
        candidate_phy_sets,
        logic_groups,
    )

    initial_layout = [-1] * logic_qubit_num
    for phy_task in phy_tasks:
        logic_qubits = phy_task.logic_qubits
        phy_qubits = phy_task.phy_qubits
        to_local = {logic: local for local, logic in enumerate(logic_qubits)}

        local_gates = localize_gate_ops(gate_ops, to_local)
        component_edges = extract_component_edges(
            coupling_list,
            edge_fidelities,
            phy_qubits,
        )

        local_layout = solve_component_layout(
            local_gates,
            component_edges.edges,
            component_edges.fidelities,
            single_qubit_fidelities,
            layout_method,
            fidelity_weight,
            len(logic_qubits),
            phy_qubits,
        )
        merge_component_layout(
            initial_layout,
            logic_qubits,
            local_layout,
            phy_qubits,
        )

    if -1 in initial_layout:
        raise RuntimeError(
            "Component layout did not assign every logical qubit"
        )

    assigned_phy_qubits: set[int] = set()
    for phy in initial_layout:
        if phy in assigned_phy_qubits:
            raise RuntimeError(
                "Component layout assigned the same physical qubit twice"
            )
        assigned_phy_qubits.add(phy)

    return initial_layout
