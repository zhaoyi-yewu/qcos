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

"""Instruction to :class:`.QPDBasis` decompositions."""

from __future__ import annotations

from collections.abc import Iterable, Sequence, Callable
from typing import TypeVar

import numpy as np
from wy_qcos.common.cmss.base_operation import BaseOperation
from wy_qcos.common.cmss.gate_operation import (
    CH,
    CP,
    CRX,
    CRY,
    CRZ,
    CS,
    CSDG,
    CSX,
    CX,
    CY,
    CZ,
    DCX,
    ECR,
    H,
    ISWAP,
    P,
    RX,
    RXX,
    RY,
    RYY,
    RZ,
    RZZ,
    S,
    SDG,
    SWAP,
    SX,
    SXDG,
    T,
    TDG,
    X,
    Y,
    Z,
)
from wy_qcos.common.cmss.reset import Reset

from .operations import (
    UnitaryOperation,
    operation_matrix,
    operation_name,
    operation_num_qubits,
    operation_params,
)
from .qpd_basis import QPDBasis, register_instruction_converter
from .weyl import TwoQubitWeylDecomposition
from .instructions import QPDMeasure
from ..instructions import Move


_qpdbasis_from_instruction_funcs: dict[str, Callable[[object], QPDBasis]] = {}
ValueT = TypeVar("ValueT")


def unique_by_id(values: Iterable[ValueT]) -> list[ValueT]:
    """Return list objects once while preserving their first-seen order."""
    unique = []
    seen = set()
    for value in values:
        if id(value) not in seen:
            seen.add(id(value))
            unique.append(value)
    return unique


def _register_qpdbasis_from_instruction(*args):
    def g(f):
        for name in args:
            _qpdbasis_from_instruction_funcs[name] = f
        return f

    return g


def qpdbasis_from_instruction(gate: object, /) -> QPDBasis:
    """Generate a :class:`.QPDBasis` object, given a supported operation.

    All native two-qubit gates that provide ``to_matrix`` are supported.

    The :class:`.Move` operation, which can be used to specify a wire cut,
    is also supported.

    Returns:
        The newly-instantiated :class:`QPDBasis` object

    Raises:
        ValueError: Instruction not supported.
        ValueError: Cannot decompose instruction with unbound parameters.
        ValueError: ``to_matrix`` conversion of two-qubit gate failed.
    """
    try:
        f = _qpdbasis_from_instruction_funcs[operation_name(gate)]
    except KeyError:
        pass
    else:
        return f(gate)

    if operation_num_qubits(gate) == 2:
        try:
            mat = operation_matrix(gate)
        except Exception as ex:
            raise ValueError(
                "Matrix conversion of two-qubit operation "
                f"({operation_name(gate)}) failed. "
                "Often, this can be caused by unbound parameters."
            ) from ex
        d = TwoQubitWeylDecomposition.from_matrix(mat)
        u = _u_from_thetavec([d.a, d.b, d.c])
        retval = _nonlocal_qpd_basis_from_u(u)
        for operations in unique_by_id(m[0] for m in retval.maps):
            operations.insert(0, UnitaryOperation(d.k2_right))
            operations.append(UnitaryOperation(d.k1_right))
        for operations in unique_by_id(m[1] for m in retval.maps):
            operations.insert(0, UnitaryOperation(d.k2_left))
            operations.append(UnitaryOperation(d.k1_left))
        return retval

    raise ValueError(f"Instruction not supported: {operation_name(gate)}")


def _explicitly_supported_instructions() -> set[str]:
    """Return operation names with explicit automatic decomposition.

    Other two-qubit operations may be supported through a Cartan
    decomposition.

    Returns:
        Set of gate names supported for automatic decomposition.
    """
    return set(_qpdbasis_from_instruction_funcs)


def _copy_unique_sublists(lsts: tuple[list, ...], /) -> tuple[list, ...]:
    """Copy each list in a sequence of lists while preserving uniqueness.

    This is useful to ensure that the two sets of ``maps`` in a
    :class:`QPDBasis` will be independent of each other.  This enables one to
    subsequently edit the ``maps`` independently of each other (e.g., to apply
    single-qubit pre- or post-rotations.
    """
    copy_by_id: dict[int, list] = {}
    for lst in lsts:
        if id(lst) not in copy_by_id:
            copy_by_id[id(lst)] = lst.copy()
    return tuple(copy_by_id[id(lst)] for lst in lsts)


def _u_from_thetavec(
    theta: np.typing.NDArray[np.float64] | Sequence[float], /
) -> np.typing.NDArray[np.complex128]:
    r"""Exponentiate the non-local portion of a KAK decomposition.

    This implements Eq. (6) of https://arxiv.org/abs/2006.11174v2:

    .. math::

       \exp [ i ( \sum_\alpha^3 \theta_\alpha \,
       \sigma_\alpha \otimes \sigma_\alpha ) ]
       =
       \sum_{\alpha=0}^3 u_\alpha \, \sigma_\alpha \otimes \sigma_\alpha

    where each :math:`\theta_\alpha` is assumed to be real, and
    :math:`u_\alpha` is complex in general.
    """
    theta = np.asarray(theta, dtype=np.float64)
    if theta.shape != (3,):
        raise ValueError(
            f"theta vector has wrong shape: {theta.shape}; expected length 3"
        )
    # First, we note that if we choose the basis vectors II, XX, YY, and ZZ,
    # then the following matrix represents one application of the summation in
    # the exponential:
    #
    #   0   θx  θy  θz
    #   θx  0  -θz -θy
    #   θy -θz  0  -θx
    #   θz -θy -θx  0
    #
    # This matrix is symmetric and can be exponentiated by diagonalizing it.
    # Its eigendecomposition is given by:
    eigvals = np.array([
        -theta[0] - theta[1] - theta[2],
        -theta[0] + theta[1] + theta[2],
        -theta[1] + theta[2] + theta[0],
        -theta[2] + theta[0] + theta[1],
    ])
    eigvecs = np.ones([1, 1]) / 2 - np.eye(4)
    # Finally, we exponentiate the eigenvalues of the matrix in diagonal form.
    # We also project to the vector [1,0,0,0] on the right, since the
    # multiplicative identity is given by II.
    return np.transpose(eigvecs) @ (np.exp(1j * eigvals) * eigvecs[:, 0])


def _nonlocal_qpd_basis_from_u(
    u: np.typing.NDArray[np.complex128] | Sequence[complex], /
) -> QPDBasis:
    u = np.asarray(u)
    if u.shape != (4,):
        raise ValueError(
            f"u vector has wrong shape: {u.shape}; expected length 4"
        )
    # The following operations are described in Sec. 2.3 of
    # https://quantum-journal.org/papers/q-2021-01-28-388/
    #
    # Projective measurements in each basis
    A0x = [H(), QPDMeasure(), H()]
    A0y = [SX(), QPDMeasure(), SXDG()]
    A0z = [QPDMeasure()]
    # Single qubit rotations that swap two axes.  There are "plus" and "minus"
    # versions of these rotations.  The "minus" rotations also flip the sign
    # along that axis.
    Axyp = [S(), Y()]
    Axym = [Z()] + Axyp
    Ayzp = [SX(), Z()]
    Ayzm = [X()] + Ayzp
    Azxp = [H()]
    Azxm = [Y()] + Azxp
    # Single qubit rotations by ±pi/4 about each axis.
    B0xp = [SX()]
    B0xm = [SXDG()]
    B0yp = [RY(arg_value=0.5 * np.pi)]
    B0ym = [RY(arg_value=-0.5 * np.pi)]
    B0zp = [S()]
    B0zm = [SDG()]
    # Projective measurements, each followed by the proper flip.
    Bxy = A0z + [X()]
    Byz = A0x + [Y()]
    Bzx = A0y + [Z()]
    # The following values occur repeatedly in the coefficients
    uu01 = u[0] * np.conj(u[1])
    uu02 = u[0] * np.conj(u[2])
    uu03 = u[0] * np.conj(u[3])
    uu12 = u[1] * np.conj(u[2])
    uu23 = u[2] * np.conj(u[3])
    uu31 = u[3] * np.conj(u[1])
    coeffs, maps1, maps2 = zip(
        # First line of Eq. (19) in
        # https://quantum-journal.org/papers/q-2021-01-28-388/
        (np.abs(u[0]) ** 2, [], []),  # Identity
        (np.abs(u[1]) ** 2, [X()], [X()]),
        (np.abs(u[2]) ** 2, [Y()], [Y()]),
        (np.abs(u[3]) ** 2, [Z()], [Z()]),
        # Second line
        (2 * np.real(uu01), A0x, A0x),
        (2 * np.real(uu02), A0y, A0y),
        (2 * np.real(uu03), A0z, A0z),
        (0.5 * np.real(uu12), Axyp, Axyp),
        (-0.5 * np.real(uu12), Axyp, Axym),
        (-0.5 * np.real(uu12), Axym, Axyp),
        (0.5 * np.real(uu12), Axym, Axym),
        (0.5 * np.real(uu23), Ayzp, Ayzp),
        (-0.5 * np.real(uu23), Ayzp, Ayzm),
        (-0.5 * np.real(uu23), Ayzm, Ayzp),
        (0.5 * np.real(uu23), Ayzm, Ayzm),
        (0.5 * np.real(uu31), Azxp, Azxp),
        (-0.5 * np.real(uu31), Azxp, Azxm),
        (-0.5 * np.real(uu31), Azxm, Azxp),
        (0.5 * np.real(uu31), Azxm, Azxm),
        (-0.5 * np.real(uu01), B0xp, B0xp),
        (0.5 * np.real(uu01), B0xp, B0xm),
        (0.5 * np.real(uu01), B0xm, B0xp),
        (-0.5 * np.real(uu01), B0xm, B0xm),
        (-0.5 * np.real(uu02), B0yp, B0yp),
        (0.5 * np.real(uu02), B0yp, B0ym),
        (0.5 * np.real(uu02), B0ym, B0yp),
        (-0.5 * np.real(uu02), B0ym, B0ym),
        (-0.5 * np.real(uu03), B0zp, B0zp),
        (0.5 * np.real(uu03), B0zp, B0zm),
        (0.5 * np.real(uu03), B0zm, B0zp),
        (-0.5 * np.real(uu03), B0zm, B0zm),
        (-2 * np.real(uu12), Bxy, Bxy),
        (-2 * np.real(uu23), Byz, Byz),
        (-2 * np.real(uu31), Bzx, Bzx),
        # Third line
        (np.imag(uu01), A0x, B0xp),
        (-np.imag(uu01), A0x, B0xm),
        (np.imag(uu01), B0xp, A0x),
        (-np.imag(uu01), B0xm, A0x),
        (np.imag(uu02), A0y, B0yp),
        (-np.imag(uu02), A0y, B0ym),
        (np.imag(uu02), B0yp, A0y),
        (-np.imag(uu02), B0ym, A0y),
        (np.imag(uu03), A0z, B0zp),
        (-np.imag(uu03), A0z, B0zm),
        (np.imag(uu03), B0zp, A0z),
        (-np.imag(uu03), B0zm, A0z),
        (np.imag(uu12), Axyp, Bxy),
        (-np.imag(uu12), Axym, Bxy),
        (np.imag(uu12), Bxy, Axyp),
        (-np.imag(uu12), Bxy, Axym),
        (np.imag(uu23), Ayzp, Byz),
        (-np.imag(uu23), Ayzm, Byz),
        (np.imag(uu23), Byz, Ayzp),
        (-np.imag(uu23), Byz, Ayzm),
        (np.imag(uu31), Azxp, Bzx),
        (-np.imag(uu31), Azxm, Bzx),
        (np.imag(uu31), Bzx, Azxp),
        (-np.imag(uu31), Bzx, Azxm),
    )
    maps = list(zip(maps1, _copy_unique_sublists(maps2)))
    return QPDBasis(maps, coeffs)


@_register_qpdbasis_from_instruction("swap")
def _(unused_gate: SWAP):
    return _nonlocal_qpd_basis_from_u([(1 + 1j) / np.sqrt(8)] * 4)


@_register_qpdbasis_from_instruction("iswap")
def _(unused_gate: ISWAP):
    return _nonlocal_qpd_basis_from_u([0.5, 0.5j, 0.5j, 0.5])


@_register_qpdbasis_from_instruction("dcx")
def _(unused_gate: DCX):
    retval = qpdbasis_from_instruction(ISWAP())
    # Apply the local rotations in the native DCX equivalence.
    for operations in unique_by_id(m[0] for m in retval.maps):
        operations.insert(0, SDG())
        operations.insert(0, H())
    for operations in unique_by_id(m[1] for m in retval.maps):
        operations.insert(0, SDG())
        operations.append(H())
    return retval


@_register_qpdbasis_from_instruction("rxx", "ryy", "rzz", "crx", "cry", "crz")
def _(gate: RXX | RYY | RZZ | CRX | CRY | CRZ):
    # Sample local operations to construct a virtual two-qubit gate.
    # https://iopscience.iop.org/article/10.1088/1367-2630/abd7bc/pdf
    name = operation_name(gate)
    pauli: BaseOperation
    r_plus: BaseOperation
    r_minus: BaseOperation
    if name in ("rxx", "crx"):
        pauli = X()
        r_plus = SX()
        r_minus = SXDG()
        # x basis measurement (and back again)
        measurement_0 = [H(), QPDMeasure(), H()]
    elif name in ("ryy", "cry"):
        pauli = Y()
        r_plus = RY(arg_value=0.5 * np.pi)
        r_minus = RY(arg_value=-0.5 * np.pi)
        # y basis measurement (and back again)
        measurement_0 = [SX(), QPDMeasure(), SXDG()]
    else:
        if name not in ("rzz", "crz"):
            raise ValueError(f"Unsupported rotation operation: {name}")
        pauli = Z()
        r_plus = S()
        r_minus = SDG()
        # z basis measurement
        measurement_0 = [QPDMeasure()]

    measurement_1 = measurement_0.copy()

    # Specify the operations to be inserted for systems 1 and 2
    maps: list[tuple[list[BaseOperation], list[BaseOperation]]] = [
        ([], []),  # Identity
        ([pauli], [pauli]),
        (measurement_0, [r_plus]),
        (measurement_0, [r_minus]),
        ([r_plus], measurement_1),
        ([r_minus], measurement_1),
    ]

    theta = _theta_from_instruction(gate)

    if name[0] == "c":
        # Following Eq. (C.4) of https://arxiv.org/abs/2205.00016v2,
        # which implements controlled single qubit rotations in terms of a
        # parametric two-qubit rotation.
        theta = -theta / 2
        # Modify `maps`
        for operations in unique_by_id(m[0] for m in maps):
            if operations and name != "crz":
                if name == "cry":
                    operations.insert(0, S())
                    operations.append(SDG())
                operations.insert(0, H())
                operations.append(H())
        rot = {"x": RX, "y": RY, "z": RZ}[name[2]](arg_value=-theta)
        for operations in unique_by_id(m[1] for m in maps):
            operations.append(rot)

    # Generate QPD coefficients for gates specified by Mitarai et al -
    # https://iopscience.iop.org/article/10.1088/1367-2630/abd7bc/pd
    theta_prime = -theta / 2  # theta as defined by Mitarai and Fujii
    cs_theta_prime = np.cos(theta_prime) * np.sin(theta_prime)
    coeffs = [
        np.cos(theta_prime) ** 2,
        np.sin(theta_prime) ** 2,
        # Native rotations use exp(-i*P*theta/2), so r_plus represents
        # exp(-i*Z*pi/4), and similar for RX and RY.  Following Mitarai and
        # Fujii Eq. (6), the correct signs are therefore given by
        -cs_theta_prime,
        cs_theta_prime,
        -cs_theta_prime,
        cs_theta_prime,
    ]

    return QPDBasis(maps, coeffs)


@_register_qpdbasis_from_instruction("cs", "csdg")
def _(gate: CS | CSDG):
    theta = np.pi / 2
    rot_gate: BaseOperation = T()
    if operation_name(gate) == "csdg":
        theta *= -1
        rot_gate = TDG()
    retval = qpdbasis_from_instruction(CRZ(arg_value=theta))
    for operations in unique_by_id(m[0] for m in retval.maps):
        operations.insert(0, rot_gate)
    return retval


@_register_qpdbasis_from_instruction("cp")
def _(gate: CP):
    theta = _theta_from_instruction(gate)
    retval = qpdbasis_from_instruction(CRZ(arg_value=theta))
    for operations in unique_by_id(m[0] for m in retval.maps):
        operations.insert(0, P(arg_value=theta / 2))
    return retval


@_register_qpdbasis_from_instruction("csx")
def _(unused_gate: CSX):
    retval = qpdbasis_from_instruction(CRX(arg_value=np.pi / 2))
    for operations in unique_by_id(m[0] for m in retval.maps):
        operations.insert(0, T())
    return retval


@_register_qpdbasis_from_instruction("csxdg")
def _(unused_gate: BaseOperation):
    retval = qpdbasis_from_instruction(CRX(arg_value=-np.pi / 2))
    for operations in unique_by_id(m[0] for m in retval.maps):
        operations.insert(0, TDG())
    return retval


@_register_qpdbasis_from_instruction("cx", "cy", "cz", "ch")
def _(gate: CX | CY | CZ | CH):
    # Sample local operations to construct a virtual two-qubit gate.
    # https://iopscience.iop.org/article/10.1088/1367-2630/abd7bc/pdf
    measurement_0 = [SDG(), QPDMeasure()]
    measurement_1 = measurement_0.copy()

    # Specify the operations to be inserted for systems 1 and 2
    maps: list[tuple[list[BaseOperation], list[BaseOperation]]] = [
        ([SDG()], [SDG()]),
        ([S()], [S()]),
        # R-R+ simplifies to I
        (measurement_0, []),
        (measurement_0, [Z()]),
        # R-R+ simplifies to I
        ([], measurement_1),
        ([Z()], measurement_1),
    ]

    name = operation_name(gate)
    if name != "cz":
        # Sandwich target operations inside the required basis rotations.
        for operations in unique_by_id(m[1] for m in maps):
            if operations:
                if name in ("cx", "cy"):
                    operations.insert(0, H())
                    operations.append(H())
                    if name == "cy":
                        operations.insert(0, SDG())
                        operations.append(S())
                elif name == "ch":
                    operations.insert(0, RY(arg_value=-np.pi / 4))
                    operations.append(RY(arg_value=np.pi / 4))

    coeffs = [0.5, 0.5, 0.5, -0.5, 0.5, -0.5]

    return QPDBasis(maps, coeffs)


@_register_qpdbasis_from_instruction("ecr")
def _(unused_gate: ECR):
    retval = qpdbasis_from_instruction(CX())
    # Apply the local rotations in the native ECR equivalence.
    for operations in unique_by_id(m[0] for m in retval.maps):
        operations.insert(0, S())
        operations.append(X())
    for operations in unique_by_id(m[1] for m in retval.maps):
        operations.insert(0, SX())
    return retval


def _theta_from_instruction(gate: BaseOperation, /) -> float:
    param_gates = {"rxx", "ryy", "rzz", "crx", "cry", "crz", "cp"}

    name = operation_name(gate)
    if name not in param_gates:
        raise ValueError(f"Unsupported parameterized operation: {name}")

    # A symbolic parameter cannot be converted to float here.
    try:
        theta = float(operation_params(gate)[0])
    except (IndexError, TypeError, ValueError) as err:
        raise ValueError(
            f"Cannot decompose ({name}) instruction with unbound parameters."
        ) from err

    return theta


@_register_qpdbasis_from_instruction("move")
def _(unused_gate: Move):
    i_measurement = [Reset()]
    x_measurement = [H(), QPDMeasure(), Reset()]
    y_measurement = [SX(), QPDMeasure(), Reset()]
    z_measurement = [QPDMeasure(), Reset()]

    prep_0 = [Reset()]
    prep_1 = [Reset(), X()]
    prep_plus = [Reset(), H()]
    prep_minus = [Reset(), X(), H()]
    prep_iplus = [Reset(), SXDG()]
    prep_iminus = [Reset(), X(), SXDG()]

    # https://arxiv.org/abs/1904.00102v2 Eqs. (12)-(19)
    maps1, maps2, coeffs = zip(
        (i_measurement, prep_0, 0.5),
        (i_measurement, prep_1, 0.5),
        (x_measurement, prep_plus, 0.5),
        (x_measurement, prep_minus, -0.5),
        (y_measurement, prep_iplus, 0.5),
        (y_measurement, prep_iminus, -0.5),
        (z_measurement, prep_0, 0.5),
        (z_measurement, prep_1, -0.5),
    )
    maps = list(zip(maps1, maps2))
    return QPDBasis(maps, coeffs)


register_instruction_converter(qpdbasis_from_instruction)
