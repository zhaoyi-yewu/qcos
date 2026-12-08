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

"""Two-qubit Cartan decomposition implemented with NumPy."""

from __future__ import annotations

from dataclasses import dataclass
from math import sqrt

import numpy as np


_MAGIC_BASIS = np.array(
    [
        [1, 0, 0, 1j],
        [0, 1j, 1, 0],
        [0, 1j, -1, 0],
        [1, 0, 0, -1j],
    ],
    dtype=np.complex128,
) / sqrt(2)
_MAGIC_BASIS_DAG = _MAGIC_BASIS.conj().T
_CARTAN_SYSTEM = np.array(
    [
        [1, 1, -1, 1],
        [1, 1, 1, -1],
        [1, -1, -1, -1],
        [1, -1, 1, 1],
    ],
    dtype=float,
)


@dataclass(frozen=True)
class TwoQubitWeylDecomposition:
    """Local and nonlocal factors of an arbitrary two-qubit unitary."""

    a: float
    b: float
    c: float
    k1_left: np.ndarray
    k1_right: np.ndarray
    k2_left: np.ndarray
    k2_right: np.ndarray

    @classmethod
    def from_matrix(cls, matrix: np.ndarray) -> TwoQubitWeylDecomposition:
        """Decompose a 4-by-4 unitary into local and Cartan factors."""
        matrix = np.asarray(matrix, dtype=np.complex128)
        if matrix.shape != (4, 4):
            raise ValueError("Two-qubit decomposition requires a 4x4 matrix.")
        if not np.allclose(matrix.conj().T @ matrix, np.eye(4), atol=1e-8):
            raise ValueError(
                "Two-qubit decomposition requires a unitary matrix."
            )

        phase = np.angle(np.linalg.det(matrix)) / 4
        special_unitary = matrix * np.exp(-1j * phase)
        magic_unitary = _MAGIC_BASIS_DAG @ special_unitary @ _MAGIC_BASIS
        real_part = np.real(magic_unitary)
        imag_part = np.imag(magic_unitary)

        left, _, right_dag = np.linalg.svd(real_part)
        right = right_dag.conj().T
        diagonalizer = left.conj().T @ imag_part @ right
        _, rotation = np.linalg.eigh(diagonalizer)
        left = left @ rotation
        right = right @ rotation
        if np.linalg.det(left) < 0:
            left[:, 0] *= -1
        if np.linalg.det(right) < 0:
            right[:, 0] *= -1

        diagonal = left.conj().T @ magic_unitary @ right
        angles = np.angle(np.diag(diagonal))
        parameters = np.linalg.solve(_CARTAN_SYSTEM, angles)[1:]
        parameters[np.abs(parameters) < 1e-12] = 0

        left_product = _MAGIC_BASIS @ left @ _MAGIC_BASIS_DAG
        right_product = _MAGIC_BASIS @ right.T @ _MAGIC_BASIS_DAG
        k1_left, k1_right = _decompose_product_gate(left_product)
        k2_left, k2_right = _decompose_product_gate(right_product)
        return cls(
            float(parameters[0]),
            float(parameters[1]),
            float(parameters[2]),
            k1_left,
            k1_right,
            k2_left,
            k2_right,
        )


def _decompose_product_gate(
    matrix: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Factor a two-qubit product unitary into two SU(2) matrices."""
    row, column = np.unravel_index(np.argmax(np.abs(matrix)), matrix.shape)
    left = np.zeros((2, 2), dtype=np.complex128)
    right = np.zeros((2, 2), dtype=np.complex128)
    for left_row in range(2):
        for left_column in range(2):
            left[(row >> 1) ^ left_row, (column >> 1) ^ left_column] = matrix[
                row ^ (left_row << 1), column ^ (left_column << 1)
            ]
            right[(row & 1) ^ left_row, (column & 1) ^ left_column] = matrix[
                row ^ left_row, column ^ left_column
            ]

    left_det = np.linalg.det(left)
    right_det = np.linalg.det(right)
    if abs(left_det) < 1e-14 or abs(right_det) < 1e-14:
        raise ValueError("Unable to factor local two-qubit operations.")
    left /= np.sqrt(left_det)
    right /= np.sqrt(right_det)
    denominator = left[row >> 1, column >> 1] * right[row & 1, column & 1]
    factor = matrix[row, column] / denominator
    if np.real(factor) < 0:
        left *= -1
    return left, right


__all__ = ["TwoQubitWeylDecomposition"]
