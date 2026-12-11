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

import numpy as np

from wy_qcos.common.cmss.quantum_circuit import QuantumCircuit
from wy_qcos.common.cmss.gate_operation import GateOperation
from wy_qcos.common.cmss.base_operation import OperationType
from wy_qcos.qem.mitigation_manager import MitigationManager


def make_test_circuit() -> QuantumCircuit:
    """Create a simple test circuit."""
    qc = QuantumCircuit(2)
    qc.append(
        GateOperation(
            "h",
            targets=[0],
            operation_type=OperationType.SINGLE_QUBIT_OPERATION.value,
        )
    )
    qc.append(
        GateOperation(
            "cz",
            targets=[0, 1],
            operation_type=OperationType.DOUBLE_QUBIT_OPERATION.value,
        )
    )
    return qc


class TestMitigationManagerConfigure:
    """Test MitigationManager configuration."""

    def test_configure_readout(self):
        mgr = MitigationManager()
        mgr.configure({
            "readout": {"enabled": True, "calibration_shots": 4096}
        })
        assert mgr.has_enabled()
        assert "readout" in mgr.get_enabled_names()

    def test_configure_multiple(self):
        mgr = MitigationManager()
        mgr.configure({
            "readout": {"enabled": True},
            "zne": {"enabled": True},
            "dd": {"enabled": False},
        })
        assert len(mgr.get_enabled_names()) == 2
        assert "readout" in mgr.get_enabled_names()
        assert "zne" in mgr.get_enabled_names()
        assert "dd" not in mgr.get_enabled_names()

    def test_configure_none_enabled(self):
        mgr = MitigationManager()
        mgr.configure({
            "readout": {"enabled": False},
            "zne": {"enabled": False},
        })
        assert not mgr.has_enabled()

    def test_configure_empty(self):
        mgr = MitigationManager()
        mgr.configure({})
        assert not mgr.has_enabled()


class TestMitigationManagerValidation:
    """Test device validation."""

    def test_validate_readout(self):
        mgr = MitigationManager()
        mgr.configure({"readout": {"enabled": True}})
        valid, msg = mgr.validate_device({})
        assert valid is True

    def test_validate_zne_without_cz(self):
        mgr = MitigationManager()
        mgr.configure({"zne": {"enabled": True}})
        valid, msg = mgr.validate_device({"basis_gates": ["u3", "cx"]})
        assert valid is False
        assert "CZ" in msg

    def test_validate_zne_with_cz(self):
        mgr = MitigationManager()
        mgr.configure({"zne": {"enabled": True}})
        valid, msg = mgr.validate_device({"basis_gates": ["u3", "cz"]})
        assert valid is True


class TestMitigationManagerCalibration:
    """Test calibration management."""

    def test_needs_calibration(self):
        mgr = MitigationManager()
        mgr.configure({"readout": {"enabled": True}})
        assert "readout" in mgr.needs_calibration()

    def test_no_calibration_needed(self):
        mgr = MitigationManager()
        mgr.configure({"zne": {"enabled": True}})
        assert "zne" not in mgr.needs_calibration()

    def test_get_calibration_circuits(self):
        mgr = MitigationManager()
        mgr.configure({"readout": {"enabled": True}})
        qc = make_test_circuit()
        circuits = mgr.get_calibration_circuits(qc, [0, 1])
        assert "readout" in circuits
        assert len(circuits["readout"]) == 4

    def test_store_calibration_data(self):
        mgr = MitigationManager()
        mgr.store_calibration_data("readout", {"test": True})
        assert "readout" in mgr._calibration_data


class TestMitigationManagerPlanCalibration:
    """Test module-driven REM calibration orchestration."""

    def test_plan_requires_rem_enabled(self):
        mgr = MitigationManager()
        mgr.configure({"zne": {"enabled": True}})
        assert mgr.plan_readout_calibration([0], 2, "Dongling") is None

    def test_plan_chip_requires_rem_enabled(self):
        mgr = MitigationManager()
        mgr.configure({"zne": {"enabled": True}})
        assert mgr.plan_chip_calibration([[0], [1]], [2, 2], "D") == []

    def test_plan_chip_dedupes_identical_sets(self, tmp_path):
        mgr = MitigationManager()
        mgr.configure({
            "rem": {
                "enabled": True,
                "cache_dir": str(tmp_path),
                "cache_ttl": 43200,
            },
        })
        # Three circuits, two distinct (set, width) pairs; one is a
        # duplicate and one shares qubits but differs in width.
        plans = mgr.plan_chip_calibration(
            [[1, 7], [1, 7], [1, 7, 8]], [8, 8, 9], "Dongling"
        )
        assert len(plans) == 2
        missing = sorted(tuple(p["missing"]) for p in plans)
        assert missing == [(1, 7), (1, 7, 8)]
        for plan in plans:
            assert len(plan["circuits"]) == 2

    def test_plan_chip_skips_fully_cached_sets(self, tmp_path):
        import numpy as np

        mgr = MitigationManager()
        mgr.configure({
            "rem": {
                "enabled": True,
                "cache_dir": str(tmp_path),
                "cache_ttl": 43200,
            },
        })
        cm = {q: np.array([[0.9, 0.1], [0.1, 0.9]]) for q in (1, 7)}
        mgr.get_technique("rem").save_calibration_cache(cm, "Dongling")
        plans = mgr.plan_chip_calibration([[1, 7], [0, 2]], [8, 8], "Dongling")
        # [1, 7] fully cached; [0, 2] still needs calibration.
        assert len(plans) == 1
        assert plans[0]["missing"] == [0, 2]

    def test_plan_chip_no_never_unions_sets(self, tmp_path):
        # Overlapping sets must NOT be merged into one union circuit:
        # calibration circuits mirror each set's own structure.
        mgr = MitigationManager()
        mgr.configure({
            "rem": {
                "enabled": True,
                "cache_dir": str(tmp_path),
                "cache_ttl": 43200,
            },
        })
        plans = mgr.plan_chip_calibration([[1, 7], [7, 8]], [8, 8], "Dongling")
        assert len(plans) == 2
        for plan in plans:
            # Each circuit group only measures its own set (one circuit
            # per prepared state, hence the dedup), never the union.
            measured = sorted({
                q
                for c in plan["circuits"]
                for op in c["circuit"].get_operations()
                if op.name == "measure"
                for q in op.targets
            })
            assert measured == sorted(plan["missing"])

    def test_plan_delegates_to_rem_cache(self, tmp_path):
        mgr = MitigationManager()
        mgr.configure({
            "rem": {
                "enabled": True,
                "cache_dir": str(tmp_path),
                "cache_ttl": 43200,
            },
        })
        plan = mgr.plan_readout_calibration([1, 7], 8, "Dongling")
        assert plan is not None
        assert plan["missing"] == [1, 7]
        assert len(plan["circuits"]) == 2

    def test_complete_merges_and_stores(self, tmp_path):
        import numpy as np

        mgr = MitigationManager()
        mgr.configure({
            "rem": {
                "enabled": True,
                "cache_dir": str(tmp_path),
                "cache_ttl": 43200,
            },
        })
        plan = mgr.plan_readout_calibration([1, 7], 8, "Dongling")
        # Calibration counts for the two mirrored circuits: prep0 / prep1.
        # Counts are big-endian: char 0 (left) = bit_pos 0 = qubit 1,
        # char 1 = qubit 7. Column 0 of the confusion matrix is the
        # measured distribution when |0> was prepared.
        counts_by_state = {
            "0": {"00": 950, "01": 30, "10": 20, "11": 24},
            "1": {"11": 900, "01": 60, "10": 40, "00": 24},
        }
        cal_data = mgr.complete_readout_calibration(
            plan, counts_by_state, [1, 7], "Dongling"
        )
        pcm = cal_data["per_qubit_confusion"]
        assert sorted(pcm.keys()) == [1, 7]
        # qubit 1 (bit 0 of prep0): zeros 950+30=980, ones 20+24=44
        np.testing.assert_allclose(pcm[1][:, 0], [980 / 1024, 44 / 1024])
        # qubit 7 (bit 1 of prep0): zeros 950+20=970, ones 30+24=54
        np.testing.assert_allclose(pcm[7][:, 0], [970 / 1024, 54 / 1024])
        # qubit 1 (bit 0 of prep1): zeros 60+24=84, ones 900+40=940
        np.testing.assert_allclose(pcm[1][:, 1], [84 / 1024, 940 / 1024])
        assert cal_data["target_qubits"] == [1, 7]
        # Stored for postprocess_results.
        assert mgr._calibration_data["readout"] is cal_data
        # Persisted to the cache: a fresh plan is now fully cached.
        plan2 = mgr.plan_readout_calibration([1, 7], 8, "Dongling")
        assert plan2["missing"] == []
        assert plan2["circuits"] == []

    def test_complete_fully_cached_needs_no_counts(self, tmp_path):
        import numpy as np

        mgr = MitigationManager()
        mgr.configure({
            "rem": {
                "enabled": True,
                "cache_dir": str(tmp_path),
                "cache_ttl": 43200,
            },
        })
        cm = {q: np.array([[0.9, 0.1], [0.1, 0.9]]) for q in (1, 7)}
        mgr.get_technique("rem").save_calibration_cache(cm, "Dongling")
        plan = mgr.plan_readout_calibration([1, 7], 8, "Dongling")
        cal_data = mgr.complete_readout_calibration(
            plan, {}, [1, 7], "Dongling"
        )
        assert sorted(cal_data["per_qubit_confusion"].keys()) == [1, 7]


class TestMitigationManagerTransform:
    """Test circuit transformation."""

    def test_transform_no_mitigation(self):
        mgr = MitigationManager()
        mgr.configure({})
        qc = make_test_circuit()
        variants = mgr.transform_circuit(qc)
        assert len(variants) == 1

    def test_transform_zne(self):
        mgr = MitigationManager()
        mgr.configure({"zne": {"enabled": True}})
        qc = make_test_circuit()
        variants = mgr.transform_circuit(qc)
        assert len(variants) == 3
        labels = [v["label"] for v in variants]
        # ZNE emits scale-specific ``zne_s<achieved>`` labels so multi-scale
        # variants stay distinct (1 CZ: scale-1 and scale-2 both achieve 1
        # -> zne_s1, scale-3 triples -> zne_s3).
        assert "zne_s1" in labels
        assert "zne_s3" in labels


class TestMitigationManagerPostprocess:
    """Test result post-processing."""

    def test_postprocess_no_mitigation(self):
        mgr = MitigationManager()
        mgr.configure({})
        results = {"original": {"00": 500, "11": 500}}
        output = mgr.postprocess_results(results, num_qubits=2)
        assert output["results"] == results
        assert output["mitigation_metadata"]["techniques_applied"] == []

    def test_postprocess_readout(self):
        mgr = MitigationManager()
        mgr.configure({"readout": {"enabled": True}})
        mgr.store_calibration_data(
            "readout",
            {
                "per_qubit_confusion": {
                    0: np.array([[0.95, 0.05], [0.05, 0.95]]),
                    1: np.array([[0.95, 0.05], [0.05, 0.95]]),
                },
                "target_qubits": [0, 1],
            },
        )
        results = {"original": {"00": 4500, "01": 200, "10": 300, "11": 5000}}
        output = mgr.postprocess_results(
            results, num_qubits=2, target_qubits=[0, 1]
        )
        assert "readout" in output["mitigation_metadata"]["techniques_applied"]

    def test_postprocess_readout_zne(self):
        mgr = MitigationManager()
        mgr.configure({"readout": {"enabled": True}, "zne": {"enabled": True}})
        mgr.store_calibration_data(
            "readout",
            {
                "per_qubit_confusion": {
                    0: np.array([[0.95, 0.05], [0.05, 0.95]]),
                    1: np.array([[0.95, 0.05], [0.05, 0.95]]),
                },
                "target_qubits": [0, 1],
            },
        )
        results = {
            "original": {"00": 4500, "01": 200, "10": 300, "11": 5000},
            "scaled": {"00": 4000, "01": 400, "10": 600, "11": 5000},
        }
        output = mgr.postprocess_results(
            results, num_qubits=2, target_qubits=[0, 1]
        )
        techniques = output["mitigation_metadata"]["techniques_applied"]
        assert "readout" in techniques
        assert "zne" in techniques

    def test_postprocess_preserves_raw_results(self):
        mgr = MitigationManager()
        mgr.configure({"readout": {"enabled": True}})
        mgr.store_calibration_data(
            "readout",
            {
                "per_qubit_confusion": {
                    0: np.array([[0.95, 0.05], [0.05, 0.95]]),
                },
                "target_qubits": [0],
            },
        )
        results = {"original": {"0": 600, "1": 400}}
        output = mgr.postprocess_results(
            results, num_qubits=1, target_qubits=[0]
        )
        assert "raw_results" in output["mitigation_metadata"]
        assert output["mitigation_metadata"]["raw_results"] == results


class TestMitigationManagerConfigureEdges:
    """Cover configure defensive branches."""

    def test_configure_skips_non_dict_config(self):
        mgr = MitigationManager()
        # non-dict value should be skipped, not crash
        mgr.configure({"readout": "not a dict", "zne": {"enabled": True}})
        assert "zne" in mgr.get_enabled_names()
        assert "readout" not in mgr.get_enabled_names()

    def test_configure_invalid_technique_skipped(self):
        mgr = MitigationManager()
        # unknown technique name -> factory raises ValueError -> skipped
        mgr.configure({
            "nonexistent": {"enabled": True},
            "zne": {"enabled": True},
        })
        assert "nonexistent" not in mgr.get_enabled_names()
        assert "zne" in mgr.get_enabled_names()

    def test_configure_replaces_previous_techniques(self):
        mgr = MitigationManager()
        mgr.configure({"zne": {"enabled": True}})
        assert mgr.has_enabled()
        # second configure clears previous
        mgr.configure({})
        assert not mgr.has_enabled()

    def test_get_technique_returns_instance(self):
        mgr = MitigationManager()
        mgr.configure({"zne": {"enabled": True}})
        zne = mgr.get_technique("zne")
        assert zne is not None
        assert zne.name == "zne"

    def test_get_technique_missing_returns_none(self):
        mgr = MitigationManager()
        mgr.configure({"zne": {"enabled": True}})
        assert mgr.get_technique("readout") is None


class TestMitigationManagerTransformDD:
    """Cover the DD transform branch in transform_circuit."""

    def _make_dd_gate_times(self):
        return {"h": 0.5, "cz": 0.2, "x": 0.02, "y": 0.02}

    def test_transform_dd_only(self):
        mgr = MitigationManager()
        mgr.configure({
            "dd": {
                "enabled": True,
                "sequence": "XY4",
                "gate_times": self._make_dd_gate_times(),
            },
        })
        qc = make_test_circuit()
        variants = mgr.transform_circuit(qc)
        # DD inserted pulses -> keep the unmodified circuit as a "dd_raw"
        # baseline plus the DD-applied variant so callers can compare.
        assert len(variants) == 2
        labels = [v["label"] for v in variants]
        assert "dd_raw" in labels
        assert "dd_applied" in labels
        # the dd_applied variant carries dd_metadata
        dd_v = next(v for v in variants if v["label"] == "dd_applied")
        assert "dd_metadata" in dd_v
        assert dd_v["dd_metadata"].get("dd_applied") is True

    def test_transform_dd_then_zne(self):
        mgr = MitigationManager()
        mgr.configure({
            "dd": {
                "enabled": True,
                "sequence": "XY4",
                "gate_times": self._make_dd_gate_times(),
            },
            "zne": {"enabled": True, "scale_factors": [1, 2, 3]},
        })
        qc = make_test_circuit()
        variants = mgr.transform_circuit(qc)
        # DD keeps the raw baseline (dd_raw, not folded) plus the
        # DD-applied circuit expanded into 3 ZNE scale variants.
        assert len(variants) == 4
        labels = [v["label"] for v in variants]
        assert "dd_raw" in labels
        baseline = next(v for v in variants if v["label"] == "dd_raw")
        assert baseline.get("dd_raw") is True
        # the remaining variants are ZNE scale points of the DD circuit
        zne_labels = [v["label"] for v in variants if not v.get("dd_raw")]
        assert "zne_s1" in zne_labels
        assert "zne_s3" in zne_labels

    def test_transform_dd_disabled_skipped(self):
        mgr = MitigationManager()
        mgr.configure({
            "dd": {"enabled": False, "gate_times": self._make_dd_gate_times()},
        })
        qc = make_test_circuit()
        variants = mgr.transform_circuit(qc)
        # DD disabled -> only the original variant
        assert len(variants) == 1
        assert "dd_metadata" not in variants[0]


class TestMitigationManagerPostprocessDD:
    """Cover the DD postprocess branch."""

    def test_postprocess_dd_passthrough(self):
        mgr = MitigationManager()
        mgr.configure({"dd": {"enabled": True, "sequence": "XY4"}})
        results = {"original": {"00": 500, "11": 500}}
        output = mgr.postprocess_results(results, num_qubits=2)
        assert "dd" in output["mitigation_metadata"]["techniques_applied"]
        # DD passthrough -> results unchanged
        assert output["results"] == results

    def test_postprocess_dd_then_readout_then_zne(self):
        mgr = MitigationManager()
        mgr.configure({
            "dd": {"enabled": True, "sequence": "XY4"},
            "readout": {"enabled": True},
            "zne": {"enabled": True},
        })
        mgr.store_calibration_data(
            "readout",
            {
                "per_qubit_confusion": {
                    0: np.array([[0.95, 0.05], [0.05, 0.95]]),
                    1: np.array([[0.95, 0.05], [0.05, 0.95]]),
                },
                "target_qubits": [0, 1],
            },
        )
        results = {
            "original": {"00": 4500, "01": 200, "10": 300, "11": 5000},
            "scaled": {"00": 4000, "01": 400, "10": 600, "11": 5000},
        }
        output = mgr.postprocess_results(
            results, num_qubits=2, target_qubits=[0, 1]
        )
        techniques = output["mitigation_metadata"]["techniques_applied"]
        # all three applied
        assert "dd" in techniques
        assert "readout" in techniques
        assert "zne" in techniques
        # pipeline_steps recorded in order
        steps = [
            s["technique"]
            for s in output["mitigation_metadata"]["pipeline_steps"]
        ]
        assert steps == ["dd", "readout", "zne"]


class TestMitigationManagerGetCalibrationCircuits:
    """Cover get_calibration_circuits default-qubits path."""

    def test_calibration_circuits_default_qubits(self):
        # target_qubits=None -> defaults to range(num_qubits)
        mgr = MitigationManager()
        mgr.configure({"readout": {"enabled": True}})
        qc = make_test_circuit()  # 2 qubits
        circuits = mgr.get_calibration_circuits(qc)  # no target_qubits
        assert "readout" in circuits
        assert len(circuits["readout"]) == 4  # 2 qubits * 2 states

    def test_calibration_circuits_no_readout_skips(self):
        mgr = MitigationManager()
        mgr.configure({"zne": {"enabled": True}})
        qc = make_test_circuit()
        circuits = mgr.get_calibration_circuits(qc, [0, 1])
        # no readout enabled -> no calibration circuits
        assert "readout" not in circuits


class TestBuildQemOptionsSchema:
    """Test the strict qem_options validation schema."""

    def _validate(self, qem_options):
        from wy_qcos.common.library import Library

        return Library.validate_schema(
            qem_options, MitigationManager.build_qem_options_schema()
        )

    def test_accepts_full_valid_options(self):
        ok, _ = self._validate({
            "readout": {"enabled": True, "calibration_shots": 4096},
            "zne": {
                "enabled": True,
                "scale_factors": [1, 2, 3],
                "extrapolation_method": "polynomial",
                "polynomial_degree": 1,
            },
            "dd": {"enabled": False},
        })
        assert ok is True

    def test_accepts_partial_options(self):
        # every technique is optional at the top level
        ok, _ = self._validate({"zne": {"enabled": True}})
        assert ok is True

    def test_accepts_legacy_alias(self):
        # "rem" is the legacy alias of "readout"
        ok, _ = self._validate({"rem": {"enabled": True}})
        assert ok is True

    def test_rejects_unknown_technique(self):
        ok, err = self._validate({"nonexistent": {"enabled": True}})
        assert ok is False

    def test_rejects_unknown_field(self):
        ok, err = self._validate({
            "zne": {"enabled": True, "not_a_field": 1}
        })
        assert ok is False

    def test_rejects_non_dict_value(self):
        ok, err = self._validate({"zne": "enabled"})
        assert ok is False

    def test_rejects_wrong_field_type(self):
        ok, err = self._validate({
            "zne": {"enabled": "yes"}  # bool required
        })
        assert ok is False
