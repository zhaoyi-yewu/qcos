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

import copy

from wy_qcos.transpiler.cmss.circuit.dag_circuit import DAGCircuit
from wy_qcos.common.cmss.quantum_circuit import QuantumCircuit
from wy_qcos.common.cmss.register import QuantumRegister
from wy_qcos.common.cmss.measure import Measure


class Cut:
    """Cut class."""

    def __init__(self, circuit, MIP_result):
        """Init cut class.

        Args:
            circuit (QuantumCircuit): The input circuit.
            MIP_result (list(list(str))): The result of MIP.
        """
        self.circuit = circuit
        self.MIP_result = MIP_result
        self.dag = DAGCircuit.circuit_to_dag(self.circuit)
        self.operation_subcircuits = {}

    def cut_circuit(self):
        """Cutting circuit.

        Returns:
            subcircuits (list): Subcircuit List.
            qubit_allocation_map (dict): Mapping relationship between original
            circuit bits and subcircuit bits.
            eg. ubit_allocation_map[input circuit qubit]
            = [{subcircuit_idx, subcircuit_qubit}]
        """
        # Initialize encodings and map partitioned gates to subcircuits.
        self._initialize_gate_depth_encodings()
        # Allocate subcircuits for qubits and construct the mapping
        subcircuit_operations, subcircuit_width, qubit_allocation_map = (
            self._assign_qubits_to_subcircuits()
        )
        # Update subcircuit qubit information
        qubit_allocation_map = self._update_path_elements(
            qubit_allocation_map, subcircuit_width
        )
        # Generate subcircuit
        subcircuits = self.generate_subcircuits(
            subcircuit_operations=subcircuit_operations,
            path_mapping=qubit_allocation_map,
            subcircuit_widths=subcircuit_width,
            dag=self.dag,
        )
        return subcircuits, qubit_allocation_map

    def _initialize_gate_depth_encodings(self):
        """Map partitioned two-qubit gates to their subcircuits."""
        num = self.circuit._num_qubits
        two_qubit_gate_counter = {qubit: 0 for qubit in range(num)}
        partition_by_encoding = {
            gate: subcircuit_idx
            for subcircuit_idx, gates in enumerate(self.MIP_result)
            for gate in gates
        }
        for op_node in self.dag.topological_op_nodes():
            if len(op_node.qargs) == 2:
                mip_encoding = " ".join([
                    f"q[{qarg}]{two_qubit_gate_counter[qarg]}"
                    for qarg in op_node.qargs
                ])
                # Update the counter for two-qubit gates
                for qarg in op_node.qargs:
                    two_qubit_gate_counter[qarg] += 1
                subcircuit_idx = partition_by_encoding.get(mip_encoding)
                if subcircuit_idx is None:
                    raise ValueError(
                        "Partition result does not contain two-qubit gate "
                        f"{mip_encoding}"
                    )
                self.operation_subcircuits[op_node] = subcircuit_idx

    @staticmethod
    def _is_ignored_operation(operation_node):
        """Return whether an operation does not define wire ownership."""
        return (
            isinstance(operation_node.op, Measure)
            or len(operation_node.qargs) > 2
        )

    def _assign_single_qubit_operations(self):
        """Assign single-qubit operations without adding artificial cuts."""
        operation_subcircuits = dict(self.operation_subcircuits)
        for qubit in self.dag.qubits:
            operations = [
                operation
                for operation in self.dag.nodes_on_wire(
                    wire=qubit, only_ops=True
                )
                if not self._is_ignored_operation(operation)
            ]
            partitioned_positions = [
                (position, operation_subcircuits[operation])
                for position, operation in enumerate(operations)
                if operation in operation_subcircuits
            ]

            for position, operation in enumerate(operations):
                if operation in operation_subcircuits:
                    continue

                previous = [
                    item
                    for item in partitioned_positions
                    if item[0] < position
                ]
                following = [
                    item
                    for item in partitioned_positions
                    if item[0] > position
                ]
                previous_gate = previous[-1] if previous else None
                following_gate = following[0] if following else None

                if previous_gate is None and following_gate is None:
                    subcircuit_idx = 0
                elif previous_gate is None:
                    subcircuit_idx = following_gate[1]
                elif following_gate is None:
                    subcircuit_idx = previous_gate[1]
                else:
                    previous_distance = position - previous_gate[0]
                    following_distance = following_gate[0] - position
                    subcircuit_idx = (
                        previous_gate[1]
                        if previous_distance <= following_distance
                        else following_gate[1]
                    )
                operation_subcircuits[operation] = subcircuit_idx

        self.operation_subcircuits = operation_subcircuits

    def _assign_qubits_to_subcircuits(self):
        """Assign subcircuits to qubits and construct qubit allocation map.

        Returns:
            dict: Updated qubit allocation map.
        """
        self._assign_single_qubit_operations()
        subcircuit_operations = {
            idx: [] for idx in range(len(self.MIP_result))
        }
        subcircuit_widths = [0] * len(self.MIP_result)
        path_mapping = {}
        for qubit in self.dag.qubits:
            path_mapping[qubit] = []
            qubit_operations = list(
                self.dag.nodes_on_wire(wire=qubit, only_ops=True)
            )
            for op in qubit_operations:
                if self._is_ignored_operation(op):
                    continue
                closest_sc_idx = self.operation_subcircuits[op]

                path_element = {
                    "subcircuit_idx": closest_sc_idx,
                    "subcircuit_qubit": subcircuit_widths[closest_sc_idx],
                }
                if (
                    len(path_mapping[qubit]) == 0
                    or closest_sc_idx
                    != path_mapping[qubit][-1]["subcircuit_idx"]
                ):
                    path_mapping[qubit].append(path_element)
                    subcircuit_widths[closest_sc_idx] += 1

        for operation in self.dag.topological_op_nodes():
            if self._is_ignored_operation(operation):
                continue
            subcircuit_idx = self.operation_subcircuits[operation]
            subcircuit_operations[subcircuit_idx].append(operation)
        return subcircuit_operations, subcircuit_widths, path_mapping

    def _update_path_elements(self, path_mapping, subcircuit_widths):
        """Update the subcircuit qubit information of path element.

        Args:
            path_mapping (dict): The mapping of qubits to subcircuits.
            subcircuit_widths (list): The width of each subcircuit.

        Returns:
            dict: The updated path mapping.
        """
        for qubit in path_mapping:
            for path_element in path_mapping[qubit]:
                sc_idx = path_element["subcircuit_idx"]
                qubit_idx = path_element["subcircuit_qubit"]
                qreg_bit = QuantumRegister(
                    subcircuit_widths[sc_idx], name="q"
                )[qubit_idx]
                path_element["subcircuit_qubit"] = qreg_bit
        return path_mapping

    def compute_gate_distance(self, gate1, gate2):
        """Calculate the distance between two quantum gates.

        Args:
            gate1 (str): The string representation of the first gate.
            gate2 (str): The string representation of the second gate.

        Returns:
            float: Minimum distance between two doors
        """
        # Ensure gate1 is a gate with fewer parameters
        if len(gate1.split(" ")) > len(gate2.split(" ")):
            gate1, gate2 = gate2, gate1
        # Analyzing the quantum bit information of two gates.
        gate1_qubits = self._parse_gate_qubits(gate1)
        gate2_qubits = self._parse_gate_qubits(gate2)
        # Find the minimum distance on shared qubits
        min_distance = float("inf")
        for qubit_name, gate_idx1 in gate1_qubits:
            for qubit_name2, gate_idx2 in gate2_qubits:
                if qubit_name == qubit_name2:
                    min_distance = min(
                        min_distance, abs(gate_idx2 - gate_idx1)
                    )
        return min_distance

    def _parse_gate_qubits(self, gate_str):
        """Parsing the quantum bit information of the gate.

        Args:
            gate_str (str): String representation of the door

        Returns:
            List: Contains (quantum bit name, gate index)
        """
        parsed_qubits = []
        for q_arg in gate_str.split(" "):
            parts = q_arg.split("]")
            qubit_name = parts[0] + "]"
            gate_idx = int(parts[-1])
            parsed_qubits.append((qubit_name, gate_idx))
        return parsed_qubits

    def generate_subcircuits(
        self, subcircuit_operations, path_mapping, subcircuit_widths, dag
    ):
        """Generate subcircuits based on operation allocation and path mapping.

        Args:
            subcircuit_operations: Each subcircuit contains operational nodes
            path_mapping: Mapping of input qubits to subcircuit qubits
            subcircuit_widths: The size of each subcircuit
            dag: The DAG representation of the original circuit

        Returns:
            list: Generated subcircuit list
        """
        qubit_position_tracker = {qubit: 0 for qubit in path_mapping}
        circuit_list = [
            QuantumCircuit(size, size) for size in subcircuit_widths
        ]
        # Process operation nodes in topological order
        for operation_node in dag.topological_op_nodes():
            if isinstance(operation_node.op, Measure):
                continue
            if operation_node not in self.operation_subcircuits:
                continue
            containing_subcircuits = [
                sc_idx
                for sc_idx in subcircuit_operations.keys()
                if operation_node in subcircuit_operations[sc_idx]
            ]
            target_subcircuit = containing_subcircuits[0]
            target_qargs = []
            for qarg in operation_node.qargs:
                current_pointer = qubit_position_tracker[qarg]
                current_path = path_mapping[qarg][current_pointer]
                while current_path["subcircuit_idx"] != target_subcircuit:
                    qubit_position_tracker[qarg] += 1
                    current_pointer = qubit_position_tracker[qarg]
                    current_path = path_mapping[qarg][current_pointer]
                # Add target qubit
                target_qargs.append(current_path["subcircuit_qubit"])
            # Add operation to subcircuit.
            operation = copy.copy(operation_node.op)
            operation.targets = tuple(target_qargs)
            circuit_list[target_subcircuit].append(operation)
        return circuit_list
