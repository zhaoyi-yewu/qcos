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

import copy
import random
from pathlib import Path

import pytest

from wy_qcos.common.cmss.gate_operation import CX, H
from wy_qcos.common.cmss.measure import Measure
from wy_qcos.tests.common.qasm_file_reader import QasmFileReader
from wy_qcos.transpiler.cmss.mapping.routing.sabre_routing import SABRE
from wy_qcos.transpiler.cmss.mapping.utils.component_routing import (
    build_component_initial_mapping,
    split_logic_components,
    split_phy_components,
)
from wy_qcos.transpiler.cmss.mapping.utils.dg import DG
from wy_qcos.transpiler.cmss.mapping.utils.routing_verifier import (
    check_routing,
)


def _swap_count(gates):
    return sum(gate.name == "swap" for gate in gates)


class TestSabreMultipleComponents:
    def test_multiple_physical_components(self):
        coupling = [(0, 1), (2, 3)]
        gates = [CX([0, 1]), CX([2, 3])]

        sabre = SABRE(coupling)
        sabre.execute(copy.deepcopy(gates))

        assert _swap_count(sabre.phy_exe_gates) == 0
        assert check_routing(
            coupling,
            gates,
            sabre.phy_exe_gates,
            list(sabre.initial_l2p),
            sabre.logic2phy,
        )
        assert {sabre.initial_l2p[0], sabre.initial_l2p[1]} in (
            {0, 1},
            {2, 3},
        )
        assert {sabre.initial_l2p[2], sabre.initial_l2p[3]} in (
            {0, 1},
            {2, 3},
        )

    def test_multiple_physical_target_bits(self):
        coupling = [(0, 1), (2, 3)]
        gates = [CX([0, 1]), CX([2, 3])]

        sabre = SABRE(coupling, target_bits=[0, 1, 2, 3])
        sabre.execute(copy.deepcopy(gates))

        assert _swap_count(sabre.phy_exe_gates) == 0
        assert check_routing(
            coupling,
            gates,
            sabre.phy_exe_gates,
            list(sabre.initial_l2p),
            sabre.logic2phy,
        )

    def test_logical_component_too_large_raises(self):
        coupling = [(0, 1), (2, 3)]
        gates = [CX([0, 1]), CX([1, 2]), CX([2, 3])]

        sabre = SABRE(coupling)
        with pytest.raises(ValueError):
            sabre.execute(gates)

    def test_multiple_logical_components_in_one_physical_component(self):
        coupling = [(0, 1), (2, 3), (3, 4), (4, 5)]
        gates = [CX([0, 1]), CX([2, 3])]

        sabre = SABRE(coupling)
        sabre.execute(copy.deepcopy(gates))

        assert set(sabre.initial_l2p) == {2, 3, 4, 5}
        assert _swap_count(sabre.phy_exe_gates) == 0
        assert check_routing(
            coupling,
            gates,
            sabre.phy_exe_gates,
            list(sabre.initial_l2p),
            sabre.logic2phy,
        )

    def test_single_qubit_groups_share_physical_component(self):
        coupling = [(0, 1), (2, 3)]
        gates = [CX([0, 1]), H([2]), H([3])]

        sabre = SABRE(coupling)
        sabre.execute(copy.deepcopy(gates))

        assert {sabre.initial_l2p[0], sabre.initial_l2p[1]} == {0, 1}
        assert {sabre.initial_l2p[2], sabre.initial_l2p[3]} == {2, 3}
        assert check_routing(
            coupling,
            gates,
            sabre.phy_exe_gates,
            list(sabre.initial_l2p),
            sabre.logic2phy,
        )

    def test_many_singleton_components(self):
        gate_ops = [CX([0, 1])]
        coupling = []
        phy_sets = []
        for component in range(20):
            qubit_a = component * 2
            qubit_b = qubit_a + 1
            coupling.append((qubit_a, qubit_b))
            phy_sets.append([qubit_a, qubit_b])
            if 0 < component < 19:
                gate_ops.append(H([component + 1]))

        mapping = build_component_initial_mapping(
            gate_ops,
            coupling,
            [],
            [],
            phy_sets,
            "vf2_layout",
            0.5,
            20,
        )

        assert len(mapping) == 20
        assert len(set(mapping)) == 20

    def test_largest_component_is_preferred(self):
        coupling = [(0, 1), (1, 2), (2, 3), (10, 11)]
        edge_fidelities = [0.50, 0.50, 0.50, 0.99]
        single_fidelities = [0.0] * 12
        single_fidelities[:4] = [0.40, 0.41, 0.42, 0.43]
        single_fidelities[10:12] = [0.99, 0.99]
        gates = [CX([0, 1]), H([2])]

        sabre = SABRE(
            coupling,
            edge_fidelities=edge_fidelities,
            single_qubit_fidelities=single_fidelities,
            fidelity_threshold=0.0,
            fidelity_weight=1.0,
        )
        sabre.execute(copy.deepcopy(gates))

        assert set(sabre.initial_l2p).issubset({0, 1, 2, 3})

    def test_measure_only_qubit_uses_isolated_component(self):
        coupling = [(0, 1), (2, 3)]
        # qubit 7 has no coupling edge and is only visible through its
        # single-qubit fidelity, so it forms an isolated component
        single_fidelities = [0.0] * 8
        single_fidelities[7] = 0.99
        gates = [
            CX([0, 1]),
            CX([2, 3]),
            Measure([4]),
        ]

        sabre = SABRE(
            coupling,
            single_qubit_fidelities=single_fidelities,
        )
        sabre.execute(copy.deepcopy(gates))

        assert len(sabre.logic2phy) == 5
        assert len(set(sabre.logic2phy)) == 5
        assert set(sabre.logic2phy) == {0, 1, 2, 3, 7}
        assert sabre.logic2phy[4] == 7

    def test_sparse_physical_qubit_ids(self):
        coupling = [(10, 11), (20, 21)]
        gates = [CX([0, 1]), CX([2, 3])]

        sabre = SABRE(coupling)
        sabre.execute(copy.deepcopy(gates))

        assert _swap_count(sabre.phy_exe_gates) == 0
        assert check_routing(
            coupling,
            gates,
            sabre.phy_exe_gates,
            list(sabre.initial_l2p),
            sabre.logic2phy,
        )

    def test_constructor_validates_inputs(self):
        with pytest.raises(ValueError):
            SABRE([(0, 1)], edge_fidelities=[0.99, 0.99])

        with pytest.raises(ValueError):
            SABRE([(-1, 0)])

        with pytest.raises(ValueError):
            SABRE([(0, 1)], target_bits=[2])

    def test_backtracks_across_physical_capacities(self):
        gate_ops = []

        def append_chain(first, last):
            for qubit in range(first, last):
                gate_ops.append(CX([qubit, qubit + 1]))

        # logical components of size 5, 5, 4, 2 (16 qubits in total)
        append_chain(0, 4)
        append_chain(5, 9)
        append_chain(10, 13)
        append_chain(14, 15)

        coupling = []

        def append_component(first, last):
            coupling.extend((qubit, qubit + 1) for qubit in range(first, last))

        # physical components of size 6, 5, 5 (16 qubits in total): the
        # largest-first greedy choice puts the first 5-qubit component into
        # the 6-qubit component, which leaves no room for the 2-qubit one,
        # so a solution requires backtracking
        append_component(0, 5)
        append_component(10, 15)
        append_component(20, 24)
        phy_sets = [
            list(range(0, 6)),
            list(range(10, 15)),
            list(range(20, 25)),
        ]

        mapping = build_component_initial_mapping(
            gate_ops,
            coupling,
            [],
            [],
            phy_sets,
            "vf2_layout",
            0.5,
            16,
        )

        assert len(mapping) == 16
        assert len(set(mapping)) == 16
        five_qubit_components = [set(range(10, 15)), set(range(20, 25))]
        # the first 5-qubit logical component (q0..q4) must share a
        # 5-qubit physical component with the second one (q5..q9)
        first = {mapping[q] for q in range(0, 5)}
        second = {mapping[q] for q in range(5, 10)}
        assert first in five_qubit_components
        assert second in five_qubit_components
        assert first != second
        # the 4-qubit and 2-qubit components share the 6-qubit one
        assert {mapping[q] for q in range(10, 16)} <= set(range(0, 6))

    def test_rejects_edge_fidelity_size_mismatch(self):
        gate_ops = [H([0]), H([1])]
        with pytest.raises(ValueError):
            build_component_initial_mapping(
                gate_ops,
                [(0, 1)],
                [0.99, 0.99],
                [],
                [[0, 1]],
                "vf2_layout",
                0.5,
                2,
            )

    def test_component_layout_failure_raises(self):
        # every edge is unusable and there are too few usable single-qubit
        # fidelities to place the component without a layout
        gate_ops = [CX([0, 1])]
        with pytest.raises(RuntimeError):
            build_component_initial_mapping(
                gate_ops,
                [(0, 1)],
                [0.0],
                [0.5],
                [[0, 1]],
                "vf2_layout",
                0.5,
                2,
            )

    def test_rejects_duplicate_physical_qubits_across_components(self):
        gate_ops = [H([0]), H([1])]
        with pytest.raises(RuntimeError):
            build_component_initial_mapping(
                gate_ops,
                [],
                [],
                [],
                [[5], [5]],
                "vf2_layout",
                0.5,
                2,
            )


class TestComponentRoutingVerification:
    @staticmethod
    def _generate_component_circuit(rng, starts, sizes):
        gates = []
        for start, size in zip(starts, sizes):
            for _ in range(rng.randint(3, 15)):
                qubit_a = rng.randrange(size)
                qubit_b = rng.randrange(size)
                while qubit_b == qubit_a:
                    qubit_b = rng.randrange(size)
                if rng.random() < 0.7:
                    gates.append(CX([start + qubit_a, start + qubit_b]))
                else:
                    gates.append(H([start + qubit_a]))
        return gates

    @staticmethod
    def _component_coupling(sizes, extra=0, cyclic=False):
        coupling = []
        offset = 0
        for size in sizes:
            component_size = size + extra
            if component_size > 1:
                coupling.extend(
                    (offset + i, offset + i + 1)
                    for i in range(component_size - 1)
                )
            if cyclic and component_size > 2:
                coupling.append((offset, offset + component_size - 1))
            offset += component_size
        return coupling

    def test_random_disconnected_circuits(self):
        rng = random.Random(2026)
        coupling = self._component_coupling([4, 5])

        for case_index in range(50):
            gates = self._generate_component_circuit(
                rng,
                [0, 4],
                [3, 4],
            )
            sabre = SABRE(coupling)
            sabre.execute(copy.deepcopy(gates))

            assert check_routing(
                coupling,
                gates,
                sabre.phy_exe_gates,
                list(sabre.initial_l2p),
                sabre.logic2phy,
            ), f"check_routing failed for case {case_index}"

    def test_qasmbench_small_disconnected_components(self):
        self._run_qasmbench(
            lambda sizes: self._component_coupling(sizes),
        )

    def test_qasmbench_small_with_capacity_slack(self):
        # every physical component is a cycle with one spare qubit, so the
        # assignment has slack and the intra-component layout is not a path
        self._run_qasmbench(
            lambda sizes: self._component_coupling(
                sizes, extra=1, cyclic=True
            ),
        )

    @staticmethod
    def _run_qasmbench(build_coupling):
        project_root = Path(__file__).resolve().parents[6]
        qasm_dir = (
            project_root
            / "samples"
            / "qasm"
            / "benchpress"
            / "qasmbench-small"
        )
        if not qasm_dir.exists():
            pytest.skip("qasmbench-small directory not found")

        reader = QasmFileReader(qasm_dir)
        failed = []
        skipped = []

        for qasm_file in reader.iter_files():
            if "_transpiled" in qasm_file.name:
                continue
            try:
                dg = DG()
                dg.from_qasm_string(qasm_file.read_text())
            except Exception:
                skipped.append(qasm_file.stem)
                continue

            ir = dg.origin_ir
            logic_sets = split_logic_components(ir, dg.num_q)
            coupling = build_coupling([
                len(logic_set) for logic_set in logic_sets
            ])
            # singleton logical components have no coupling edge; their
            # physical qubits are only visible through the fidelities
            physical_count = (
                max(max(edge) for edge in coupling) + 1 if coupling else 0
            )
            single_fidelities = [0.99] * max(physical_count, dg.num_q)

            sabre = SABRE(
                coupling,
                single_qubit_fidelities=single_fidelities,
            )
            sabre.execute(copy.deepcopy(ir))
            if not check_routing(
                coupling,
                ir,
                sabre.phy_exe_gates,
                list(sabre.initial_l2p),
                sabre.logic2phy,
            ):
                failed.append(qasm_file.stem)

        assert not failed, (
            f"check_routing failed for: {failed}, "
            f"skipped (parse error): {skipped}"
        )


class TestCppPythonEquivalence:
    """Differential checks against the C++ SABRE binding.

    The binding is a build artifact; the tests are skipped when it has not
    been compiled for the running interpreter.
    """

    @staticmethod
    def _to_cpp(hp, gates):
        converted = []
        for gate in gates:
            if gate.name == "cx":
                converted.append(hp.CX(list(gate.targets)))
            elif gate.name == "h":
                converted.append(hp.H(list(gate.targets)))
            else:
                raise AssertionError(f"unsupported gate {gate.name}")
        return converted

    def test_multi_component_assignment_matches_cpp(self):
        hp = pytest.importorskip("wy_qcos.transpiler.high_performance")
        rng = random.Random(20261222)
        # physical components of 6 and 5 qubits host two 4-qubit logical
        # components, so the assignment step has to pick per component
        coupling = TestComponentRoutingVerification._component_coupling([6, 5])
        phy_component = {
            qubit: index
            for index, component in enumerate(split_phy_components(coupling))
            for qubit in component
        }

        for _ in range(20):
            generator = TestComponentRoutingVerification
            gates = generator._generate_component_circuit(rng, [0, 4], [4, 4])
            py_sabre = SABRE(coupling)
            py_sabre.execute(copy.deepcopy(gates))
            cpp_sabre = hp.SABRE(coupling)
            cpp_sabre.execute(self._to_cpp(hp, gates))

            py_init = list(py_sabre.initial_l2p)
            cpp_init = list(cpp_sabre.get_initial_mapping())
            assert len(py_init) == len(cpp_init) == 8
            for logic_set in split_logic_components(gates, 8):
                # every logical component stays inside one physical
                # component, and both implementations agree on which one
                py_used = {phy_component[py_init[q]] for q in logic_set}
                cpp_used = {phy_component[cpp_init[q]] for q in logic_set}
                assert len(py_used) == 1
                assert py_used == cpp_used

            assert check_routing(
                coupling,
                gates,
                py_sabre.phy_exe_gates,
                py_init,
                py_sabre.logic2phy,
            )
            assert check_routing(
                coupling,
                gates,
                cpp_sabre.get_physical_gates(),
                cpp_init,
                cpp_sabre.get_final_mapping(),
            )
