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

"""Operation helpers shared by the native QPD implementation."""

from __future__ import annotations

from copy import deepcopy
from math import log2
from collections.abc import Sequence

import numpy as np

from wy_qcos.common.cmss.base_operation import BaseOperation
from wy_qcos.common.cmss.gate_operation import GateOperation

from .._wire_cutting_core import Operation


class UnitaryOperation(GateOperation):
    """An arbitrary unitary operation missing from the core gate library."""

    def __init__(
        self,
        matrix: np.ndarray,
        targets: Sequence[int] | None = None,
        label: str | None = None,
    ) -> None:
        matrix = np.asarray(matrix, dtype=np.complex128)
        if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1]:
            raise ValueError("Unitary matrix must be square.")
        num_qubits = int(round(log2(matrix.shape[0])))
        if matrix.shape[0] != 2**num_qubits:
            raise ValueError("Unitary dimension must be a power of two.")
        if not np.allclose(
            matrix.conj().T @ matrix,
            np.eye(matrix.shape[0]),
            atol=1e-10,
        ):
            raise ValueError("Matrix must be unitary.")
        bound_targets = list(targets) if targets is not None else None
        super().__init__(
            "unitary",
            bound_targets,
            operation_type=num_qubits,
            hermitian=False,
        )
        self._matrix = matrix.copy()
        self.label = label

    def to_matrix(self) -> np.ndarray:
        """Return a copy of the operation matrix."""
        return self._matrix.copy()

    def inverse(self) -> UnitaryOperation:
        """Return the inverse unitary operation."""
        return UnitaryOperation(
            self._matrix.conj().T,
            targets=self.targets,
            label=self.label,
        )

    def __eq__(self, other: object) -> bool:
        return (
            isinstance(other, UnitaryOperation)
            and self.targets == other.targets
            and self.label == other.label
            and np.array_equal(self._matrix, other._matrix)
        )


def operation_name(operation: object) -> str:
    """Return the stable name used by the QPD registry."""
    return str(getattr(operation, "name", "unitary")).lower()


def operation_params(operation: object) -> list:
    """Return operation parameters using the native field name."""
    params = getattr(operation, "arg_value", None)
    if params is None:
        params = getattr(operation, "params", None)
    return list(params) if params is not None else []


def operation_qubits(operation: object) -> tuple[int, ...]:
    """Return bound target qubits for either native circuit model."""
    if isinstance(operation, Operation):
        return tuple(operation.qubits)
    targets = getattr(operation, "targets", None)
    return tuple(targets) if targets is not None else ()


def operation_num_qubits(operation: object) -> int:
    """Return the number of qubits on which an operation acts."""
    if isinstance(operation, Operation):
        return len(operation.qubits)
    num_qubits = getattr(operation, "num_qubits", None)
    if num_qubits is not None:
        return int(num_qubits)
    operation_type = int(getattr(operation, "operation_type", 0))
    if operation_type > 0:
        return operation_type
    targets = getattr(operation, "targets", None)
    if targets:
        return len(targets)
    return 1


def operation_matrix(operation: object) -> np.ndarray:
    """Return a matrix for a native static unitary operation."""
    if isinstance(operation, Operation):
        return np.asarray(operation.matrix, dtype=np.complex128)
    to_matrix = getattr(operation, "to_matrix", None)
    if not callable(to_matrix):
        raise ValueError(
            f"Operation ({operation_name(operation)}) has no unitary matrix."
        )
    return np.asarray(to_matrix(), dtype=np.complex128)


def bind_operation(operation: BaseOperation, target: int) -> BaseOperation:
    """Copy an unbound local operation and bind it to one qubit."""
    bound = deepcopy(operation)
    bound.targets = [target]
    if isinstance(bound, GateOperation):
        bound.validate_params()
    return bound


__all__ = [
    "UnitaryOperation",
    "bind_operation",
    "operation_matrix",
    "operation_name",
    "operation_num_qubits",
    "operation_params",
    "operation_qubits",
]
