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

"""Class containing the basis in which to decompose an operation."""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np

from wy_qcos.common.cmss.base_operation import BaseOperation

from .operations import operation_matrix, operation_name, operation_params


_instruction_converter: Callable[[object], QPDBasis] | None = None


class QPDBasis:
    """Basis in which to decompose an operation.

    The ideal operation is represented by a quasiprobabilistic mixture of
    native local operation sequences.
    """

    def __init__(
        self,
        maps: Sequence[tuple[Sequence[BaseOperation], ...]],
        coeffs: Sequence[float],
    ):
        """Assign member variables.

        Args:
            maps: Local operation sequences for every decomposition term.
            coeffs: Real quasiprobability coefficients.
        """
        self._set_maps(maps)
        self.coeffs = coeffs

    @property
    def maps(
        self,
    ) -> tuple[tuple[list[BaseOperation], ...], ...]:
        """Get mappings for each qubit in the decomposition."""
        return self._maps

    def _set_maps(
        self,
        maps: Sequence[tuple[Sequence[BaseOperation], ...]],
    ) -> None:
        if len(maps) == 0:
            raise ValueError(
                "Number of maps passed to QPDBasis must be nonzero."
            )
        num_qubits = len(maps[0])
        if num_qubits not in (1, 2):
            raise ValueError("QPDBasis supports one or two qubits.")
        for i in range(1, len(maps)):
            if len(maps[i]) != num_qubits:
                raise ValueError(
                    "All maps must act on the same number of qubits. "
                    f"Index {i} contains {len(maps[i])} sequences but should "
                    f"contain {num_qubits}."
                )
        self._maps = tuple(
            tuple(
                operations
                if isinstance(operations, list)
                else list(operations)
                for operations in mapping
            )
            for mapping in maps
        )

    @property
    def num_qubits(self) -> int:
        """Get number of qubits that this decomposition acts on."""
        return len(self._maps[0])

    @property
    def coeffs(self) -> Sequence[float]:
        """Quasiprobability decomposition coefficients."""
        return self._coeffs

    @coeffs.setter
    def coeffs(self, coeffs: Sequence[float]) -> None:
        if len(coeffs) != len(self.maps):  # Note: cross-validation
            raise ValueError("Coefficients must be same length as maps.")
        weights = np.abs(coeffs)
        self._kappa = float(np.sum(weights))
        if self._kappa == 0:
            raise ValueError("At least one coefficient must be nonzero.")
        self._probabilities = weights / self._kappa
        self._coeffs = tuple(float(value) for value in coeffs)

    @property
    def probabilities(self) -> Sequence[float]:
        """Get the probabilities on which the maps will be sampled."""
        return self._probabilities

    @property
    def kappa(self) -> float:
        """Get the square root of the sampling overhead.

        This quantity is the sum of the magnitude of the coefficients.
        """
        return self._kappa

    @property
    def overhead(self) -> float:
        """Get the squared coefficient one-norm."""
        return self._kappa**2

    @staticmethod
    def from_instruction(gate: object, /) -> QPDBasis:
        """Generate a :class:`.QPDBasis` object, given a supported operation.

        This delegates to the registered native operation converter.

        Args:
            gate: The instruction from which to instantiate a decomposition

        Returns:
            The newly-instantiated :class:`QPDBasis` object
        """
        if _instruction_converter is None:
            raise RuntimeError(
                "The QPD decomposition registry is not initialized."
            )
        return _instruction_converter(gate)

    def __eq__(self, other):
        """Check equivalence for QPDBasis class."""
        if other.__class__ is not self.__class__:
            return False
        if len(self.maps) != len(other.maps) or len(self.coeffs) != len(
            other.coeffs
        ):
            return False
        if not _maps_equal(self.maps, other.maps):
            return False
        if not np.allclose(self.coeffs, other.coeffs):
            return False
        return True


def register_instruction_converter(
    converter: Callable[[object], QPDBasis],
) -> None:
    """Register the operation-to-basis converter without a cyclic import."""
    global _instruction_converter
    _instruction_converter = converter


def _maps_equal(
    left_maps: Sequence[tuple[Sequence[BaseOperation], ...]],
    right_maps: Sequence[tuple[Sequence[BaseOperation], ...]],
) -> bool:
    """Compare operation maps by native operation semantics."""
    for left_map, right_map in zip(left_maps, right_maps, strict=True):
        if len(left_map) != len(right_map):
            return False
        for left_sequence, right_sequence in zip(
            left_map, right_map, strict=True
        ):
            if len(left_sequence) != len(right_sequence):
                return False
            if not all(
                _operations_equal(left, right)
                for left, right in zip(
                    left_sequence, right_sequence, strict=True
                )
            ):
                return False
    return True


def _operations_equal(left: BaseOperation, right: BaseOperation) -> bool:
    """Compare native operations, including arbitrary matrix operations."""
    if operation_name(left) != operation_name(right):
        return False
    left_params = operation_params(left)
    right_params = operation_params(right)
    if len(left_params) != len(right_params):
        return False
    if not all(
        np.array_equal(left_param, right_param)
        for left_param, right_param in zip(
            left_params, right_params, strict=True
        )
    ):
        return False
    if getattr(left, "label", None) != getattr(right, "label", None):
        return False
    try:
        return bool(
            np.allclose(operation_matrix(left), operation_matrix(right))
        )
    except ValueError:
        return type(left) is type(right)
