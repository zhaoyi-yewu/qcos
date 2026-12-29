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

r"""Readout error mitigation (REM).

Calibrates per-qubit 2x2 confusion matrices by preparing the \|0> and \|1>
states and measuring, then applies pseudo-inverse correction to
measurement probabilities.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any
from collections.abc import Sequence

import numpy as np
from schema import Optional, Or

from wy_qcos.common.cmss.quantum_circuit import QuantumCircuit
from wy_qcos.common.cmss.gate_operation import GateOperation
from wy_qcos.common.cmss.base_operation import OperationType
from wy_qcos.common.cmss.measure import Measure
from wy_qcos.qem.mitigation_base import MitigationBase
from wy_qcos.qem.utils import (
    counts_to_probabilities,
    closest_positive_distribution,
    expectation_from_probabilities,
    marginal_samples,
    samples_to_probabilities,
)

logger = logging.getLogger(__name__)

MAX_GLOBAL_MATRIX_QUBITS = 15

# 2x2 identity confusion matrix. Used as a passthrough for qubits
# without a healthy cached matrix (uncalibrated or bad/denied), so a
# tensored mitigation built over several qubits still corrects the
# healthy ones instead of falling back for the whole circuit. The
# identity is both row- and column-stochastic, so it is neutral under
# either confusion-matrix convention.
IDENTITY_CONFUSION = np.eye(2)


def build_local_confusion_matrix(
    per_qubit_confusion: dict[int, np.ndarray],
    target_qubits: Sequence[int],
) -> np.ndarray:
    """Build Kronecker product of per-qubit confusion matrices.

    Args:
        per_qubit_confusion: Mapping from qubit index to its 2x2
            confusion matrix.
        target_qubits: Qubit indices to tensor together.

    Returns:
        Kronecker product confusion matrix of shape (2^k, 2^k).

    Raises:
        ValueError: If target_qubits is empty.
    """
    if not target_qubits:
        raise ValueError("target_qubits is empty")
    mats = [per_qubit_confusion[q] for q in target_qubits]
    out = mats[0]
    for m in mats[1:]:
        out = np.kron(out, m)
    return out


def mitigate_readout(
    probabilities: np.ndarray, confusion_matrix: np.ndarray
) -> np.ndarray:
    """Apply pseudo-inverse readout mitigation.

    Computes the inverse of the confusion matrix and applies it to the raw
    probability vector, then projects the resulting quasi-distribution
    onto the closest valid probability distribution (mitiq-style L2
    projection). This is more faithful than clip-and-renormalize when the
    pseudo-inverse produces large negative quasi-probabilities.

    Args:
        probabilities: Raw probability vector.
        confusion_matrix: Readout confusion matrix.

    Returns:
        Mitigated probability vector (valid probability distribution).

    Raises:
        ValueError: If confusion_matrix is not square.
    """
    if confusion_matrix.shape[0] != confusion_matrix.shape[1]:
        raise ValueError("confusion_matrix must be square")
    pinv = np.linalg.pinv(confusion_matrix)
    quasi = pinv @ probabilities
    return closest_positive_distribution(quasi)


def build_confusion_matrix_from_counts(
    counts_list: list[dict[str, int]], num_qubits: int
) -> np.ndarray:
    """Build confusion matrix from calibration measurement counts.

    Each entry in counts_list corresponds to one prepared basis state.
    Column i of the matrix = probability distribution when state i
    was prepared.

    Args:
        counts_list: List of measurement count dicts, one per prepared state.
        num_qubits: Number of qubits (1 for per-qubit calibration).

    Returns:
        Confusion matrix of shape (2**num_qubits, 2**num_qubits).
    """
    dim = 2**num_qubits
    mat = np.zeros((dim, dim), dtype=float)
    for i, counts in enumerate(counts_list):
        if i < dim:
            probs = counts_to_probabilities(counts, num_qubits)
            mat[:, i] = probs
    return mat


def expectation_from_samples_unbiased(
    local_samples: np.ndarray,
    local_confusion_matrices: Sequence[np.ndarray],
) -> float:
    """Unbiased readout-mitigated parity estimator from samples.

    Avoids building the full 2^k marginal when support size k is large.

    Args:
        local_samples: 2-D array of shape (nshots, k) with 0/1 outcomes.
        local_confusion_matrices: Sequence of k 2x2 confusion matrices.

    Returns:
        Unbiased readout-mitigated parity expectation value.

    Raises:
        ValueError: If inputs are invalid.
    """
    if local_samples.ndim != 2:
        raise ValueError("local_samples must be 2D (nshots, k)")
    k = local_samples.shape[1]
    if k == 0:
        return 1.0
    if len(local_confusion_matrices) != k:
        raise ValueError(
            "local_confusion_matrices length must equal number of columns"
        )
    if local_samples.shape[0] == 0:
        return 0.0

    scores = np.ones(local_samples.shape[0], dtype=float)
    norms = np.ones(local_samples.shape[0], dtype=float)
    for i, cm in enumerate(local_confusion_matrices):
        cm_arr = np.asarray(cm, dtype=float)
        if cm_arr.shape != (2, 2):
            raise ValueError("each confusion matrix must be (2, 2)")
        inv = np.linalg.pinv(cm_arr)
        bits = local_samples[:, i]
        w = inv[0] - inv[1]
        n = inv[0] + inv[1]
        scores *= np.where(bits == 0, w[0], w[1])
        norms *= np.where(bits == 0, n[0], n[1])

    mask = norms != 0
    if not np.any(mask):
        return 0.0
    return float((scores[mask] / norms[mask]).mean())


def mitigate_observable_from_samples(
    samples: np.ndarray,
    support: Sequence[int],
    per_qubit: dict[int, np.ndarray],
    target_qubits_group: Sequence[int],
    marginal_max_support: int = 10,
) -> float:
    """Compute readout-mitigated observable (adaptive strategy).

    Uses exact marginal mitigation for small support (<=threshold),
    and the unbiased estimator for large support.

    Args:
        samples: Measurement samples (nshots, num_qubits).
        support: Logical qubit indices of non-identity Pauli terms.
        per_qubit: Per-qubit 2x2 confusion matrices.
        target_qubits_group: Physical qubit indices for the measurement group.
        marginal_max_support: Max support for exact marginal method.

    Returns:
        Readout-mitigated expectation value.
    """
    if not support:
        return 1.0
    support_phys = [target_qubits_group[i] for i in support]
    if len(support) <= marginal_max_support:
        local_cm = build_local_confusion_matrix(per_qubit, support_phys)
        local_samp = marginal_samples(samples, list(support))
        local_probs = samples_to_probabilities(local_samp, len(support))
        local_probs_rem = mitigate_readout(local_probs, local_cm)
        return expectation_from_probabilities(local_probs_rem, support)
    local_samples = marginal_samples(samples, list(support))
    local_cm_list = [per_qubit[q] for q in support_phys]
    return expectation_from_samples_unbiased(local_samples, local_cm_list)


class ReadoutMitigation(MitigationBase):
    """Readout error mitigation technique.

    Corrects measurement errors by calibrating per-qubit confusion matrices
    and applying pseudo-inverse correction to measurement probabilities.
    """

    qem_options_schema: dict[Any, Any] = {
        Optional("enabled"): bool,
        Optional("calibration_shots"): int,
        Optional("cache_ttl"): int,
        Optional("max_correction_threshold"): Or(int, float),
    }
    qem_options_metadata = {
        "enabled": {
            "alias_name": "启用读出误差缓解",
            "description": "是否启用读出误差缓解，未配置时默认为 false。",
            "default": False,
        },
        "calibration_shots": {
            "alias_name": "校准采样次数",
            "description": (
                "设置每个读出校准线路的采样次数，用于估计混淆矩阵。"
            ),
        },
        "cache_ttl": {
            "alias_name": "校准缓存时长",
            "description": "设置读出校准数据的缓存有效时长，单位为秒。",
        },
        "max_correction_threshold": {
            "alias_name": "最大校正阈值",
            "description": (
                "设置读出校正允许的最大概率偏移；0 表示关闭安全回退，"
                "文档建议的范围未作为提交约束。"
            ),
            "field_constraints": {
                "runtime": {
                    "on_invalid": "fallback",
                    "custom": [
                        {
                            "when": "校正偏移超过非零阈值",
                            "rule": "当前线路回退到原始计数，不应用读出校正。",
                        }
                    ],
                }
            },
        },
    }

    def __init__(
        self,
        calibration_shots: int = 8192,
        cache_ttl: int = 3600,
        max_correction_threshold: float = 0.30,
        cache_dir: str | None = None,
    ):
        """Initialize readout mitigation.

        Args:
            calibration_shots: Number of shots for calibration circuits.
            cache_ttl: Calibration cache time-to-live in seconds. 3600 (1h)
                by default -- quafu readout characteristics drift on an
                hourly timescale, so longer TTLs cause stale calibration
                that under-corrects.
            max_correction_threshold: Safety threshold (0-1). If the
                pseudo-inverse shifts any probability by more than this
                fraction, REM treats the correction as noise amplification
                and falls back to the raw counts for that circuit. 0.30 by
                default; set to 0 to disable the guard.
            cache_dir: Directory for the on-disk readout calibration
                cache. None disables caching (re-calibrate every run).
        """
        super().__init__("readout")
        self._calibration_shots = calibration_shots
        self._cache_ttl = cache_ttl
        self._max_correction_threshold = max_correction_threshold
        self._cache_dir = cache_dir
        self._calibration_data: dict[str, Any] | None = None

    def set_config(self, config: dict[str, Any]) -> None:
        super().set_config(config)
        self._calibration_shots = config.get(
            "calibration_shots", self._calibration_shots
        )
        self._cache_ttl = config.get("cache_ttl", self._cache_ttl)
        if "max_correction_threshold" in config:
            self._max_correction_threshold = float(
                config["max_correction_threshold"]
            )
        if "cache_dir" in config and config["cache_dir"]:
            self._cache_dir = config["cache_dir"]

    def needs_calibration(self) -> bool:
        return True

    def validate_device(self, device_config: dict[str, Any]) -> tuple:
        return (True, None)

    def build_calibration_circuits(
        self, target_qubits: list[int]
    ) -> list[dict[str, Any]]:
        r"""Build per-qubit calibration circuits.

        For each qubit, generates two circuits:
        - Prepare \|0> (no gate) and measure
        - Prepare \|1> (X gate) and measure

        Args:
            target_qubits: Qubit indices to calibrate.

        Returns:
            List of calibration circuit descriptors.
        """
        circuits = []
        for q in target_qubits:
            num_qubits = q + 1
            for prepared_state in ("0", "1"):
                qc = QuantumCircuit(num_qubits, 1)
                if prepared_state == "1":
                    qc.append(
                        GateOperation(
                            "x",
                            targets=[q],
                            operation_type=OperationType.SINGLE_QUBIT_OPERATION.value,
                        )
                    )
                qc.append(Measure(targets=[q]))
                circuits.append({
                    "qubit": q,
                    "prepared_state": prepared_state,
                    "circuit": qc,
                    "shots": self._calibration_shots,
                })
        return circuits

    def plan_calibration(
        self,
        measured_phy: list[int],
        num_qubits: int,
        chip_name: str | None = None,
    ) -> dict[str, Any]:
        r"""Decide which physical qubits need confusion-matrix calibration.

        Consults the on-disk cache first; only qubits without a fresh
        cached matrix are scheduled for re-calibration. The calibration
        circuits mirror the workload circuit's structure exactly — same
        register width, the SAME measured physical qubits measured in the
        same order — so the returned counts' bit order is unambiguous and
        each qubit's marginal comes from its own bit position.

        Args:
            measured_phy: Physical qubit indices measured by the workload
                circuit (sorted, physical numbering).
            num_qubits: Register width of the workload circuit (>= max
                of measured_phy + 1).
            chip_name: Chip name for cache scoping.

        Returns:
            Plan dict:
              - "cached": {qubit: 2x2 matrix} fresh from cache.
              - "missing": physical qubits to re-calibrate.
              - "circuits": list of calibration circuit descriptors,
                one all-\|0> and one all-\|1> preparation over the missing
                qubits (empty when everything is cached).
              - "bit_pos": {qubit: bit index} of each missing qubit in
                the calibration circuits' returned bitstrings.
        """
        cached, missing = self.load_cached_calibration(
            list(measured_phy), chip_name
        )
        circuits: list[dict[str, Any]] = []
        bit_pos: dict[int, int] = {}
        if missing:
            for prepared_state in ("0", "1"):
                qc = QuantumCircuit(num_qubits, num_qubits)
                if prepared_state == "1":
                    for q in missing:
                        qc.append(
                            GateOperation(
                                "x",
                                targets=[q],
                                operation_type=(
                                    OperationType.SINGLE_QUBIT_OPERATION.value
                                ),
                            )
                        )
                for q in missing:
                    qc.append(Measure(targets=[q]))
                circuits.append({
                    "prepared_state": prepared_state,
                    "circuit": qc,
                    "qubits": list(missing),
                    "shots": self._calibration_shots,
                })
            # Measure order == sorted(missing); quafu returns the
            # little-endian bitstring flipped to big-endian, so bit
            # index i corresponds to measured_phy[i].
            bit_pos = {q: i for i, q in enumerate(missing)}
        return {
            "cached": cached,
            "missing": missing,
            "circuits": circuits,
            "bit_pos": bit_pos,
        }

    @staticmethod
    def extract_calibration_marginals(
        counts_by_state: dict[str, dict[str, int]],
        missing_qubits: list[int],
        bit_pos: dict[int, int],
    ) -> dict[int, dict[str, dict[str, int]]]:
        r"""Extract per-qubit marginals from calibration counts.

        Args:
            counts_by_state: {"0"|"1": counts} — measured counts of the
                all-\|0> / all-\|1> calibration circuits, big-endian
                (the i-th measured qubit is the i-th char from the left).
            missing_qubits: Physical qubits the circuits calibrated.
            bit_pos: {qubit: bit index} — the index of the qubit in the
                circuits' measure order (0 = first measured).

        Returns:
            {qubit: {"0": {"0": n, "1": m}, "1": {...}}} — per qubit the
            marginal single-qubit counts for each prepared state, ready
            for ``process_calibration_results``.
        """
        cal_res: dict[int, dict[str, dict[str, int]]] = {}
        for phys_q in missing_qubits:
            pos = bit_pos.get(phys_q)
            if pos is None:
                continue
            per_q = {}
            for prepared_state, counts in counts_by_state.items():
                single = {"0": 0, "1": 0}
                for bs, cnt in (counts or {}).items():
                    # Collected counts are big-endian over the measure
                    # order: char i from the left = the i-th measured
                    # qubit (the little-endian platform string is
                    # flipped once, at collection).
                    ch = bs[pos] if pos < len(bs) else "0"
                    single[ch] = single.get(ch, 0) + cnt
                per_q[prepared_state] = single
            cal_res[phys_q] = per_q
        return cal_res

    def load_cached_calibration(
        self, target_qubits: list[int], chip_name: str | None
    ) -> tuple[dict[int, np.ndarray], list[int]]:
        """Return fresh cached confusion matrices and the missing qubits.

        Args:
            target_qubits: Physical qubit indices to look up.
            chip_name: Chip name for cache scoping.

        Returns:
            (cached, missing) where ``cached`` maps qubit -> 2x2 array
            for entries still within TTL, and ``missing`` lists the
            qubits that are stale or absent and need re-calibration.
            Returns ``({}, list(target_qubits))`` when caching is
            disabled.
        """
        if not self._cache_dir:
            return {}, list(target_qubits)
        from wy_qcos.qem.calibration_cache import (
            cache_file,
            cache_is_fresh,
            load_timestamped_payload,
        )
        from datetime import datetime, timezone

        path = cache_file(Path(self._cache_dir), chip_name=chip_name)
        timestamps, per_qubit = load_timestamped_payload(
            path, payload_key="per_qubit_confusion"
        )
        now = datetime.now(timezone.utc)
        cached: dict[int, np.ndarray] = {}
        missing: list[int] = []
        for q in target_qubits:
            ts_str = timestamps.get(str(q))
            mat = per_qubit.get(str(q))
            if (
                ts_str is not None
                and mat is not None
                and cache_is_fresh(
                    ts_str, now=now, ttl_seconds=self._cache_ttl
                )
            ):
                cached[q] = np.asarray(mat, dtype=float)
            else:
                missing.append(q)
        return cached, missing

    def save_calibration_cache(
        self,
        per_qubit_confusion: dict[int, np.ndarray],
        chip_name: str | None,
    ) -> None:
        """Persist per-qubit confusion matrices to the disk cache.

        Merges with existing cache entries (other qubits untouched).
        No-op when caching is disabled.
        """
        if not self._cache_dir:
            return
        from wy_qcos.qem.calibration_cache import (
            cache_file,
            load_timestamped_payload,
            save_timestamped_payload,
        )
        from datetime import datetime, timezone

        path = cache_file(Path(self._cache_dir), chip_name=chip_name)
        timestamps, per_qubit = load_timestamped_payload(
            path, payload_key="per_qubit_confusion"
        )
        now = datetime.now(timezone.utc).isoformat()
        for q, mat in per_qubit_confusion.items():
            timestamps[str(q)] = now
            per_qubit[str(q)] = np.asarray(mat, dtype=float).tolist()
        save_timestamped_payload(
            path,
            payload_key="per_qubit_confusion",
            timestamps=timestamps,
            payload=per_qubit,
        )

    def process_calibration_results(
        self,
        calibration_results: dict[int, dict[str, dict[str, int]]],
        target_qubits: list[int],
    ) -> dict[str, Any]:
        """Process calibration measurement results into confusion matrices.

        Args:
            calibration_results: {qubit: {"0": counts_0, "1": counts_1}}
            target_qubits: Qubit indices that were calibrated.

        Returns:
            Calibration data with per-qubit confusion matrices.
        """
        per_qubit_confusion: dict[int, np.ndarray] = {}
        for q in target_qubits:
            if q in calibration_results:
                counts_0 = calibration_results[q].get("0", {})
                counts_1 = calibration_results[q].get("1", {})
                per_qubit_confusion[q] = build_confusion_matrix_from_counts(
                    [counts_0, counts_1], num_qubits=1
                )
        self._calibration_data = {
            "per_qubit_confusion": per_qubit_confusion,
            "target_qubits": target_qubits,
        }
        return self._calibration_data

    def postprocess(
        self,
        results: dict[str, dict[str, int]],
        calibration: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Apply readout mitigation to measurement results.

        Args:
            results: Dict mapping variant label to counts.
            calibration: Calibration data with per_qubit_confusion.
            **kwargs: Must include "num_qubits" and optionally "target_qubits".

        Returns:
            Mitigated results with metadata.
        """
        calib = calibration or self._calibration_data
        if calib is None:
            logger.warning("No calibration data available, skipping REM")
            return {
                "results": results,
                "metadata": {"technique": "readout", "applied": False},
            }

        per_qubit_cm = calib.get("per_qubit_confusion", {})
        if not per_qubit_cm:
            return {
                "results": results,
                "metadata": {"technique": "readout", "applied": False},
            }

        num_qubits = kwargs.get("num_qubits")
        target_qubits = kwargs.get("target_qubits", calib.get("target_qubits"))

        mitigated_results = {}
        metadata_list = []

        for label, counts in results.items():
            if num_qubits is None:
                sample_key = next(iter(counts))
                num_qubits = len(sample_key)

            if target_qubits is None:
                target_qubits = list(range(num_qubits))

            if num_qubits <= MAX_GLOBAL_MATRIX_QUBITS:
                probs = counts_to_probabilities(counts, num_qubits)
                active_qubits = [q for q in target_qubits if q in per_qubit_cm]
                if not active_qubits:
                    mitigated_results[label] = counts
                    metadata_list.append({"label": label, "applied": False})
                    continue
                local_cm = build_local_confusion_matrix(
                    per_qubit_cm, active_qubits
                )
                cond = np.linalg.cond(local_cm)
                if cond > 1e6:
                    logger.warning(
                        "Confusion matrix condition number %.2e is too high "
                        "for qubits %s, skipping REM",
                        cond,
                        active_qubits,
                    )
                    mitigated_results[label] = counts
                    metadata_list.append({
                        "label": label,
                        "applied": False,
                        "warning": "singular_confusion_matrix",
                    })
                    continue

                mitigated_probs = mitigate_readout(probs, local_cm)
                total_counts = sum(counts.values())
                max_correction = float(np.max(np.abs(mitigated_probs - probs)))

                # Safety guard: if the pseudo-inverse moved any
                # probability by more than the threshold, the correction is
                # amplifying noise rather than removing it -- fall back to
                # the raw counts for this circuit.
                if (
                    self._max_correction_threshold > 0
                    and max_correction > self._max_correction_threshold
                ):
                    logger.warning(
                        "REM correction too large (max_correction=%.4f > "
                        "threshold=%.4f) for qubits %s, falling back to "
                        "raw counts",
                        max_correction,
                        self._max_correction_threshold,
                        active_qubits,
                    )
                    mitigated_results[label] = counts
                    metadata_list.append({
                        "label": label,
                        "applied": False,
                        "warning": "correction_too_large",
                        "max_correction": max_correction,
                        "condition_number": float(cond),
                    })
                    continue

                mitigated_counts = {}
                for idx, p in enumerate(mitigated_probs):
                    bitstring = format(idx, f"0{num_qubits}b")
                    c = round(p * total_counts)
                    if c > 0:
                        mitigated_counts[bitstring] = c

                mitigated_results[label] = mitigated_counts
                metadata_list.append({
                    "label": label,
                    "applied": True,
                    "max_correction": max_correction,
                    "condition_number": float(cond),
                })
            else:
                mitigated_results[label] = counts
                metadata_list.append({
                    "label": label,
                    "applied": False,
                    "reason": "too_many_qubits_for_global_matrix",
                })

        return {
            "results": mitigated_results,
            "metadata": {
                "technique": "readout",
                "variants": metadata_list,
                "calibration_qubits": list(per_qubit_cm.keys()),
            },
        }
