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

from networkx import Graph

from wy_qcos.transpiler.cmss.mapping.utils.dg import DG
from wy_qcos.transpiler.cmss.mapping.init_mapping.subgraph_isomorphism import (
    subgraph_isomorphism_mapping,
    topgraph_mapping,
    vf2_layout_mapping,
)
from wy_qcos.transpiler.cmss.mapping.init_mapping.simulated_annealing import (
    SimulatedAnnealingMapping,
)
from wy_qcos.transpiler.cmss.mapping.utils.mapping_utils import (
    validate_mapping_inputs,
)


def get_initial_mapping(
    dependency_graph: DG, coupling_graph: Graph, method="naive"
):
    """Get the initial mapping, providing 4 methods.

    - naive: directly mapping logical qubits to physical qubits in order.
    - simulated_annealing: heuristic mapping, based on simulated annealing,
      ref: "Quantum Circuit Transformation Based on Simulated Annealing
      and Heuristic Search."
    - subgraph_isomorphism: Based on subgraph isomorphism, achieves precise
      allocation of qubits (this method may not always yield a solution).
    - topgraph: Combines the above two methods. For the top part of the
      circuit topology graph, subgraph isomorphism is used. ref "Qubit
      Mapping Based on Subgraph Isomorphism and Filtered Depth-Limited
      Search.".

    Args:
        dependency_graph (DG): dependency graph of the circuit
        coupling_graph (Graph): adjacency graph of the quantum machine
        method (str, optional): mapping method. Defaults to 'naive'.

    Returns:
        list[int]: represents a mapping in which indices and values stand for
            logical and physical qubits.
    """
    # if there is zero 2-qubit gate, no need to mapping
    if dependency_graph.num_gate_2q == 0:
        method = "naive"

    if method == "naive":
        return list(range(dependency_graph.get_dg_num_q()))
    elif method == "simulated_annealing":
        sa_mapping = SimulatedAnnealingMapping()
        return sa_mapping.run(dependency_graph, coupling_graph)
    elif method == "subgraph_isomorphism":
        return subgraph_isomorphism_mapping(dependency_graph, coupling_graph)
    elif method == "topgraph":
        return topgraph_mapping(dependency_graph, coupling_graph)
    elif method == "sabre":
        from wy_qcos.transpiler.cmss.mapping.init_mapping import (
            sabre_mapping,
        )

        ir = dependency_graph.origin_ir
        num_qubits = dependency_graph.num_q
        mapping = list(sabre_mapping.sabre_initial_mapping(ir, coupling_graph))
        # SABRE only tracks qubits that appear in the two-qubit-gate
        # prefix; logical qubits carrying single-qubit gates only
        # (e.g. an idle qubit with just h/rx gates) are dropped from
        # the returned mapping, which can therefore be SHORTER than
        # the circuit width. Downstream consumers (MCTree's
        # FrontCircuit.assign_mapping_from_list, the _layout_dict_to_list
        # round-trip) index the list by logical qubit id and raise
        # IndexError on a short list. Pad the mapping with unused
        # physical qubits (and replace -1 placeholders left by
        # restore_logical_mapping) so every logical qubit gets a slot.
        used = {p for p in mapping if isinstance(p, int) and p >= 0}
        free = [q for q in coupling_graph.nodes() if q not in used]
        padded = []
        for q_log in range(num_qubits):
            if (
                q_log < len(mapping)
                and isinstance(mapping[q_log], int)
                and mapping[q_log] >= 0
            ):
                padded.append(mapping[q_log])
            else:
                if not free:
                    raise ValueError(
                        f"Cannot pad initial mapping: circuit needs "
                        f"{num_qubits} qubits but coupling graph has "
                        f"only {len(used)} available physical qubits"
                    )
                padded.append(free.pop(0))
        return padded
    else:
        raise ValueError(f"Unsupported method {method} for initial mapping")


def fidelity_aware_initial_mapping(
    gates_list: list,
    coupling_list: list[tuple[int, int]],
    edge_fidelities: list[float],
    single_qubit_fidelities: list[float],
    num_logical: int,
    fidelity_weight: float = 0.5,
    layout_method: str = "vf2_layout",
) -> list[int]:
    """Compute initial mapping with fidelity-aware strategy.

    Two-stage fallback:

    1. **VF2**: find a perfect embedding of the circuit's
       interaction graph into the coupling graph.  Success means
       every two-qubit gate is directly executable.
    2. **DenseLayout + SABRE**: when VF2 fails, select the
       densest physical subgraph and refine the qubit
       arrangement via SABRE forward-backward routing.

    Args:
        gates_list: Logical gate sequence.
        coupling_list: Physical coupling edges as ``(u, v)`` pairs.
        edge_fidelities: Per-edge CZ fidelity, same order as
            *coupling_list*.  Empty to disable fidelity scoring.
        single_qubit_fidelities: Per-physical-qubit 1q fidelity,
            indexed by physical qubit ID.
        num_logical: Number of logical qubits in the circuit.
        fidelity_weight: Weight for density vs fidelity scoring
            in DenseLayout, range [0, 1].
        layout_method: Initial layout method, "vf2_layout" or
            "dense_layout".

    Returns:
        Logical-to-physical mapping list.  Empty when both strategies fail.
    """
    if num_logical <= 0:
        return []

    validate_mapping_inputs(coupling_list, edge_fidelities, num_logical)

    if layout_method == "vf2_layout":
        # Stage 1: VF2 perfect embedding
        mapping = vf2_layout_mapping(
            gates_list,
            coupling_list,
            edge_fidelities,
            single_qubit_fidelities,
            num_logical,
        )
        if mapping:
            return mapping

    # Stage 2: DenseLayout + SABRE refinement
    from wy_qcos.transpiler.cmss.mapping.init_mapping.dense_layout import (
        dense_layout_mapping,
    )

    return dense_layout_mapping(
        gates_list,
        coupling_list,
        edge_fidelities,
        single_qubit_fidelities,
        num_logical,
        fidelity_weight=fidelity_weight,
    )
