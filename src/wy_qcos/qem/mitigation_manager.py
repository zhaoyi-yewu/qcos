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

"""Mitigation manager: orchestrates the full error mitigation pipeline."""

from __future__ import annotations

import logging
from typing import Any

from schema import Optional

from wy_qcos.common.cmss.quantum_circuit import QuantumCircuit
from wy_qcos.qem.mitigation_base import MitigationBase
from wy_qcos.qem.mitigation_factory import MitigationFactory
from wy_qcos.qem.readout_mitigation import ReadoutMitigation
from wy_qcos.qem.zne_mitigation import ZNEMitigation
from wy_qcos.qem.dd_mitigation import DDMitigation

logger = logging.getLogger(__name__)


class MitigationManager:
    """Orchestrates the full error mitigation pipeline.

    Manages mitigation technique instances, validates device
    compatibility, transforms circuits, and post-processes results
    in the correct order.

    Pipeline order:
        1. DD (circuit transformation, before execution)
        2. ZNE (circuit variant generation, before execution)
        3. Hardware execution (original + variants + calibration)
        4. REM (result correction)
        5. ZNE (extrapolation)
        6. Clifford (observable correction)
    """

    # Legacy alias -> canonical technique name. Older configs (and the
    # EM E2E test script) key readout mitigation as "rem"; the factory
    # only registers the canonical "readout".
    TECHNIQUE_ALIASES = {"rem": "readout"}

    @classmethod
    def build_qem_options_schema(cls) -> dict[str, Any]:
        """Build the strict validation schema for job ``qem_options``.

        Top-level keys are the factory's registered technique names
        plus the legacy aliases (each optional, unknown names are
        rejected); each technique's value is validated against its
        declarative ``qem_options_schema``. The job-submission route
        validates ``qem_options`` against this so invalid technique
        names or fields are rejected at submission time (HTTP 400)
        instead of being silently skipped at execution time.

        Returns:
            A schema-lib dict schema for ``qem_options``.
        """
        factory = MitigationFactory()
        available = factory.list_available()
        merged: dict[Any, Any] = {}
        for name in available:
            merged[Optional(name)] = factory.create(
                name
            ).get_qem_options_schema()
        for alias, canonical in cls.TECHNIQUE_ALIASES.items():
            if canonical in available:
                merged[Optional(alias)] = merged[Optional(canonical)]
        return merged

    def __init__(self) -> None:
        self._factory = MitigationFactory()
        self._techniques: dict[str, MitigationBase] = {}
        self._calibration_data: dict[str, Any] = {}

    def configure(self, qem_config: dict[str, Any]) -> None:
        """Configure mitigation techniques from user request.

        Args:
            qem_config: The "qem" field from
                the job submission request.
        """
        self._techniques.clear()

        for name, config in qem_config.items():
            if not isinstance(config, dict):
                continue
            if not config.get("enabled", False):
                continue
            canonical = self.TECHNIQUE_ALIASES.get(name, name)
            try:
                technique = self._factory.create(
                    canonical,
                    **{k: v for k, v in config.items() if k != "enabled"},
                )
                technique.set_config(config)
                self._techniques[canonical] = technique
                logger.info("Enabled mitigation: %s", canonical)
            except (ValueError, TypeError) as exc:
                logger.warning(
                    "Failed to create mitigation '%s': %s", name, exc
                )

    def validate_device(
        self, device_config: dict[str, Any]
    ) -> tuple[bool, str | None]:
        """Validate all enabled techniques against device capabilities.

        Args:
            device_config: Device configuration dictionary.

        Returns:
            (is_valid, error_messages) tuple.
        """
        errors: list[str] = []
        for name, technique in self._techniques.items():
            valid, msg = technique.validate_device(device_config)
            if not valid:
                errors.append(f"{name}: {msg}")

        if errors:
            return (False, "; ".join(errors))
        return (True, None)

    def has_enabled(self) -> bool:
        """Whether any mitigation technique is enabled."""
        return len(self._techniques) > 0

    def get_technique(self, name: str) -> MitigationBase | None:
        """Get a specific technique by name."""
        canonical = self.TECHNIQUE_ALIASES.get(name, name)
        return self._techniques.get(canonical)

    def get_enabled_names(self) -> list[str]:
        """Get names of all enabled techniques."""
        return list(self._techniques.keys())

    def needs_calibration(self) -> list[str]:
        """Get names of techniques that need calibration."""
        return [
            name
            for name, tech in self._techniques.items()
            if tech.needs_calibration()
        ]

    def get_calibration_circuits(
        self,
        circuit: QuantumCircuit,
        target_qubits: list[int] | None = None,
    ) -> dict[str, list[dict[str, Any]]]:
        """Generate calibration circuits for all techniques that need them.

        Args:
            circuit: The quantum circuit.
            target_qubits: Qubit indices for calibration.

        Returns:
            Dict mapping technique name to list of calibration circuits.
        """
        all_circuits: dict[str, list[dict[str, Any]]] = {}

        rem = self._techniques.get("readout")
        if rem and isinstance(rem, ReadoutMitigation):
            qubits = target_qubits or list(range(circuit.num_qubits))
            all_circuits["readout"] = rem.build_calibration_circuits(qubits)

        return all_circuits

    def store_calibration_data(
        self, technique_name: str, data: dict[str, Any]
    ) -> None:
        """Store calibration results for a technique.

        Args:
            technique_name: Technique identifier.
            data: Calibration data.
        """
        self._calibration_data[technique_name] = data

    def plan_readout_calibration(
        self,
        measured_phy: list[int],
        num_qubits: int,
        chip_name: str | None = None,
    ) -> dict[str, Any] | None:
        """Confirm which physical qubits have confusion matrices.

        Given the transpiled circuit's measured PHYSICAL qubits, consults
        the REM cache and returns a calibration plan: fresh matrices from
        cache, the qubits still missing, and calibration circuits to run
        for those. Callers submit the circuits to hardware, then feed the
        counts back via ``complete_readout_calibration``.

        Args:
            measured_phy: Physical qubit indices measured by the
                transpiled circuit (sorted physical numbering).
            num_qubits: Register width of the transpiled circuit.
            chip_name: Chip name for cache scoping.

        Returns:
            Plan dict (see ``ReadoutMitigation.plan_calibration``), or
            None when REM is not enabled.
        """
        rem = self._techniques.get("readout") or self._techniques.get("rem")
        if not (rem and isinstance(rem, ReadoutMitigation) and rem.enabled):
            return None
        return rem.plan_calibration(measured_phy, num_qubits, chip_name)

    def complete_readout_calibration(
        self,
        plan: dict[str, Any],
        counts_by_state: dict[str, dict[str, int]],
        measured_phy: list[int],
        chip_name: str | None = None,
    ) -> dict[str, Any]:
        """Turn calibration counts into matrices and store them.

        Extracts per-qubit marginals from the plan's calibration counts,
        builds confusion matrices, merges fresh matrices with the plan's
        cached ones, persists them to the cache, and stores the combined
        calibration data for ``postprocess_results``.

        Args:
            plan: A previously returned ``plan_readout_calibration``
                plan dict.
            counts_by_state: {"0"|"1": counts} measured counts of the
                calibration circuits keyed by prepared state (may be
                empty when the plan was fully cached).
            measured_phy: Physical qubit indices to store matrices for.
            chip_name: Chip name for cache scoping.

        Returns:
            The stored calibration data dict.
        """
        rem = self._techniques.get("readout") or self._techniques.get("rem")
        if not (rem and isinstance(rem, ReadoutMitigation)):
            return {}
        missing = plan.get("missing", [])
        cal_res = rem.extract_calibration_marginals(
            counts_by_state, missing, plan.get("bit_pos", {})
        )
        per_qubit_cm = dict(plan.get("cached", {}))
        if cal_res:
            fresh = rem.process_calibration_results(cal_res, missing).get(
                "per_qubit_confusion", {}
            )
            per_qubit_cm.update(fresh)
            if getattr(rem, "save_calibration_cache", None):
                rem.save_calibration_cache(fresh, chip_name)
        cal_data = {
            "per_qubit_confusion": per_qubit_cm,
            "target_qubits": list(measured_phy),
        }
        self._calibration_data["readout"] = cal_data
        return cal_data

    def plan_chip_calibration(
        self,
        measured_sets: list[list[int]],
        num_qubits: list[int],
        chip_name: str | None = None,
    ) -> list[dict[str, Any]]:
        """Plan calibration for several qubit sets at once.

        One plan per DISTINCT (measured set, register width): sets are
        deduplicated exactly, never unioned. Calibration circuits mirror
        the workload circuit's register width and measure order, so the
        returned counts' bit order is unambiguous. Designed for a
        submit-everything-then-collect flow: the caller submits the
        returned circuits once per chip BEFORE the workload, feeds the
        counts back via ``complete_readout_calibration``, and every
        workload ``plan_readout_calibration`` afterwards hits the cache.

        Args:
            measured_sets: Per-circuit measured physical qubit index
                lists (sorted, physical numbering).
            num_qubits: Per-circuit register width, parallel to
                ``measured_sets``.
            chip_name: Chip name for cache scoping.

        Returns:
            List of plan dicts, one per distinct (set, width) that still
            has missing qubits (each plan's ``circuits`` is non-empty).
            Fully cached (set, width) pairs yield no entry.
        """
        rem = self._techniques.get("readout") or self._techniques.get("rem")
        if not (rem and isinstance(rem, ReadoutMitigation) and rem.enabled):
            return []

        plans: list[dict[str, Any]] = []
        seen: set[tuple[tuple[int, ...], int]] = set()
        for measured_phy, nq in zip(measured_sets, num_qubits):
            key = (tuple(measured_phy), nq)
            if key in seen:
                continue
            seen.add(key)
            plan = rem.plan_calibration(list(measured_phy), nq, chip_name)
            if plan.get("circuits"):
                plans.append(plan)
        return plans

    def transform_circuit(
        self, circuit: QuantumCircuit
    ) -> list[dict[str, Any]]:
        """Apply circuit-level transformations (DD, ZNE).

        Execution order: DD first, then ZNE on the DD-modified circuit.

        Args:
            circuit: The transpiled quantum circuit.

        Returns:
            List of circuit variants to execute.
        """
        current_variants: list[dict[str, Any]] = [
            {"label": "original", "circuit": circuit, "scale_factor": 1}
        ]

        dd = self._techniques.get("dd")
        if dd and isinstance(dd, DDMitigation) and dd.enabled:
            applied_variants: list[dict[str, Any]] = []
            for variant in current_variants:
                dd_variants = dd.transform_circuit(variant["circuit"])
                for dv in dd_variants:
                    dd_meta = dv.get("dd_metadata", {})
                    # When DD actually inserted pulses, keep the unmodified
                    # circuit as a separate "dd_raw" baseline variant so
                    # callers can compare DD vs raw. DD that was a no-op
                    # (no idle windows) collapses to a single "original"
                    # variant identical to the input. The "dd_raw" label is
                    # chosen so ZNE's _parse_scale skips it (returns None),
                    # keeping the raw baseline out of noise extrapolation.
                    if dd_meta.get("dd_applied"):
                        applied_variants.append({
                            "label": "dd_raw",
                            "circuit": variant["circuit"],
                            "scale_factor": variant.get("scale_factor", 1),
                            "dd_raw": True,
                        })
                        dv["label"] = "dd_applied"
                    else:
                        dv["label"] = variant["label"]
                    dv["scale_factor"] = variant.get("scale_factor", 1)
                    if dd_meta:
                        dv.setdefault("dd_metadata", dd_meta)
                    applied_variants.append(dv)
            current_variants = applied_variants

        zne = self._techniques.get("zne")
        if zne and isinstance(zne, ZNEMitigation) and zne.enabled:
            expanded: list[dict[str, Any]] = []
            for variant in current_variants:
                # The DD raw baseline is a reference circuit (no DD, no
                # folding); ZNE must not fold it or its label would clash
                # with the DD-applied circuit's scale-1 variant.
                if variant.get("dd_raw"):
                    expanded.append(variant)
                    continue
                zne_variants = zne.transform_circuit(variant["circuit"])
                # Preserve the technique's native ``zne_s<achieved>`` labels.
                # Flattening them to "scaled" collides scale-2 and scale-3
                # under one pool key, starving the extrapolation of points.
                expanded.extend(zne_variants)
            current_variants = expanded

        return current_variants

    def postprocess_results(
        self,
        variant_results: dict[str, dict[str, int]],
        num_qubits: int,
        target_qubits: list[int] | None = None,
    ) -> dict[str, Any]:
        """Apply result-level post-processing in cascade order.

        Order: DD (result passthrough) -> REM -> ZNE.

        Args:
            variant_results: {label: counts} from hardware execution.
            num_qubits: Number of qubits.
            target_qubits: Physical qubit indices.

        Returns:
            Final mitigated results with full metadata.
        """
        current_results = dict(variant_results)
        pipeline_metadata: dict[str, Any] = {
            "techniques_applied": [],
            "raw_results": dict(variant_results),
            "pipeline_steps": [],
        }

        dd = self._techniques.get("dd")
        if dd and isinstance(dd, DDMitigation) and dd.enabled:
            dd_output = dd.postprocess(current_results)
            current_results = dd_output.get("results", current_results)
            pipeline_metadata["techniques_applied"].append("dd")
            pipeline_metadata["pipeline_steps"].append({
                "technique": "dd",
                "metadata": dd_output.get("metadata"),
            })

        rem = self._techniques.get("readout")
        if rem and isinstance(rem, ReadoutMitigation) and rem.enabled:
            calib = self._calibration_data.get("readout")
            rem_output = rem.postprocess(
                current_results,
                calibration=calib,
                num_qubits=num_qubits,
                target_qubits=target_qubits,
            )
            current_results = rem_output.get("results", current_results)
            pipeline_metadata["techniques_applied"].append("readout")
            pipeline_metadata["pipeline_steps"].append({
                "technique": "readout",
                "metadata": rem_output.get("metadata"),
            })

        zne = self._techniques.get("zne")
        if zne and isinstance(zne, ZNEMitigation) and zne.enabled:
            zne_output = zne.postprocess(
                current_results, num_qubits=num_qubits
            )
            extrapolated = zne_output.get("results", {}).get("extrapolated")
            if extrapolated is not None:
                current_results = {"extrapolated": extrapolated}
            pipeline_metadata["techniques_applied"].append("zne")
            pipeline_metadata["pipeline_steps"].append({
                "technique": "zne",
                "metadata": zne_output.get("metadata"),
            })

        return {
            "results": current_results,
            "mitigation_metadata": pipeline_metadata,
        }
