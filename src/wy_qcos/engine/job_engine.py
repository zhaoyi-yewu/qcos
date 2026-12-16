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
import importlib
import json

import numpy as np
import os
import signal
import time
from typing import Any

import redis
from loguru import logger
from prefect import flow, task, pause_flow_run
from prefect.input import RunInput
from prefect.runtime import flow_run

from wy_qcos.common import errors
from wy_qcos.common.constant import Constant
from wy_qcos.common.errors import BaseException
from wy_qcos.common.library import (
    Library,
    _is_allowed_module,
    _is_allowed_class_name,
)
from wy_qcos.engine.common import init_logger
from wy_qcos.engine.result_metrics import (
    PROBABILITY_FIDELITY_METHOD,
    squared_bhattacharyya_coefficient,
)
from wy_qcos.engine.ideal_simulator import (
    IDEAL_SIMULATOR_NAME,
    simulate_qasm_probabilities,
)
from wy_qcos.engine.qubo import (
    subqubo,
    check_matrix,
    check_qubo_matrix_bit_width,
    precision_reduction,
    qubo_matrix_to_ising_matrix,
    ising_matrix_to_qubo_matrix,
    scale_to_integer_matrix,
    get_spins_num,
    process_qubo_solution,
)
from wy_qcos.transpiler.common.transpiler_cfg import trans_cfg_inst
from wy_qcos.transpiler.common.wirecut.cut_wire import (
    generate_all_variant_subcircuits_for_execute,
    reconstruct_probability_distribution_wire_cut,
)
from wy_qcos.transpiler.common.wirecut.result_cache import (
    SubcircuitResultCache,
)
from wy_qcos.qem.mitigation_manager import MitigationManager
from wy_qcos.common.cmss.qasm_converter import QasmConverter
from wy_qcos.db.utils import db_utils
from wy_qcos.db.utils.db_utils import set_redis_client
from wy_qcos.db.database import init_database

_import_module = importlib.import_module  # security issue


class AggregationInput(RunInput):
    is_parent: bool
    sub_jobs: dict | None = None
    sub_results: list[Any] | None = None


class SourceCodeInfo:
    aggregation_type: str
    src_code_list: list[dict] = []
    sub_flow_list: list[str] = []


@task(persist_result=False)
def init_driver(
    driver_class_info, driver_options=None, device=None, job_info=None
):
    """Init driver from driver_class_info.

    Args:
        driver_class_info: driver class info
        driver_options: driver options
        device: device info
        job_info: job info

    Returns:
        driver
    """
    driver_module_name = driver_class_info["module_name"]
    try:
        # security: validate module name against whitelist before import
        if not _is_allowed_module(driver_module_name):
            raise ValueError(
                f"Driver module '{driver_module_name}' is not in the "
                f"allowed import whitelist"
            )
        # load driver module
        logger.info(f"init_driver: loading module {driver_module_name}")
        driver_module = _import_module(driver_module_name)

        # security: validate class name before dynamic attribute access
        driver_class_name = driver_class_info["class_name"]
        if not _is_allowed_class_name(driver_class_name):
            raise ValueError(
                f"Driver class name '{driver_class_name}' is not a "
                f"valid identifier or is a dunder attribute"
            )

        # initialize driver class
        logger.info(f"init_driver: instantiating {driver_class_name}")
        driver_class = getattr(driver_module, driver_class_name)
        driver = driver_class()
        device_configs = device.get("configs", None)

        # update driver options
        if driver_options:
            driver.update_driver_options(driver_options)

        # validate device configs
        logger.info("init_driver: validating driver configs")
        success, err_msg = driver.validate_driver_configs(device_configs)
        # error handling
        if not success:
            logger.error(err_msg)
            return {"driver": driver, "error": err_msg}

        # copy device configs to driver
        driver.set_configs(device_configs)

        # update driver params from configs
        driver.update_driver_params_from_configs()

        # init driver
        logger.info("init_driver: calling driver.init_driver()")
        driver.init_driver()

        if driver_options:
            driver.update_driver_params_from_options()

        if job_info:
            # init job
            job_data = job_info["data"]
            remote_transpiler_configs = None
            if not job_data.get("dry_run", False):
                logger.info("init_driver: calling driver.fetch_configs()")
                remote_transpiler_configs = driver.fetch_configs()
                logger.info("init_driver: fetch_configs completed")

            # copy cfgs to transpiler cfg inst
            static_transpiler_configs = device_configs.get("transpiler", None)
            trans_cfg_inst.set_max_qubits(driver.get_max_qubits())
            trans_cfg_inst.set_tech_type(driver.tech_type)
            trans_cfg_inst.set_driver_name(driver.get_name())

            # config qpu_config/decomposition_rule from config file
            if static_transpiler_configs:
                qpu_configs = static_transpiler_configs.get(
                    "qpu_configs", None
                )
                decomposition_rule = static_transpiler_configs.get(
                    "decomposition_rule", None
                )
                trans_cfg_inst.set_qpu_cfg(qpu_configs)
                trans_cfg_inst.set_decompose_rule(decomposition_rule)

            # config qpu_config/decomposition_rule dynamically
            # override static_transpiler_configs if necessary
            if remote_transpiler_configs:
                qpu_configs = remote_transpiler_configs.get(
                    "qpu_configs", None
                )
                decomposition_rule = remote_transpiler_configs.get(
                    "decomposition_rule", None
                )
                trans_cfg_inst.set_qpu_cfg(qpu_configs)
                trans_cfg_inst.set_decompose_rule(decomposition_rule)

        return {"driver": driver, "error": None}
    except Exception as e:
        return {"driver": None, "error": ValueError(str(e))}


@task(persist_result=False)
def init_transpiler(transpiler_class_info, transpiler_options, driver):
    """Init transpiler instance.

    Args:
        transpiler_class_info: transpiler class info
        transpiler_options: transpiler options
        driver: driver

    Returns:
        transpiler
    """
    transpiler_module_name = transpiler_class_info["module_name"]
    try:
        # security: validate module name against whitelist before import
        if not _is_allowed_module(transpiler_module_name):
            raise ValueError(
                f"Transpiler module '{transpiler_module_name}' is not in "
                f"the allowed import whitelist"
            )
        transpiler_module = _import_module(transpiler_module_name)

        # security: validate class name before dynamic attribute access
        transpiler_class_name = transpiler_class_info["class_name"]
        if not _is_allowed_class_name(transpiler_class_name):
            raise ValueError(
                f"Transpiler class name '{transpiler_class_name}' is not "
                f"a valid identifier or is a dunder attribute"
            )

        transpiler_class = getattr(transpiler_module, transpiler_class_name)
        transpiler = transpiler_class()

        # Fill in default values from driver.transpiler_options_schema
        # for keys missing in transpiler_options. Only Optional markers
        # with a default value are applied; keys without a default are
        # left untouched.
        if transpiler_options is None:
            transpiler_options = {}
        schema_dict = driver.transpiler_options_schema
        schema = Library.convert_schema(schema_dict)
        if schema:
            for key, _validator in schema.items():
                key_name = getattr(key, "schema", key)
                if not isinstance(key_name, str):
                    continue
                if key_name in transpiler_options:
                    continue
                default = getattr(key, "default", None)
                if hasattr(key, "default"):
                    transpiler_options[key_name] = default
        if transpiler_options:
            transpiler.update_transpiler_options(transpiler_options)
        return {"transpiler": transpiler, "error": None}
    except Exception as e:
        return {"transpiler": None, "error": ValueError(str(e))}


@task(persist_result=False)
def task_monitor(monitor_info):
    driver = None
    last_job_progress = 0
    job_id = monitor_info.get("job_id")
    db_engine = monitor_info.get("db_engine")
    flow_run_id = monitor_info.get("flow_run_id")
    agg_sub_job_list = monitor_info.get("agg_sub_job_list")

    # resolve storage backend config from monitor_info so that
    # progress updates are persisted to the correct backend (sql or
    # redis) matching the job's db_config.
    db_config = monitor_info.get("db_config", {})
    results_db_storage = db_config.get(
        "results_db_storage",
        monitor_info.get(
            "results_db_storage",
            Constant.RESULTS_DB_STORAGE_DEFAULT,
        ),
    )
    ttl = db_config.get("ttl")

    if not job_id or not db_engine:
        logger.warning("job_id or db_engine not found in monitor_info")
        return

    while monitor_info["running"]:
        if not driver:
            driver = monitor_info["driver"]
        if driver:
            job_progress = int(
                monitor_info["progress"]
                + int(
                    driver.get_progress() / monitor_info["source_code_count"]
                )
            )
            if last_job_progress != job_progress:
                # update job progress to database
                update_progress(
                    job_id,
                    db_engine,
                    job_progress,
                    results_db_storage=results_db_storage,
                    flow_run_id=flow_run_id,
                    ttl=ttl,
                )
                # update agg sub job progress to database
                if agg_sub_job_list:
                    for sub_job_id in agg_sub_job_list:
                        update_progress(
                            sub_job_id,
                            db_engine,
                            job_progress,
                            results_db_storage=results_db_storage,
                            flow_run_id=flow_run_id,
                            ttl=ttl,
                        )
            last_job_progress = job_progress
        time.sleep(1)
    # update job progress to database
    update_progress(
        job_id,
        db_engine,
        100,
        results_db_storage=results_db_storage,
        flow_run_id=flow_run_id,
        ttl=ttl,
    )
    # update agg sub job progress to database
    if agg_sub_job_list:
        for sub_job_id in agg_sub_job_list:
            update_progress(
                sub_job_id,
                db_engine,
                100,
                results_db_storage=results_db_storage,
                flow_run_id=flow_run_id,
                ttl=ttl,
            )


@task(persist_result=False)
def parse(src_code_dict, transpiler, code_type):
    """Parse task.

    Args:
        src_code_dict: src_code_dict
        transpiler: transpiler
        code_type(str): code type

    Returns:
        parsed results
    """
    try:
        parsed_src_code = transpiler.parse(src_code_dict, code_type)
        logger.info(f"final parsed src code: {parsed_src_code}")
        return {"parsed_src_code": parsed_src_code, "error": None}
    except Exception as e:
        return {"parsed_src_code": None, "error": ValueError(str(e))}


@task(persist_result=False)
def transpile(parsed_gates, driver, transpiler):
    """Transpile task.

    Args:
        parsed_gates: parsed gates
        driver: driver
        transpiler: transpiler

    Returns:
        basis gate list
    """
    final_layout_dict = {}
    num_qubits = -1
    try:
        supp_basis_gates = driver.get_supported_basis_gates()
        transpile_results, mapping_dict, final_layout_dict = (
            transpiler.transpile(parsed_gates, supp_basis_gates)
        )
        num_qubits = transpiler.total_qubits
        logger.info(f"final transpiled_result: {transpile_results}")
        return {
            "transpile_results": transpile_results,
            "mapping_dict": mapping_dict,
            "num_qubits": num_qubits,
            "final_layout_dict": final_layout_dict,
            "error": None,
        }
    except Exception as e:
        return {
            "transpile_results": None,
            "mapping_dict": None,
            "num_qubits": num_qubits,
            "final_layout_dict": final_layout_dict,
            "error": ValueError(str(e)),
        }


def _run_calibration_circuits(driver, transpiler, job_info, cal_circuits):
    """Execute calibration circuits through the driver pipeline.

    Generates QASM from each calibration QuantumCircuit, parses and
    transpiles it, then runs it through the driver to collect counts.

    Args:
        driver: Initialized driver instance.
        transpiler: Initialized transpiler instance.
        job_info: Job info dict.
        cal_circuits: List of calibration circuit descriptors from
            MitigationManager.get_calibration_circuits().

    Returns:
        Dict mapping (qubit, prepared_state) to counts dict.
    """
    job_data = job_info["data"]
    job_id = job_data["job_id"]
    shots = job_data.get("shots", Constant.DEFAULT_SHOTS)
    code_type = job_data.get("code_type", Constant.CODE_TYPE_QASM)

    calibration_results = {}

    for cal_desc in cal_circuits:
        qc = cal_desc["circuit"]
        qubit = cal_desc.get("qubit")
        prepared_state = cal_desc.get("prepared_state")
        cal_shots = cal_desc.get("shots", shots)

        try:
            converter = QasmConverter(qc)
            qasm_str = converter.to_qasm2()
        except Exception as exc:
            logger.warning(
                "Failed to convert calibration circuit (qubit={}, state={}) "
                "to QASM: {}",
                qubit,
                prepared_state,
                exc,
            )
            continue

        cal_src_dict = {f"{job_id}-cal-{qubit}-{prepared_state}": qasm_str}
        try:
            parse_result, _ = flow_parse(cal_src_dict, transpiler, code_type)
            if "error" in parse_result and parse_result["error"]:
                logger.warning(
                    "Calibration parse failed (qubit={}, state={}): {}",
                    qubit,
                    prepared_state,
                    parse_result["error"],
                )
                continue

            transpile_result, _ = flow_transpile(
                parse_result["parsed_src_code"], transpiler, driver
            )
            if "error" in transpile_result and transpile_result["error"]:
                logger.warning(
                    "Calibration transpile failed (qubit={}, state={}): {}",
                    qubit,
                    prepared_state,
                    transpile_result["error"],
                )
                continue

            cal_data = {
                "index": f"cal_{qubit}_{prepared_state}",
                "source_code": qasm_str,
                "transpile_results": transpile_result.get("transpile_results"),
            }

            driver.run(
                job_id,
                qc.num_qubits,
                cal_data,
                data_type=driver.get_default_data_type(),
                shots=cal_shots,
            )

            cal_counts = driver.get_results(job_id, cal_data["index"])
            if cal_counts:
                if qubit not in calibration_results:
                    calibration_results[qubit] = {}
                calibration_results[qubit][prepared_state] = cal_counts

        except Exception as exc:
            logger.warning(
                "Calibration circuit execution failed "
                "(qubit={}, state={}): {}",
                qubit,
                prepared_state,
                exc,
            )

    return calibration_results


def _run_mitigation_variants(
    mitigation_mgr,
    driver,
    job_info,
    data,
    num_qubits,
    data_type,
    original_counts,
    qec_options,
):
    """Execute the mitigation manager's circuit variants on the driver.

    Variants whose gate list is identical to the already-executed
    original circuit (ZNE scale-1, the DD raw baseline) reuse the
    original counts, so no extra hardware pass is spent on them.  Each
    remaining variant (DD-pulsed circuit, ZNE noise-scaled circuits)
    is submitted under a suffixed index; a failed variant is skipped so
    the post-processing degrades gracefully (the ZNE technique falls
    back to the raw result when fewer than two trustworthy points
    remain).

    Args:
        mitigation_mgr: Configured MitigationManager.
        driver: Initialized driver instance.
        job_info: Job info dict.
        data: Per-circuit data dict with "index"/"transpile_results".
        num_qubits: Number of qubits of the executed circuit.
        data_type: Driver data type.
        original_counts: Counts of the already-executed original circuit.
        qec_options: QEC options to pass through to driver.run.

    Returns:
        Dict mapping variant label to counts, ready for
        MitigationManager.postprocess_results().
    """
    from wy_qcos.common.cmss.quantum_circuit import QuantumCircuit

    transpile_results = data.get("transpile_results")
    if not transpile_results:
        return {"original": original_counts}

    circuit = QuantumCircuit.from_ir(transpile_results, num_qubits)
    original_signature = tuple(
        (op.name, tuple(op.targets or ())) for op in transpile_results
    )

    job_data = job_info["data"]
    job_id = job_data["job_id"]
    shots = job_data.get("shots", Constant.DEFAULT_SHOTS)

    variant_results = {}
    for variant in mitigation_mgr.transform_circuit(circuit):
        label = variant["label"]
        variant_ops = variant["circuit"].get_operations()
        signature = tuple(
            (op.name, tuple(op.targets or ())) for op in variant_ops
        )
        if signature == original_signature:
            # Identical to the executed original circuit (ZNE scale-1
            # or the DD raw baseline): reuse its counts.
            variant_results[label] = original_counts
            continue
        variant_index = f"{data['index']}_qem_{label}"
        variant_data = {
            "index": variant_index,
            "source_code": data.get("source_code", ""),
            "transpile_results": variant_ops,
        }
        try:
            driver.run(
                job_id,
                num_qubits,
                variant_data,
                data_type=data_type,
                shots=shots,
                qec_options=qec_options,
            )
            variant_counts = driver.get_results(job_id, variant_index)
        except Exception as exc:
            logger.warning(
                "Mitigation variant '{}' execution failed: {}",
                label,
                exc,
            )
            continue
        if variant_counts:
            variant_results[label] = variant_counts
    return variant_results


@task(persist_result=False)
def driver_run(job_info, driver, num_qubits, data, transpiler=None):
    """Driver: run job with optional error mitigation.

    Args:
        job_info: job info
        driver: driver
        num_qubits: number of qubits
        data: data
        transpiler: transpiler instance (needed for calibration circuits)

    Returns:
        results
    """
    error_message = None
    vendor_error_code = None
    vendor_error_message = None
    try:
        job_data = job_info["data"]
        job_id = job_data["job_id"]
        shots = job_data.get("shots", Constant.DEFAULT_SHOTS)
        dry_run = job_data.get("dry_run", False)
        data_type = driver.get_default_data_type()
        qec_options = job_data.get("qec_options", None)
        qem_options = job_data.get("qem_options", None)

        mitigation_mgr = None
        mitigation_metadata = None

        if qem_options and not dry_run:
            if isinstance(qem_options, dict) and "auto" in qem_options:
                logger.info("Auto QEM is not supported; running raw")
                qem_options = {}
            mitigation_mgr = MitigationManager()
            mitigation_mgr.configure(qem_options)

            if mitigation_mgr.has_enabled():
                device_configs = job_info.get("device", {}).get("configs", {})
                # Device configs come from the device toml which does not
                # carry basis_gates; the authoritative gate set lives on the
                # driver (driver.supported_basis_gates). Fall back to the
                # driver's declaration so validate_device can check technique
                # prerequisites (e.g. ZNE needs CZ) instead of always seeing
                # an empty gate list.
                if "basis_gates" not in device_configs:
                    driver_basis_gates = driver.get_supported_basis_gates()
                    if driver_basis_gates:
                        device_configs = {
                            **device_configs,
                            "basis_gates": driver_basis_gates,
                        }
                valid, err_msg = mitigation_mgr.validate_device(device_configs)
                if not valid:
                    logger.warning(
                        "Error mitigation device validation failed: {}",
                        err_msg,
                    )
                    mitigation_mgr = None
                else:
                    needs_calib = mitigation_mgr.needs_calibration()
                    if needs_calib and transpiler is not None:
                        from wy_qcos.common.cmss.quantum_circuit import (
                            QuantumCircuit,
                        )

                        dummy_qc = QuantumCircuit(num_qubits)
                        target_qubits = list(range(num_qubits))
                        cal_circuits_dict = (
                            mitigation_mgr.get_calibration_circuits(
                                dummy_qc, target_qubits
                            )
                        )

                        all_cal_circuits = []
                        for tech_name, circuits in cal_circuits_dict.items():
                            all_cal_circuits.extend(circuits)

                        if all_cal_circuits:
                            logger.info(
                                "Running {} calibration circuits for {}",
                                len(all_cal_circuits),
                                needs_calib,
                            )
                            cal_results = _run_calibration_circuits(
                                driver,
                                transpiler,
                                job_info,
                                all_cal_circuits,
                            )

                            rem_tech = mitigation_mgr.get_technique("readout")
                            if rem_tech and hasattr(
                                rem_tech, "process_calibration_results"
                            ):
                                calib_data = (
                                    rem_tech.process_calibration_results(
                                        cal_results, target_qubits
                                    )
                                )
                                mitigation_mgr.store_calibration_data(
                                    "readout", calib_data
                                )
                                logger.info(
                                    "REM calibration complete for {} qubits",
                                    len(
                                        calib_data.get(
                                            "per_qubit_confusion", {}
                                        )
                                    ),
                                )

        if dry_run:
            driver.dry_run(
                job_id,
                num_qubits,
                data,
                data_type=data_type,
                shots=shots,
                qec_options=qec_options,
            )
        else:
            driver.run(
                job_id,
                num_qubits,
                data,
                data_type=data_type,
                shots=shots,
                qec_options=qec_options,
            )

        # post run
        post_run(driver)

        # done
        driver.set_progress_by_task(driver.TASK_STAGE_COMPLETE)

        run_results = format_run_results(driver, job_id, data["index"])

        if mitigation_mgr and mitigation_mgr.has_enabled():
            original_counts = run_results.get("results")
            if original_counts and isinstance(original_counts, dict):
                # Execute every circuit variant the manager requests
                # (DD-pulsed circuits, ZNE noise-scaled circuits);
                # variants identical to the already-executed original
                # circuit reuse its counts (zero extra hardware passes).
                variant_results = _run_mitigation_variants(
                    mitigation_mgr,
                    driver,
                    job_info,
                    data,
                    num_qubits,
                    data_type,
                    original_counts,
                    qec_options,
                )

                mitigated_output = mitigation_mgr.postprocess_results(
                    variant_results,
                    num_qubits=num_qubits,
                    target_qubits=list(range(num_qubits)),
                )

                mitigated_counts = mitigated_output.get("results", {})
                if isinstance(mitigated_counts, dict):
                    # Prefer explicit result entries over positional
                    # lookup: the DD-pulsed circuit ("dd_applied") wins
                    # over its raw baseline ("dd_raw", kept only for
                    # comparison in mitigation_metadata), and the ZNE
                    # "extrapolated" distribution overrides everything
                    # it appears in.  Fall back to the first dict entry
                    # (e.g. REM-only: {"original": corrected counts})
                    # or to the whole dict when it is a plain counts map.
                    best_result = None
                    for key in ("extrapolated", "dd_applied"):
                        value = mitigated_counts.get(key)
                        if isinstance(value, dict):
                            best_result = value
                            break
                    if best_result is None:
                        first_value = next(
                            iter(mitigated_counts.values()), None
                        )
                        if isinstance(first_value, dict):
                            best_result = first_value
                    if best_result is not None:
                        run_results["results"] = best_result
                    else:
                        first_key = next(iter(mitigated_counts), None)
                        if first_key and isinstance(
                            mitigated_counts[first_key], int
                        ):
                            run_results["results"] = mitigated_counts

                mitigation_metadata = mitigated_output.get(
                    "mitigation_metadata"
                )
                if mitigation_metadata:
                    if "metadata" not in run_results:
                        run_results["metadata"] = {}
                    run_results["metadata"]["mitigation"] = mitigation_metadata
                    logger.info(
                        "Error mitigation applied: techniques={}",
                        mitigation_metadata.get("techniques_applied", []),
                    )

        return run_results
    except BaseException as e:
        error_message = e.get_message()
        vendor_error_code = e.get_vendor_error_code()
        vendor_error_message = e.get_vendor_err_msgs()
    except Exception as e:
        error_message = str(e)

    return {
        "results": None,
        "metadata": {},
        "error": {
            "error": error_message,
            "vendor_error_code": vendor_error_code,
            "vendor_error_message": vendor_error_message,
        },
    }


@task(persist_result=False)
def driver_run_batch(job_info, driver, data_list):
    """Run multiple independent circuits through a native driver batch API."""
    try:
        job_data = job_info["data"]
        job_id = job_data["job_id"]
        shots = job_data.get("shots", Constant.DEFAULT_SHOTS)
        dry_run = job_data.get("dry_run", False)
        data_type = driver.get_default_data_type()
        qec_options = job_data.get("qec_options", None)

        if dry_run:
            for data in data_list:
                driver.dry_run(
                    job_id,
                    data["num_qubits"],
                    data,
                    data_type=data_type,
                    shots=shots,
                    qec_options=qec_options,
                )
        else:
            driver.run_batch(
                job_id,
                data_list,
                data_type=data_type,
                shots=shots,
                qec_options=qec_options,
            )

        post_run(driver)
        driver.set_progress_by_task(driver.TASK_STAGE_COMPLETE)
        return {
            "results": [
                format_run_results(driver, job_id, data["index"])
                for data in data_list
            ],
            "error": None,
        }
    except Exception as e:
        return {"results": None, "error": ValueError(str(e))}


def post_run(driver):
    """Post run task.

    Args:
        driver: device driver
    """
    sleep = driver.driver_options.get("sleep", None)
    if sleep:
        current_progress = driver.get_progress()
        progress_range = 100 - current_progress

        sleep_count = 1
        while sleep_count <= sleep:
            logger.info(f"sleep: {sleep_count} / {sleep}")

            # Calculate progress within wait_task to complete range
            progress_ratio = sleep_count / sleep
            new_progress = int(
                current_progress + progress_ratio * progress_range
            )
            driver.set_progress(new_progress)
            sleep_count += 1
            time.sleep(1)


def driver_cancel(job_id, driver):
    """Driver: cancel job.

    Args:
        job_id: job id
        driver: driver
    """
    try:
        logger.info(f"Cancel job: job_id: {job_id}")
        if driver:
            driver.cancel(job_id)
    except Exception as e:
        logger.error(f"Cancel job: job_id: {job_id} failed. {str(e)}")


def register_signals(job_id, monitor):
    """Register signal handlers.

    Args:
        job_id: job id
        monitor: monitor
    """

    def handle_sigterm(signum, frame):
        """Handles SIGTERM(cancel) signal sent from Prefect.

        Prefect will then kill job_engine process by graceful period (30 secs)

        Args:
            signum: signum
            frame: frame
        """
        logger.info(f"Received sigterm, cancelling job: {job_id} ...")

        # Resolve storage backend config from monitor so the status
        # updates below are persisted to the correct backend (sql or
        # redis) matching the job's db_config. For redis storage the
        # flow_run_id/ttl must also be forwarded, otherwise the key
        # built by the storage backend would not match the one used
        # at submission time.
        db_config = monitor.get("db_config", {})
        results_db_storage = db_config.get(
            "results_db_storage",
            monitor.get(
                "results_db_storage",
                Constant.RESULTS_DB_STORAGE_DEFAULT,
            ),
        )
        flow_run_id = monitor.get("flow_run_id")
        ttl = db_config.get("ttl")

        # Mark the job as CANCELLING first so monitors / clients can
        # observe the cancel intent.
        try:
            db_engine = monitor.get("db_engine")
            job_status = Constant.JOB_STATUS_CANCELLING
            db_utils.db_update_job(
                job_id,
                db_engine,
                job_status=job_status,
                results_db_storage=results_db_storage,
                flow_run_id=flow_run_id,
                ttl=ttl,
            )
        except Exception as e:
            logger.error(
                f"Failed to update job status to CANCELLING: {str(e)}"
            )

        driver = monitor["driver"]
        driver_cancel(job_id, driver)

        # os._exit(1) terminates the worker process immediately, which
        # prevents Prefect from running the on_cancellation hook
        # (db_job_callback) that would normally transition the job to
        # CANCELLED. Persist the terminal CANCELLED status here so the
        # job does not get stuck in CANCELLING.
        try:
            db_utils.db_update_job(
                job_id,
                db_engine,
                job_status=Constant.JOB_STATUS_CANCELLED,
                ended_at=Library.get_current_datetime().isoformat(),
                results_db_storage=results_db_storage,
                flow_run_id=flow_run_id,
                ttl=ttl,
            )
        except Exception as e:
            logger.error(f"Failed to update job status to CANCELLED: {str(e)}")
        time.sleep(1)

        os._exit(1)  # force to exit when user cancelled a job

    signal.signal(signal.SIGTERM, handle_sigterm)


def update_progress(
    job_id,
    db_engine,
    progress,
    results_db_storage=Constant.RESULTS_DB_STORAGE_DEFAULT,
    flow_run_id=None,
    ttl=None,
):
    """Update job progress to the configured storage backend.

    Args:
        job_id: job ID
        db_engine: database engine instance
        progress: progress value (0-100)
        results_db_storage: storage backend ("sql" or "redis")
        flow_run_id: optional flow run id; used as part of the redis
            key when results are stored in redis.
        ttl: optional redis key TTL in seconds
    """
    db_utils.db_update_job(
        job_id,
        db_engine,
        progress=progress,
        results_db_storage=results_db_storage,
        flow_run_id=flow_run_id,
        ttl=ttl,
    )


def create_src_code_info(job_data):
    """Create src code info.

    Args:
        job_data: job data

    Returns:
        src_code_info
    """
    src_code_info = SourceCodeInfo()
    source_code_list = job_data["source_code"]
    job_id = job_data["job_id"]
    src_code_index = 0
    if job_data["circuit_aggregation"] is None:
        src_code_info.aggregation_type = Constant.AGGREGATION_TYPE_NONE
        src_code_info.src_code_list = []
        for source_code in source_code_list:
            src_code_map = {}
            src_code_map[job_id + "-" + str(src_code_index)] = source_code
            src_code_index += 1
            src_code_info.src_code_list.append(src_code_map)
    else:
        src_code_info.aggregation_type = job_data["circuit_aggregation"]
        src_code_info.src_code_list = []
        src_code_map = {}
        for source_code in source_code_list:
            if len(src_code_map) >= Constant.MAX_AGGREGATION_JOBS:
                src_code_info.src_code_list.append(src_code_map)
                src_code_map.clear()
                continue
            src_code_map[job_id + "-" + str(src_code_index)] = source_code
            src_code_index += 1

        if len(src_code_map) != 0:
            src_code_info.src_code_list.append(src_code_map)
    return src_code_info


def update_src_code_info(src_code_info, aggregation_info):
    """Update src code info.

    Args:
        src_code_info: src_code_info
        aggregation_info: aggregation info

    Returns:
        src_code_info
    """
    length = len(src_code_info.src_code_list)
    if length == 0:
        raise ValueError("unexpected input")

    src_code_map = src_code_info.src_code_list[length - 1]
    src_code_info.src_code_list.pop()
    for job_id, job_value in aggregation_info.sub_jobs.items():
        if len(src_code_map) > Constant.MAX_AGGREGATION_JOBS:
            # Unreachable code
            src_code_info.src_code_list.append(src_code_map)
            src_code_map.clear()
            continue
        src_code = job_value["job_info"]["data"]["source_code"][0]
        src_code_map[job_id + "-0"] = src_code
        flow_run_id = job_value["job_info"]["data"]["flow_run_id"]
        src_code_info.sub_flow_list.append(flow_run_id)

    if len(src_code_map) != 0:
        src_code_info.src_code_list.append(src_code_map)
    return src_code_info


def get_src_code_cnt(src_code_info: SourceCodeInfo):
    """Get total src code count.

    Args:
        src_code_info: src_code_info

    Returns:
        src_code_cnt
    """
    src_code_cnt = 0
    for code_dict in src_code_info.src_code_list:
        src_code_cnt += len(code_dict)

    return src_code_cnt


def split_dict(orig_dict, split_len):
    """Split dict.

    Args:
        orig_dict: orig_dict
        split_len: split_len

    Returns:
        measure_results
    """
    measure_results = [{} for _ in split_len]
    for key, value in orig_dict.items():
        current_index = 0
        for i, length in enumerate(split_len):
            end_index = current_index + length
            sub_key = key[current_index:end_index]
            measure_results[i][sub_key] = value
            current_index = end_index
    return measure_results


def get_internal_aggregated_results(job_results, mapping_dict):
    """Get internal aggregated results.

    Args:
        job_results: job results
        mapping_dict: mapping dict

    Returns:
        aggregated_results
    """
    if mapping_dict is None:
        raise ValueError("mapping_dict is none")
    split_len = []
    for job_id, num_qubits in mapping_dict.items():
        split_len.append(num_qubits)

    aggregated_results = []
    measure_results = split_dict(job_results["results"], split_len)
    for item in measure_results:
        if item is None:
            continue
        single_result = copy.deepcopy(job_results)
        single_result["results"] = item
        single_result["num_qubits"] = len(next(iter(item.keys())))
        single_result["metadata"]["circuit_aggregation"] = (
            Constant.AGGREGATION_TYPE_INTERNAL
        )

        aggregated_results.append(single_result)

    return aggregated_results


def get_external_aggregated_results(job_results, mapping_dict):
    """Get external aggregated results.

    Args:
        job_results: job results
        mapping_dict: mapping dict

    Returns:
        new job results
    """
    if mapping_dict is None:
        raise ValueError("mapping_dict is none")

    split_len = []
    for job_id, num_qubits in mapping_dict.items():
        split_len.append(num_qubits)

    measure_results = split_dict(job_results["results"], split_len)
    if len(mapping_dict) != len(measure_results):
        raise ValueError("unexpected len of measure_results")
    measure_dict = dict(zip(mapping_dict.keys(), measure_results))
    parent_job = True
    sub_results = {}
    for job_id, value in measure_dict.items():
        if parent_job:
            parent_job = False
            job_results["results"] = value
            job_results["num_qubits"] = len(next(iter(value.keys())))
            continue
        single_result = {
            "results": copy.deepcopy(value),
            "num_qubits": len(next(iter(value.keys()))),
            "metadata": copy.deepcopy(job_results["metadata"]),
            "profiling": copy.deepcopy(job_results["profiling"]),
        }
        single_result["metadata"]["circuit_aggregation"] = (
            Constant.AGGREGATION_TYPE_EXTERNAL
        )
        new_id = job_id.rsplit("-", 1)[0]
        sub_results[new_id] = single_result

    job_results["sub_results"] = sub_results
    return job_results


@flow(
    persist_result=False,
    on_failure=[db_utils.db_job_callback],
    on_crashed=[db_utils.db_job_callback],
    on_cancellation=[db_utils.db_job_callback],
    on_completion=[db_utils.db_job_callback],
)
def job_flow(job_info):
    """Job flow.

    .. code-block:: text

        Detail of job flow:
        Create task_monitor -> Handle Circuit-Aggregation ->
        loop src_code_list ->
        [
            run_code ->
                init_driver ->
                    driver.validate_driver_configs(device_configs)
                    driver.set_configs(device_configs)
                    driver.init_driver() ->
                    driver.fetch_configs() ->
                init_transpiler ->
                flow_parse ->
                    transpiler.parse() ->
                flow_transpile ->
                    transpiler.transpile() ->
                flow_run_driver ->
                    driver_run ->
                        driver.run() / driver.dry_run() ->
            get_results
        ]
        return job_results_list

    Args:
        job_info: job info

    Returns:
        results
    """
    worker_started_at = time.time()
    job_data = job_info["data"]
    job_id = job_data["job_id"]
    global_configs = job_info["global"]["configs"]
    device_configs = job_info["device"]["configs"]
    backend = job_data["backend"]
    flow_run_id = flow_run.id
    callbacks = job_data.get("callbacks", None)
    db_config = job_data.get("db_config", {})
    results_db_storage = db_config.get(
        "results_db_storage",
        job_data.get(
            "results_db_storage", Constant.RESULTS_DB_STORAGE_DEFAULT
        ),
    )
    job_enqueue_at = job_data["job_enqueue_at"]
    scheduling_started_at = job_data["job_schedule_started_at"]
    scheduling_ended_at = job_data["job_schedule_ended_at"]
    scheduling_duration = job_data["job_schedule_duration"]
    monitor_info = {
        "job_id": job_id,
        "flow_run_id": flow_run_id,
        "configs": global_configs,
        "device_configs": device_configs,
        "callbacks": callbacks,
        "user": {
            "project_id": job_data.get("project_id", None),
            "user_id": job_data.get("user_id", None),
        },
        "redis": {
            "url": global_configs["REDIS"].get("REDIS_URL", None),
        },
        "db_config": db_config,
        "running": True,
        "driver": None,
        "source_code_index": 0,
        "source_code_count": 0,
        "agg_sub_job_list": [],
        "progress": -1,
    }

    # init logger
    debug = global_configs.get("DEBUG", False)
    if "debug" in device_configs:
        debug = device_configs["debug"]
    # Default per-device log layout:
    # /var/log/qcos/devices/<name>/dev-<name>.log
    device_log_file = f"/var/log/qcos/devices/{backend}/dev-{backend}.log"
    if "device_log_file" in device_configs:
        device_log_file = device_configs["device_log_file"]

    # Extract logging configuration parameters
    log_format = device_configs.get("log_format")
    log_rotate_max_size_mb = device_configs.get("log_rotate_max_size_mb")
    log_rotate_backup_count = device_configs.get("log_rotate_backup_count")
    log_rotate_compression = device_configs.get("log_rotate_compression")

    init_logger(
        log_file_path=device_log_file,
        debug=debug,
        log_format=log_format,
        log_rotate_max_size_mb=log_rotate_max_size_mb,
        log_rotate_backup_count=log_rotate_backup_count,
        log_rotate_compression=log_rotate_compression,
    )
    logger.info(f"Processing work flow: job_engine. job_id: {job_id}")
    logger.debug(
        f"Job details: job_id: {job_id}, backend: {backend}, "
        f"flow_run_id: {flow_run_id}"
    )

    # init db engine based on results_db_storage: for the sql backend
    # a SQLAlchemy engine is created; for the redis backend a redis
    # client is created instead. Either way the result is stored in
    # db_engine (and monitor_info["db_engine"]) so that
    # get_job_storage_backend() can accept a single db_engine param.
    db_engine = None
    if results_db_storage == Constant.RESULTS_DB_STORAGE_REDIS:
        try:
            logger.info(f"Initializing redis client for job_id: {job_id}")
            db_engine = redis.Redis.from_url(
                monitor_info["redis"]["url"],
                decode_responses=True,
                protocol=2,
            )
            set_redis_client(db_engine)
            logger.info(f"Redis client initialized for job_id: {job_id}")
        except Exception as e:
            logger.error(f"Failed to initialize redis client: {str(e)}")
            db_engine = None
    else:
        try:
            logger.info(f"Initializing database for job_id: {job_id}")
            db_url = global_configs["DATABASE"]["QCOS_DATABASE_CONNECTION_URL"]
            db_engine = init_database(db_url)
            db_utils.set_db_engine(db_engine)
            logger.info(f"Database initialized for job_id: {job_id}")
        except Exception as e:
            logger.error(f"Failed to initialize database: {str(e)}")
            db_engine = None
    monitor_info["db_engine"] = db_engine

    # update job status to RUNNING and set started_at. Forward the
    # storage backend config and flow_run_id so the record is written
    # to the correct backend (sql or redis); otherwise redis storage
    # would fall back to the sql backend and fail with a redis client
    # passed as the db_engine.
    logger.info(f"Updating job status to RUNNING for job_id: {job_id}")
    db_utils.db_update_job(
        job_id,
        db_engine,
        job_status=Constant.JOB_STATUS_RUNNING,
        started_at=Library.to_iso(worker_started_at),
        progress=-1,
        results_db_storage=results_db_storage,
        flow_run_id=flow_run_id,
        ttl=db_config.get("ttl"),
    )

    # register signals for job cancelling
    logger.info(f"Registering signals for job_id: {job_id}")
    register_signals(job_id, monitor_info)

    # record parse start_time
    profiling_code_start = time.time()

    # start task-monitor
    logger.info(f"Starting task_monitor for job_id: {job_id}")
    flow_task_monitor(monitor_info)
    logger.info(f"task_monitor started for job_id: {job_id}")

    # handle aggregation jobs
    aggregation_info = None
    src_code_info = create_src_code_info(job_data)
    if src_code_info.aggregation_type == Constant.AGGREGATION_TYPE_EXTERNAL:
        # circuit_aggregation(multi) tag flow run will automatically paused
        # here waiting for aggregation_info generated by task manager
        # [LEAK-FIX] Use a short-lived redis instance only for the publish
        # call, then explicitly close its connection pool. Previously the
        # instance was created and never closed, so under high aggregation
        # throughput the GC timing was non-deterministic and idle sockets
        # accumulated in redis-server. Closing immediately after publish
        # (before the blocking pause_flow_run) minimizes socket hold time.
        channel_name = f"{Constant.REDIS_CHANNEL_JOB_AGG_PREFIX}/{flow_run_id}"
        flow_agg_info = {
            "flow_run_id": flow_run_id,
            "aggregation_type": src_code_info.aggregation_type,
            "cancel": False,
        }
        redis_instance = redis.Redis.from_url(
            monitor_info["redis"]["url"],
            decode_responses=True,
            protocol=2,
        )
        try:
            redis_instance.publish(channel_name, json.dumps(flow_agg_info))
        finally:
            try:
                redis_instance.close()
            except Exception as close_err:
                logger.debug(
                    f"Error closing aggregation redis instance: {close_err}"
                )
        aggregation_info = pause_flow_run(
            wait_for_input=AggregationInput, poll_interval=1
        )

        # handle sub job which is unexpected
        # should be processed in db_job_callback
        if not aggregation_info.is_parent:
            logger.info(f"skip aggregation sub job id: {job_id}")
            return None

        logger.debug(
            f"Process aggregation sub job, aggregation_info: "
            f"{aggregation_info}"
        )

        # update job_status and worker_started_at for agg sub jobs.
        # The storage backend config and flow_run_id must be forwarded
        # for the same reason as the parent RUNNING update above.
        for sub_job_id, sub_info_info in aggregation_info.sub_jobs.items():
            db_utils.db_update_job(
                sub_job_id,
                db_engine,
                job_status=Constant.JOB_STATUS_RUNNING,
                started_at=Library.to_iso(worker_started_at),
                progress=-1,
                results_db_storage=results_db_storage,
                flow_run_id=flow_run_id,
                ttl=db_config.get("ttl"),
            )
            monitor_info["agg_sub_job_list"].append(sub_job_id)

        # update src_code_info
        src_code_info = update_src_code_info(src_code_info, aggregation_info)

    # run source codes
    driver = None
    job_results_list = []
    source_code_index = 0
    transpiler = None
    percentage_base = 100
    source_code_count = get_src_code_cnt(src_code_info)
    monitor_info["source_code_count"] = source_code_count

    # TODO(xudong) need to handle aggregation failed items
    for src_code_dict in src_code_info.src_code_list:
        monitor_info["source_code_index"] = source_code_index
        monitor_info["progress"] = (
            percentage_base * source_code_index / source_code_count
        )
        job_results, driver, transpiler, mapping_dict = run_code(
            source_code_index,
            src_code_dict,
            job_info,
            driver,
            transpiler,
            monitor_info,
        )
        source_code_index += len(src_code_dict)
        # profiling: job
        job_results["profiling"][
            Constant.PROFILING_TYPE_SCHEDULING_STARTED_AT
        ] = Library.to_iso(scheduling_started_at)
        job_results["profiling"][
            Constant.PROFILING_TYPE_SCHEDULING_ENDED_AT
        ] = Library.to_iso(scheduling_ended_at)
        job_results["profiling"][Constant.PROFILING_TYPE_SCHEDULING] = round(
            scheduling_duration, 5
        )
        profiling_queuing_duration = worker_started_at - job_enqueue_at
        job_results["profiling"][
            Constant.PROFILING_TYPE_QUEUING_STARTED_AT
        ] = Library.to_iso(worker_started_at)
        job_results["profiling"][Constant.PROFILING_TYPE_QUEUING_ENDED_AT] = (
            Library.to_iso(job_enqueue_at)
        )
        job_results["profiling"][Constant.PROFILING_TYPE_QUEUING] = round(
            profiling_queuing_duration, 5
        )
        profiling_code_end = time.time()
        profiling_code_duration = profiling_code_end - profiling_code_start
        job_results["profiling"][Constant.PROFILING_TYPE_CODE_STARTED_AT] = (
            Library.to_iso(profiling_code_start)
        )
        job_results["profiling"][Constant.PROFILING_TYPE_CODE_ENDED_AT] = (
            Library.to_iso(profiling_code_end)
        )
        job_results["profiling"][Constant.PROFILING_TYPE_CODE] = round(
            profiling_code_duration, 5
        )

        # handle job aggregation
        if (
            src_code_info.aggregation_type
            == Constant.AGGREGATION_TYPE_INTERNAL
        ):
            aggregated_res = get_internal_aggregated_results(
                job_results, mapping_dict
            )
            job_results_list.extend(aggregated_res)
        elif (
            src_code_info.aggregation_type
            == Constant.AGGREGATION_TYPE_EXTERNAL
        ):
            aggregated_res = get_external_aggregated_results(
                job_results, mapping_dict
            )
            job_results_list.append(aggregated_res)
        else:
            job_results_list.append(job_results)

    # set monitor_info
    monitor_info["running"] = False

    # delete all agg sub-flows
    # results of sub-flows will be handled by _db_update_job
    if src_code_info.aggregation_type == Constant.AGGREGATION_TYPE_EXTERNAL:
        channel_name = f"{Constant.REDIS_CHANNEL_JOB_AGG_PREFIX}/{flow_run_id}"
        flow_agg_info = {
            "flow_run_id": flow_run_id,
            "delete": True,
            "sub_flow_list": src_code_info.sub_flow_list,
        }
        redis_instance.publish(channel_name, json.dumps(flow_agg_info))

    return job_results_list


def _run_code(
    source_code_index,
    src_code_dict,
    job_info,
    driver,
    transpiler,
):
    """Flow: run.

    Args:
        source_code_index: source code index
        src_code_dict: src code dictionary
        job_info: job info
        driver: driver
        transpiler: transpiler

    Returns:
        job results
    """
    logger.info(f"Run source_code_index: {source_code_index}\n")

    transpile_results = None
    num_qubits = None
    job_data = job_info["data"]
    code_type = job_data["code_type"]
    mapping_dict = None

    job_results = {
        "results": None,
        "num_qubits": None,
        "metadata": {"status": Constant.JOB_STATUS_RUNNING},
        "profiling": {},
        "sub_results": None,
    }

    # [flow_parse]
    parse_results, parse_profiling = flow_parse(
        src_code_dict, transpiler, code_type
    )

    job_results["profiling"][
        Constant.PROFILING_TYPE_DRIVER_PARSE_STARTED_AT
    ] = Library.to_iso(parse_profiling["parse_started_at"])
    job_results["profiling"][Constant.PROFILING_TYPE_DRIVER_PARSE_ENDED_AT] = (
        Library.to_iso(parse_profiling["parse_ended_at"])
    )
    job_results["profiling"][Constant.PROFILING_TYPE_DRIVER_PARSE] = round(
        parse_profiling["parse_duration"], 5
    )

    # parser: error handling
    err_msg = parse_results.get("error", None)
    if err_msg:
        job_results = format_error_results(
            driver, errors.JobEngineParseError, err_msg
        )
        return job_results, driver, transpiler, mapping_dict

    # [flow_transpile]
    transpile_task_results, transpile_profiling = flow_transpile(
        parse_results["parsed_src_code"],
        transpiler,
        driver,
    )
    job_results["profiling"][
        Constant.PROFILING_TYPE_DRIVER_TRANSPILE_STARTED_AT
    ] = Library.to_iso(transpile_profiling["transpile_started_at"])
    job_results["profiling"][
        Constant.PROFILING_TYPE_DRIVER_TRANSPILE_ENDED_AT
    ] = Library.to_iso(transpile_profiling["transpile_ended_at"])
    job_results["profiling"][Constant.PROFILING_TYPE_DRIVER_TRANSPILE] = round(
        transpile_profiling["transpile_duration"], 5
    )

    # transpile: error handling
    err_msg = transpile_task_results.get("error", None)
    mapping_dict = transpile_task_results.get("mapping_dict", None)
    if err_msg:
        job_results = format_error_results(
            driver, errors.JobEngineTranspileError, err_msg
        )
        return job_results, driver, transpiler, mapping_dict

    transpile_results = transpile_task_results.get("transpile_results", None)
    num_qubits = transpile_task_results.get("num_qubits", None)
    final_layout_dict = transpile_task_results.get("final_layout_dict", None)
    if transpile_results is None or num_qubits is None:
        raise ValueError("unexpected transpile_results or num_qubits")
    job_results["num_qubits"] = num_qubits
    source_codes = list(src_code_dict.values())
    source_code = source_codes[0] if len(source_codes) == 1 else source_codes
    if mapping_dict is None and len(source_codes) > 1:
        mapping_dict = {
            key: parsed_code[0]
            for key, parsed_code in parse_results["parsed_src_code"].items()
        }

    if driver:
        # [flow_run_driver]
        data = {
            "index": source_code_index,
            "source_code": source_code,
            "transpile_results": transpile_results,
            "final_layout_dict": final_layout_dict,
        }

        run_results, driver_run_profiling = flow_run_driver(
            job_info, num_qubits, driver, data, transpiler=transpiler
        )

        job_results["profiling"][
            Constant.PROFILING_TYPE_DRIVER_RUN_STARTED_AT
        ] = Library.to_iso(driver_run_profiling["driver_run_started_at"])
        job_results["profiling"][
            Constant.PROFILING_TYPE_DRIVER_RUN_ENDED_AT
        ] = Library.to_iso(driver_run_profiling["driver_run_ended_at"])
        job_results["profiling"][Constant.PROFILING_TYPE_DRIVER_RUN] = round(
            driver_run_profiling["driver_run_duration"], 5
        )

        # profiling
        machine_started_at = None
        machine_ended_at = None
        machine_duration = None
        machine_profiling = run_results.get("machine_profiling", None)
        if machine_profiling:
            machine_started_at = machine_profiling.get(
                "machine_started_at", None
            )
            machine_ended_at = machine_profiling.get("machine_ended_at", None)
            machine_duration = machine_profiling.get("machine_duration", None)
        job_results["profiling"][
            Constant.PROFILING_TYPE_MACHINE_STARTED_AT
        ] = Library.to_iso(machine_started_at)
        job_results["profiling"][Constant.PROFILING_TYPE_MACHINE_ENDED_AT] = (
            Library.to_iso(machine_ended_at)
        )
        if machine_duration:
            job_results["profiling"][Constant.PROFILING_TYPE_MACHINE] = round(
                machine_duration, 5
            )
        else:
            job_results["profiling"][Constant.PROFILING_TYPE_MACHINE] = (
                machine_duration
            )

        # run: error handling
        err_dict = run_results.get("error", None)
        if err_dict:
            vendor_error_code = err_dict.get("vendor_error_code", None)
            vendor_error_message = err_dict.get("vendor_error_message", None)
            err_msg = err_dict.get("error", None)
            job_results = format_error_results(
                driver,
                errors.JobEngineDriverRunError,
                err_msg,
                vendor_error_code=vendor_error_code,
                vendor_error_message=vendor_error_message,
            )
            return job_results, driver, transpiler, mapping_dict

        # prepare job_results
        job_results["results"] = run_results["results"]
        job_results["metadata"] = run_results["metadata"]
        if "raw_results" in run_results:
            job_results["metadata"]["raw_results"] = run_results["raw_results"]

    return job_results, driver, transpiler, mapping_dict


def run_code(
    source_code_index,
    src_code_dict,
    job_info,
    driver,
    transpiler,
    monitor_info,
):
    """Run code.

    Args:
        source_code_index: source code index
        src_code_dict: src code dictionary
        job_info: job info
        driver: driver
        transpiler: transpiler
        monitor_info: monitor info

    Returns:
        job results
    """
    job_results = {}
    mapping_dict = None
    job_data = job_info["data"]
    code_type = job_data["code_type"]

    # init driver (init only once in a flow)
    if not driver:
        future_driver = init_driver.submit(
            job_info["driver"],
            job_data["driver_options"],
            job_info["device"],
            job_info,
        )
        driver_task_result = future_driver.result()
        # init driver: error handling
        err_msg = driver_task_result.get("error", None)
        if err_msg:
            return (
                format_error_results(
                    None, errors.JobEngineDriverInitError, err_msg
                ),
                driver,
                transpiler,
                mapping_dict,
            )
        driver = driver_task_result["driver"]
        logger.info(f"Init driver: {driver.name}")
        monitor_info["driver"] = driver

    # init transpiler (init only once in a flow)
    if not transpiler:
        future_transpiler = init_transpiler.submit(
            job_info["transpiler"],
            job_data.get("transpiler_options", None),
            driver,
        )
        transpiler_task_result = future_transpiler.result()
        # init transpiler: error handling
        err_msg = transpiler_task_result.get("error", None)
        if err_msg:
            return (
                format_error_results(
                    driver, errors.JobEngineTranspilerInitError, err_msg
                ),
                driver,
                transpiler,
                mapping_dict,
            )
        transpiler = transpiler_task_result["transpiler"]
        logger.info(
            f"Init transpiler: {transpiler.name} ({transpiler.alias_name})"
        )

    if code_type == Constant.CODE_TYPE_QUBO:
        job_results, driver, transpiler, mapping_dict = run_qubo_code(
            source_code_index,
            src_code_dict,
            job_info,
            driver,
            transpiler,
        )
    elif code_type in Constant.CODE_TYPES_ALL_QASM:
        job_results, driver, transpiler, mapping_dict = run_circuit_code(
            source_code_index,
            src_code_dict,
            job_info,
            driver,
            transpiler,
        )
    return job_results, driver, transpiler, mapping_dict


def resolve_job_option(job_data, key, default=False):
    """Resolve a job option from driver_options with options fallback.

    The API layer keeps driver_options as-is (idempotent input/output),
    so feature flags carried in job options (e.g. enable_wirecut,
    enable_subqubo) are resolved here instead.  Values explicitly set
    in driver_options take precedence over the same-named key in job
    options.

    Args:
        job_data: job data dict (job_info["data"])
        key: option key to resolve
        default: value when the key is absent in both dicts

    Returns:
        resolved option value
    """
    driver_options = job_data.get("driver_options") or {}
    if key in driver_options:
        return driver_options[key]
    job_options = job_data.get("options") or {}
    return job_options.get(key, default)


def run_qubo_code(
    source_code_index,
    src_code_dict,
    job_info,
    driver,
    transpiler,
):
    """Run qubo code.

    Args:
        source_code_index: source code index
        src_code_dict: src code dictionary
        job_info: job info
        driver: driver
        transpiler: transpiler

    Returns:
        job results
    """
    job_results = {}
    mapping_dict = None
    job_id = job_info["data"]["job_id"]
    max_qubits = driver.get_max_qubits()
    job_data = job_info["data"]
    enable_subqubo = resolve_job_option(job_data, "enable_subqubo")
    enable_prec_reduce = resolve_job_option(job_data, "enable_prec_reduce")
    qubo_matrix = src_code_dict[f"{job_id}-{source_code_index}"]
    max_precision_value = 2 ** (Constant.MAX_QUBO_BIT_WIDTH - 1) - 1
    # Check if the matrix is valid
    success, err_msg = check_matrix(qubo_matrix)
    if not success and err_msg:
        return (
            format_error_results(
                driver, errors.JobEngineCheckMatrixError, err_msg
            ),
            driver,
            transpiler,
            mapping_dict,
        )
    # Determine in advance whether precision reduction is necessary
    success, err_msg = check_qubo_matrix_bit_width(
        np.array(qubo_matrix), Constant.MAX_QUBO_BIT_WIDTH
    )
    if not success:
        if err_msg:
            return (
                format_error_results(
                    driver, errors.JobEngineCheckWidthError, err_msg
                ),
                driver,
                transpiler,
                mapping_dict,
            )
        if not enable_prec_reduce:
            err_msg = (
                f"The element values in the QUBO matrix "
                f"does not meet {Constant.MAX_QUBO_BIT_WIDTH}-bit signed. "
                f"Consider using enable_prec_reduce."
            )
            return (
                format_error_results(
                    driver, errors.JobEngineCheckWidthError, err_msg
                ),
                driver,
                transpiler,
                mapping_dict,
            )

    ising_matrix = qubo_matrix_to_ising_matrix(np.array(qubo_matrix))
    scaled_ising_matrix = scale_to_integer_matrix(ising_matrix)
    # If the QUBO matrix is to be reduced in precision,
    # calculate the total number of spin bits.
    _, _, total_spins_num = get_spins_num(
        scaled_ising_matrix, max_precision_value
    )
    # Need subqubo and precision reduction
    if total_spins_num > max_qubits + 1:
        if not enable_subqubo:
            qubo_matrix_length = total_spins_num - 1
            driver_name = driver.get_name()
            err_msg = (
                f"Current QUBO matrix scales to {qubo_matrix_length} bits "
                f"after precision reduction, exceeding Device {driver_name}'s"
                f" {max_qubits}-bit limit. Consider using enable_subqubo."
            )
            return (
                format_error_results(
                    driver, errors.JobEngineQubitLimitExceededError, err_msg
                ),
                driver,
                transpiler,
                mapping_dict,
            )
        job_results, driver, transpiler, mapping_dict = run_subqubo_code(
            max_qubits,
            total_spins_num,
            source_code_index,
            src_code_dict,
            job_info,
            driver,
            transpiler,
        )
    # No need to subqubo and precision reduction
    elif total_spins_num == len(qubo_matrix) + 1:
        job_results, driver, transpiler, mapping_dict = _run_code(
            source_code_index,
            src_code_dict,
            job_info,
            driver,
            transpiler,
        )
    # No need subqubo, but need precision reduction
    else:
        precision_ising_matrix, last_idx, _ = precision_reduction(
            ising_matrix, Constant.MAX_QUBO_BIT_WIDTH
        )
        precision_qubo_matrix = ising_matrix_to_qubo_matrix(
            precision_ising_matrix
        )
        src_code_dict[f"{job_id}-{source_code_index}"] = precision_qubo_matrix
        job_results, driver, transpiler, mapping_dict = _run_code(
            source_code_index,
            src_code_dict,
            job_info,
            driver,
            transpiler,
        )
        if job_results["results"]:
            job_results = process_qubo_solution(
                job_results, last_idx, np.array(qubo_matrix)
            )
    if job_results:
        job_results["num_qubits"] = len(qubo_matrix)
    return job_results, driver, transpiler, mapping_dict


def run_subqubo_code(
    max_qubits,
    total_spins_num,
    source_code_index,
    src_code_dict,
    job_info,
    driver,
    transpiler,
):
    job_results = {}
    mapping_dict = None
    job_id = job_info["data"]["job_id"]
    qubo_matrix = src_code_dict[f"{job_id}-{source_code_index}"]
    logger.info("start subqubo")
    subqubo_size = int(
        np.floor(max_qubits * len(qubo_matrix) / total_spins_num)
    )
    if subqubo_size <= max_qubits / 4:
        err_msg = (
            f"SubQUBO size {subqubo_size} below threshold "
            f"{int(max_qubits / 4)}."
        )
        return (
            format_error_results(
                driver, errors.JobEnginePrecisionTooHighError, err_msg
            ),
            driver,
            transpiler,
            mapping_dict,
        )
    subqubo.set_subqubo_size(subqubo_size)
    subqubo.set_qubo_matrix(np.array(qubo_matrix))
    solution_pool = subqubo.init_instance_pool()
    # find best_solution from solution's pool
    best_solution, _ = subqubo.find_best_solution(solution_pool)
    converged_num = 0
    cycles_num = 0
    sub_job_results = []
    while converged_num <= subqubo.get_max_converged_num():
        cycles_num += 1
        solution_pool = subqubo.optimize_solution_pool(solution_pool)
        n_e_pools = subqubo.create_sub_solution_pools(solution_pool)
        new_solutions = []
        for i in range(subqubo.N_E):
            subqubo_matrix, tmp_solution, extracted_index = (
                subqubo.construct_subqubo(n_e_pools[i])
            )
            # Check if subqubo needs precision reduction
            success, err_msg = check_qubo_matrix_bit_width(
                np.array(subqubo_matrix), Constant.MAX_QUBO_BIT_WIDTH
            )
            need_precision_reduction = False
            last_idx = []
            if not success:
                if err_msg:
                    return (
                        format_error_results(
                            driver, errors.JobEngineCheckWidthError, err_msg
                        ),
                        driver,
                        transpiler,
                        mapping_dict,
                    )
                # Accuracy below target and reduce precision
                need_precision_reduction = True
                subqubo_ising_matrix = qubo_matrix_to_ising_matrix(
                    np.array(subqubo_matrix)
                )
                subqubo_precision_ising_matrix, last_idx, _ = (
                    precision_reduction(
                        subqubo_ising_matrix, Constant.MAX_QUBO_BIT_WIDTH
                    )
                )
                subqubo_matrix = ising_matrix_to_qubo_matrix(
                    subqubo_precision_ising_matrix
                )
                subqubo_matrix = subqubo_matrix.tolist()
            src_sub_code_dict = {}
            sub_source_code_index = (
                f"{str(source_code_index)}-{str(cycles_num)}-{str(i)}"
            )
            src_sub_code_dict[job_id + sub_source_code_index] = subqubo_matrix
            sub_job_results, driver, transpiler, mapping_dict = _run_code(
                sub_source_code_index,
                src_sub_code_dict,
                job_info,
                driver,
                transpiler,
            )
            logger.info(sub_job_results["results"])
            if sub_job_results["results"]:
                subqubo_solution = (
                    sub_job_results.get("results", {})
                    .get("out_data", [{}])[0]
                    .get("solutionVector", [])
                )
                if need_precision_reduction:
                    subqubo_solution = np.array(subqubo_solution)[
                        last_idx[:-1]
                    ]
                solution = subqubo.merge_solution(
                    tmp_solution, subqubo_solution, extracted_index
                )
                new_solutions.append(solution)
        x_best, solution_pool = subqubo.update_solution_pool(
            solution_pool, new_solutions
        )
        if best_solution.energy > x_best.energy:
            best_solution.solution = x_best.solution.copy()
            best_solution.energy = x_best.energy
            converged_num = 0
        elif best_solution.energy <= x_best.energy:
            converged_num = converged_num + 1
    job_results = sub_job_results
    job_results["results"] = {}
    job_results["results"]["out_data"] = []
    for i in range(len(solution_pool)):
        solution = {}
        solution["result"] = i + 1
        solution["quboValue"] = solution_pool[i].energy
        solution["solutionVector"] = solution_pool[i].solution.tolist()
        job_results["results"]["out_data"].append(solution)
    return job_results, driver, transpiler, mapping_dict


def run_circuit_code(
    source_code_index,
    src_code_dict,
    job_info,
    driver,
    transpiler,
):
    """Run circuit code.

    Args:
        source_code_index: source code index
        src_code_dict: src code dictionary
        job_info: job info
        driver: driver
        transpiler: transpiler

    Returns:
        job results
    """
    job_results = {}
    job_id = job_info["data"]["job_id"]
    code_type = job_info["data"]["code_type"]
    # device's max support qubits
    max_qubits = driver.get_max_qubits()
    enable_wirecut = resolve_job_option(job_info["data"], "enable_wirecut")
    # wirecut qubit width
    wirecut_qubit_width = driver.get_wirecut_qubit_width()
    driver_name = driver.get_name()
    logger.info(f"driver max qubits: {max_qubits}")
    src_code = src_code_dict[f"{job_id}-{source_code_index}"]
    try:
        parse_result = transpiler.parse(src_code_dict, code_type)
        # number of qubits in the circuit
        num_qubits = parse_result[f"{job_id}-{source_code_index}"][0]
    except Exception as e:
        err_msg = f"Src code: {src_code} compile failed: {str(e)}"
        return (
            format_error_results(
                driver, errors.JobEngineCompileError, err_msg
            ),
            driver,
            transpiler,
            None,
        )
    if not enable_wirecut:
        # Check if current circuit qubits exceeds device max support qubits
        if num_qubits > max_qubits:
            err_msg = (
                f"The current circuit is {num_qubits}-bit, exceeding Device "
                f"{driver_name}'s {max_qubits}-bit limit. Consider using "
                f"enable_wirecut option in --driver-options."
            )
            return (
                format_error_results(
                    driver, errors.JobEngineQubitLimitExceededError, err_msg
                ),
                driver,
                transpiler,
                None,
            )
        # Run the circuit
        else:
            job_results, driver, transpiler, mapping_dict = _run_code(
                source_code_index,
                src_code_dict,
                job_info,
                driver,
                transpiler,
            )
    else:
        # Check if wirecut qubit width exceeds device max support qubits
        if wirecut_qubit_width > max_qubits:
            err_msg = (
                f"The current device: {driver_name}'s {max_qubits}-bit limit "
                f"and wirecut qubit width is {wirecut_qubit_width}. Consider "
                f"setting wirecut qubit width less than or equal to device's "
                f"max support qubits."
            )
            return (
                format_error_results(
                    driver,
                    errors.JobEngineWirecutQubitLimitExceededError,
                    err_msg,
                ),
                driver,
                transpiler,
                None,
            )
        # Check if wirecut qubit width exceeds current circuit qubits
        elif wirecut_qubit_width > num_qubits:
            err_msg = (
                f"The current circuit is {num_qubits}-bit, and wirecut qubit "
                f"width is {wirecut_qubit_width}. Consider setting wirecut "
                f"qubit width less than or equal to circuit's qubits."
            )
            return (
                format_error_results(
                    driver,
                    errors.JobEngineWirecutQubitLimitExceededError,
                    err_msg,
                ),
                driver,
                transpiler,
                None,
            )
        # Run the circuit cutting
        else:
            job_results, driver, transpiler, mapping_dict = (
                run_circuit_cutting_code(
                    source_code_index,
                    src_code_dict,
                    num_qubits,
                    job_info,
                    driver,
                    transpiler,
                )
            )
    compute_fidelity = (job_info["data"].get("driver_options") or {}).get(
        "compute_fidelity", False
    )
    if compute_fidelity:
        metadata = job_results.get("metadata")
        if (
            isinstance(metadata, dict)
            and metadata.get("status") == Constant.JOB_STATUS_COMPLETED
        ):
            benchmark = metadata.setdefault("benchmark", {})
            benchmark["ideal_source"] = IDEAL_SIMULATOR_NAME
            try:
                ideal_probabilities = simulate_qasm_probabilities(src_code)
                benchmark["ideal_probabilities"] = ideal_probabilities
                attach_fidelity_benchmark(
                    job_results,
                    ideal_probabilities,
                )
            except Exception as error:
                benchmark.setdefault("errors", {})["ideal_simulation"] = str(
                    error
                )
                logger.warning(
                    f"Automatic ideal probability calculation skipped: {error}"
                )
    return job_results, driver, transpiler, mapping_dict


def _prepare_wirecut_batch_data(
    batch_indices,
    source_code_index,
    src_sub_code_dict,
    job_info,
    driver,
    transpiler,
):
    """Compile wirecut subcircuits independently for native batch execution.

    Native batch submission is not circuit aggregation. Each subcircuit must
    therefore be parsed, mapped, and transpiled independently before the
    driver receives a list of circuits.
    """
    job_id = job_info["data"]["job_id"]
    code_type = job_info["data"]["code_type"]
    batch_data = []
    batch_mapping = {}

    for subcircuit_index in batch_indices:
        sub_source_code_index = f"{source_code_index}-{subcircuit_index}"
        sub_code_key = job_id + sub_source_code_index
        source_code = src_sub_code_dict[sub_code_key]
        single_src_code_dict = {sub_code_key: source_code}

        parse_results, _ = flow_parse(
            single_src_code_dict, transpiler, code_type
        )
        err_msg = parse_results.get("error", None)
        if err_msg:
            return (
                None,
                format_error_results(
                    driver, errors.JobEngineParseError, err_msg
                ),
                batch_mapping,
            )

        transpile_results, _ = flow_transpile(
            parse_results["parsed_src_code"], transpiler, driver
        )
        err_msg = transpile_results.get("error", None)
        if err_msg:
            return (
                None,
                format_error_results(
                    driver, errors.JobEngineTranspileError, err_msg
                ),
                batch_mapping,
            )

        final_code = transpile_results.get("transpile_results", None)
        num_qubits = transpile_results.get("num_qubits", None)
        if final_code is None or num_qubits is None:
            return (
                None,
                format_error_results(
                    driver,
                    errors.JobEngineTranspileError,
                    "unexpected transpile_results or num_qubits",
                ),
                batch_mapping,
            )

        circuit_mapping = transpile_results.get("mapping_dict", None)
        if isinstance(circuit_mapping, dict):
            batch_mapping.update(circuit_mapping)
        else:
            batch_mapping[sub_code_key] = num_qubits
        batch_data.append({
            "index": sub_source_code_index,
            "source_code": source_code,
            "transpile_results": final_code,
            "final_layout_dict": transpile_results.get(
                "final_layout_dict", None
            ),
            "num_qubits": num_qubits,
        })

    return batch_data, None, batch_mapping


def run_circuit_cutting_code(
    source_code_index,
    src_code_dict,
    num_qubits,
    job_info,
    driver,
    transpiler,
):
    """Run circuit cutting code.

    Args:
        source_code_index: source code index
        src_code_dict: src code dictionary
        num_qubits: number of qubits
        job_info: job info
        driver: driver
        transpiler: transpiler

    Returns:
        job results
    """
    job_id = job_info["data"]["job_id"]
    src_code = src_code_dict[f"{job_id}-{source_code_index}"]
    max_qubits = driver.get_max_qubits()
    wirecut_qubit_width = driver.get_wirecut_qubit_width()
    if not isinstance(wirecut_qubit_width, int):
        wirecut_qubit_width = 0
    # If wirecut qubit width is not set, set it to max qubits.
    if wirecut_qubit_width == 0:
        wirecut_qubit_width = max_qubits
    # If wirecut qubit width is less than 2, return error since it's
    # meaningless to cut circuit into subcircuits with 1 or 0 qubit.
    elif wirecut_qubit_width < 2:
        err_msg = (
            f"wirecut qubit width is {wirecut_qubit_width} and should "
            f"be greater than 2"
        )
        return (
            format_error_results(
                driver, errors.JobEngineWirecutQubitLimitExceededError, err_msg
            ),
            driver,
            transpiler,
            None,
        )
    is_complete_reconstruction = True
    max_memory = 2 ** (num_qubits)
    if num_qubits > Constant.COMPLETE_RECONSTRUCTION_THRESHOLD:
        is_complete_reconstruction = False
        max_memory = Constant.DD_MAX_MEMORY
    # Step 1: Generate all subcircuits
    generation_started_at = time.perf_counter()
    try:
        original_subcircuits, subcircuits, cut_wire = (
            generate_all_variant_subcircuits_for_execute(
                max_subcircuit_width=wirecut_qubit_width,
                qasm=src_code,
                max_memory=max_memory,
                is_complete_reconstruction=is_complete_reconstruction,
            )
        )
    except Exception as e:
        err_msg = f"Generate all variant subcircuits failed: {str(e)}"
        return (
            format_error_results(
                driver, errors.JobEngineCircuitCuttingError, err_msg
            ),
            driver,
            transpiler,
            None,
        )
    generation_duration = time.perf_counter() - generation_started_at
    subcircuits_dict = getattr(cut_wire, "subcircuits_dict", None)
    variant_count = (
        sum(len(variants) for variants in subcircuits_dict.values())
        if isinstance(subcircuits_dict, dict)
        else len(subcircuits)
    )
    logger.info(
        f"Wirecut subcircuits generated: job_id={job_id}, "
        f"source_code_index={source_code_index}, "
        f"original_count={len(original_subcircuits)}, "
        f"variant_count={variant_count}, "
        f"executable_count={len(subcircuits)}, "
        f"num_cuts={getattr(cut_wire, 'num_cuts', 'unknown')}, "
        f"max_width={wirecut_qubit_width}, "
        f"duration_seconds={generation_duration:.6f}"
    )
    # Step 2: Execute all subcircuits
    result_cache = SubcircuitResultCache.from_job_info(job_info)
    sub_results = [None] * len(subcircuits)
    mapping_dict = None
    job_results = {
        "results": None,
        "num_qubits": num_qubits,
        "metadata": {"status": Constant.JOB_STATUS_COMPLETED},
        "profiling": {},
        "sub_results": None,
    }
    total_subcircuits = len(subcircuits)
    executed_count = 0
    cache_hit_count = 0
    execution_batch_started_at = time.perf_counter()
    uncached_indices = []
    src_sub_code_dict = {}
    for i in range(total_subcircuits):
        cached_result = result_cache.get(subcircuits[i], job_info)
        if cached_result is not None:
            cache_hit_count += 1
            logger.info(
                f"Wirecut subcircuit execution skipped: job_id={job_id}, "
                f"source_code_index={source_code_index}, "
                f"subcircuit={i + 1}/{total_subcircuits}, index={i}, "
                f"reason=result_cache_hit"
            )
            sub_results[i] = counts_to_probs(cached_result)
        else:
            uncached_indices.append(i)
            sub_source_code_index = f"{source_code_index}-{i}"
            src_sub_code_dict[job_id + sub_source_code_index] = subcircuits[i]

    supports_circuit_aggregation = (
        getattr(driver, "enable_circuit_aggregation", False) is True
    )
    supports_batch_submission = (
        getattr(driver, "enable_batch_submission", False) is True
    )
    if src_sub_code_dict and supports_batch_submission:
        max_batch_circuits = getattr(driver, "max_batch_circuits", 1)
        if (
            isinstance(max_batch_circuits, bool)
            or not isinstance(max_batch_circuits, int)
            or max_batch_circuits < 1
        ):
            max_batch_circuits = 1

        for batch_start in range(0, len(uncached_indices), max_batch_circuits):
            batch_indices = uncached_indices[
                batch_start : batch_start + max_batch_circuits
            ]
            logger.info(
                f"Wirecut subcircuit native batch execution started: "
                f"job_id={job_id}, source_code_index={source_code_index}, "
                f"batch_size={len(batch_indices)}"
            )
            batch_started_at = time.perf_counter()
            batch_data, preparation_error, batch_mapping = (
                _prepare_wirecut_batch_data(
                    batch_indices,
                    source_code_index,
                    src_sub_code_dict,
                    job_info,
                    driver,
                    transpiler,
                )
            )
            if preparation_error is not None:
                return (
                    preparation_error,
                    driver,
                    transpiler,
                    batch_mapping or mapping_dict,
                )
            if mapping_dict is None:
                mapping_dict = {}
            mapping_dict.update(batch_mapping)

            batch_run_results, _ = flow_run_driver_batch(
                job_info, driver, batch_data
            )
            err_msg = batch_run_results.get("error", None)
            if err_msg:
                return (
                    format_error_results(
                        driver, errors.JobEngineDriverRunError, err_msg
                    ),
                    driver,
                    transpiler,
                    mapping_dict,
                )

            batch_results = batch_run_results.get("results", None)
            if not isinstance(batch_results, list) or len(
                batch_results
            ) != len(batch_indices):
                err_msg = (
                    "Wirecut native batch result count does not match "
                    "submitted subcircuits"
                )
                return (
                    format_error_results(
                        driver, errors.JobEngineCircuitCuttingError, err_msg
                    ),
                    driver,
                    transpiler,
                    mapping_dict,
                )

            for i, batch_result in zip(batch_indices, batch_results):
                execution_status = batch_result["metadata"]["status"]
                if execution_status != Constant.JOB_STATUS_COMPLETED:
                    return batch_result, driver, transpiler, mapping_dict
                result = batch_result.get("results")
                if result is None:
                    err_msg = (
                        f"Wirecut subcircuit {i} completed without results"
                    )
                    return (
                        format_error_results(
                            driver,
                            errors.JobEngineCircuitCuttingError,
                            err_msg,
                        ),
                        driver,
                        transpiler,
                        mapping_dict,
                    )
                executed_count += 1
                result_cache.set(subcircuits[i], job_info, result)
                sub_results[i] = counts_to_probs(result)

            batch_duration = time.perf_counter() - batch_started_at
            logger.info(
                f"Wirecut subcircuit native batch result received: "
                f"job_id={job_id}, source_code_index={source_code_index}, "
                f"batch_size={len(batch_indices)}, "
                f"duration_seconds={batch_duration:.6f}"
            )
    elif src_sub_code_dict and supports_circuit_aggregation:
        logger.info(
            f"Wirecut subcircuit batch execution started: job_id={job_id}, "
            f"source_code_index={source_code_index}, "
            f"batch_size={len(src_sub_code_dict)}"
        )
        execution_started_at = time.perf_counter()
        job_results, driver, transpiler, mapping_dict = _run_code(
            source_code_index,
            src_sub_code_dict,
            job_info,
            driver,
            transpiler,
        )
        execution_duration = time.perf_counter() - execution_started_at
        execution_status = job_results["metadata"]["status"]
        if execution_status != Constant.JOB_STATUS_COMPLETED:
            logger.warning(
                f"Wirecut subcircuit batch execution failed: job_id={job_id}, "
                f"source_code_index={source_code_index}, "
                f"batch_size={len(src_sub_code_dict)}, "
                f"status={execution_status}, "
                f"duration_seconds={execution_duration:.6f}"
            )
            return job_results, driver, transpiler, mapping_dict

        if len(uncached_indices) == 1:
            batch_results = [job_results]
        else:
            batch_results = get_internal_aggregated_results(
                job_results, mapping_dict
            )
        if len(batch_results) != len(uncached_indices):
            err_msg = "Wirecut batch result count does not match subcircuits"
            return (
                format_error_results(
                    driver, errors.JobEngineCircuitCuttingError, err_msg
                ),
                driver,
                transpiler,
                mapping_dict,
            )

        for i, batch_result in zip(uncached_indices, batch_results):
            result = batch_result.get("results")
            if result is None:
                continue
            executed_count += 1
            result_cache.set(subcircuits[i], job_info, result)
            sub_results[i] = counts_to_probs(result)
        logger.info(
            f"Wirecut subcircuit batch result received: job_id={job_id}, "
            f"source_code_index={source_code_index}, "
            f"batch_size={len(src_sub_code_dict)}, "
            f"status={execution_status}, "
            f"duration_seconds={execution_duration:.6f}"
        )
    elif src_sub_code_dict:
        logger.info(
            f"Wirecut subcircuit individual execution started: "
            f"job_id={job_id}, source_code_index={source_code_index}, "
            f"count={len(src_sub_code_dict)}, "
            f"reason=driver_does_not_support_circuit_aggregation"
        )
        for i in uncached_indices:
            sub_source_code_index = f"{source_code_index}-{i}"
            sub_code_key = job_id + sub_source_code_index
            single_src_code_dict = {
                sub_code_key: src_sub_code_dict[sub_code_key]
            }
            logger.info(
                f"Wirecut subcircuit execution started: job_id={job_id}, "
                f"source_code_index={source_code_index}, "
                f"subcircuit={i + 1}/{total_subcircuits}, index={i}"
            )
            execution_started_at = time.perf_counter()
            job_results, driver, transpiler, mapping_dict = _run_code(
                sub_source_code_index,
                single_src_code_dict,
                job_info,
                driver,
                transpiler,
            )
            execution_duration = time.perf_counter() - execution_started_at
            execution_status = job_results["metadata"]["status"]
            if execution_status != Constant.JOB_STATUS_COMPLETED:
                logger.warning(
                    f"Wirecut subcircuit execution failed: job_id={job_id}, "
                    f"source_code_index={source_code_index}, "
                    f"subcircuit={i + 1}/{total_subcircuits}, index={i}, "
                    f"status={execution_status}, "
                    f"duration_seconds={execution_duration:.6f}"
                )
                return job_results, driver, transpiler, mapping_dict

            result = job_results.get("results")
            if result is None:
                err_msg = f"Wirecut subcircuit {i} completed without results"
                return (
                    format_error_results(
                        driver, errors.JobEngineCircuitCuttingError, err_msg
                    ),
                    driver,
                    transpiler,
                    mapping_dict,
                )

            executed_count += 1
            result_cache.set(subcircuits[i], job_info, result)
            sub_results[i] = counts_to_probs(result)
            logger.info(
                f"Wirecut subcircuit result received: job_id={job_id}, "
                f"source_code_index={source_code_index}, "
                f"subcircuit={i + 1}/{total_subcircuits}, index={i}, "
                f"status={execution_status}, "
                f"duration_seconds={execution_duration:.6f}"
            )
    execution_batch_duration = time.perf_counter() - execution_batch_started_at
    logger.info(
        f"Wirecut subcircuit execution completed: job_id={job_id}, "
        f"source_code_index={source_code_index}, "
        f"total_count={total_subcircuits}, "
        f"executed_count={executed_count}, "
        f"cache_hit_count={cache_hit_count}, "
        f"duration_seconds={execution_batch_duration:.6f}"
    )
    # Step 3: Reconstruct probability distribution
    try:
        prob, _ = reconstruct_probability_distribution_wire_cut(
            cut_wire,
            sub_results,
            is_complete_reconstruction=is_complete_reconstruction,
        )
    except Exception as e:
        err_msg = (
            f"Reconstruct subcircuits probability distribution "
            f"failed: {str(e)}"
        )
        return (
            format_error_results(
                driver, errors.JobEngineReconProbError, err_msg
            ),
            driver,
            transpiler,
            mapping_dict,
        )
    job_results["num_qubits"] = num_qubits
    job_results["results"] = probs_to_dict(prob)
    return job_results, driver, transpiler, mapping_dict


def attach_fidelity_benchmark(job_results, ideal_probabilities):
    """Attach probability fidelity benchmark to completed sampling results.

    Fidelity is optional and is calculated only when an ideal
    distribution is supplied. Invalid distributions do not discard an
    otherwise successful hardware result; the validation error is exposed in
    benchmark metadata instead.
    """
    if ideal_probabilities is None or not isinstance(job_results, dict):
        return job_results

    metadata = job_results.get("metadata")
    observed_results = job_results.get("results")
    if (
        not isinstance(metadata, dict)
        or metadata.get("status") != Constant.JOB_STATUS_COMPLETED
        or not isinstance(observed_results, dict)
    ):
        return job_results

    benchmark = metadata.setdefault("benchmark", {})
    try:
        fidelity = squared_bhattacharyya_coefficient(
            observed_results, ideal_probabilities
        )
    except ValueError as error:
        benchmark.setdefault("errors", {})["fidelity"] = str(error)
        logger.warning(f"Probability fidelity calculation skipped: {error}")
        return job_results

    benchmark.setdefault("metrics", {})[PROBABILITY_FIDELITY_METHOD] = fidelity
    errors = benchmark.get("errors")
    if isinstance(errors, dict):
        errors.pop("fidelity", None)
        if not errors:
            benchmark.pop("errors")
    return job_results


def counts_to_probs(count_dict):
    """Convert the quantum state count dictionary into a probability array.

    Args:
        count_dict (dict[str, int]): quantum state count dictionary.

    Returns:
        np.ndarray: Probability array sorted in binary order.
    """
    if not count_dict:
        return []
    first_key = next(iter(count_dict))
    n = len(first_key)
    total_states = 2**n
    probs = np.zeros(total_states)
    total_counts = sum(count_dict.values())
    if total_counts == 0:
        return probs
    for binary_str, count in count_dict.items():
        idx = int(binary_str, 2)
        probs[idx] = count / total_counts
    return probs


def probs_to_dict(prob_array):
    """Generic probability array to dictionary function.

    Args:
        prob_array (list): Probability list

    Returns:
        dict: Probability dictionary
    """
    if prob_array is None or len(prob_array) == 0:
        return {}
    n = len(prob_array)
    bits = 0
    while (1 << bits) < n:
        bits += 1
    if (1 << bits) != n:
        bits = max(bits, (n - 1).bit_length())
    result = {}
    for i, prob in enumerate(prob_array):
        if abs(prob) > 1e-12:
            binary_str = format(i, f"0{bits}b")
            result[binary_str] = float(prob)
    return result


def flow_parse(src_code_dict, transpiler, code_type):
    """Flow: parse.

    Args:
        src_code_dict: src_code_dict
        transpiler: transpiler
        code_type(str): code_type

    Returns:
        results, profiling_time
    """
    # record parse start_time
    parse_started_at = time.time()

    # parser
    parse_task = parse.submit(
        src_code_dict,
        transpiler,
        code_type,
        wait_for=[init_driver, init_transpiler],
    )
    parse_task_result = parse_task.result()
    parse_ended_at = time.time()
    parse_duration = parse_ended_at - parse_started_at
    parse_profiling = {
        "parse_started_at": parse_started_at,
        "parse_ended_at": parse_ended_at,
        "parse_duration": parse_duration,
    }
    return parse_task_result, parse_profiling


def flow_transpile(parsed_src_code, transpiler, driver):
    """Flow: transpile.

    Args:
        parsed_src_code: parsed_src_code
        transpiler: transpiler
        driver: driver

    Returns:
        results, profiling_time
    """
    # record transpile start_time
    transpile_started_at = time.time()

    # transpile codes
    transpile_task = transpile.submit(
        parsed_src_code,
        driver,
        transpiler,
        wait_for=[init_driver, init_transpiler, parse],
    )
    transpile_task_results = transpile_task.result()

    # record transpile end_time
    transpile_ended_at = time.time()
    transpile_duration = transpile_ended_at - transpile_started_at
    transpile_profiling = {
        "transpile_started_at": transpile_started_at,
        "transpile_ended_at": transpile_ended_at,
        "transpile_duration": transpile_duration,
    }
    return transpile_task_results, transpile_profiling


def flow_task_monitor(monitor_info):
    """Flow: task monitor.

    Args:
        monitor_info: monitor info
    """
    task_monitor.submit(monitor_info)


def _resolve_driver_task_timeout(driver):
    """Resolve a positive task timeout in seconds from the driver.

    Falls back to ``Constant.DEFAULT_JOB_WAIT_TIME`` when the driver is
    missing, the attribute is absent, or the configured value is not a
    positive number. This guarantees that the Prefect task framework
    always enforces a finite upper bound even if a vendor SDK ignores
    its own timeout parameter.
    """
    timeout = getattr(driver, "max_job_wait_time", None)
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        return Constant.DEFAULT_JOB_WAIT_TIME
    try:
        timeout = int(timeout)
    except (ValueError, OverflowError):
        return Constant.DEFAULT_JOB_WAIT_TIME
    if timeout <= 0:
        return Constant.DEFAULT_JOB_WAIT_TIME
    return timeout


def flow_run_driver(job_info, num_qubits, driver, data, transpiler=None):
    """Flow: run driver.

    Args:
        job_info: job info
        num_qubits: number of qubits
        driver: driver
        data: data
        transpiler: transpiler instance (for error mitigation calibration)

    Returns:
        results, profiling_time
    """
    # call run() in driver
    # record driver_run start_time
    driver_run_started_at = time.time()

    wait_for = [init_driver, transpile]

    # Enforce a Prefect task-level timeout derived from the device
    # config max_job_wait_time. This bounds the entire driver.run()
    # call at the framework layer, independent of whether the vendor
    # SDK honors its own timeout parameter.
    task_timeout = _resolve_driver_task_timeout(driver)
    logger.info(f"Driver max_job_wait_time: {task_timeout}")
    # ensure sdk timeouts gracefully before driver_run timeout, leave extra 60s
    _task_timeout = task_timeout + 60

    run_task = driver_run.with_options(timeout_seconds=_task_timeout).submit(
        job_info,
        driver,
        num_qubits,
        data,
        transpiler=transpiler,
        wait_for=wait_for,
    )

    try:
        run_task_results = run_task.result()
    except Exception as exc:
        # Prefect raises TaskRunTimeoutError (or TimeoutError on some
        # versions) when timeout_seconds is exceeded. Detect by class
        # name to remain compatible across Prefect releases.
        if type(exc).__name__ not in ("TaskRunTimeoutError", "TimeoutError"):
            raise
        job_id = job_info["data"]["job_id"]
        logger.error(
            f"driver_run task timed out after {task_timeout}s "
            f"(job_id={job_id})"
        )
        run_task_results = {
            "results": None,
            "metadata": {},
            "error": {
                "error": (
                    f"Driver run exceeded max_job_wait_time={task_timeout}s"
                ),
                "vendor_error_code": None,
                "vendor_error_message": None,
            },
        }

    # record driver_run end_time
    driver_run_ended_at = time.time()
    driver_run_duration = driver_run_ended_at - driver_run_started_at
    driver_run_profiling = {
        "driver_run_started_at": driver_run_started_at,
        "driver_run_ended_at": driver_run_ended_at,
        "driver_run_duration": driver_run_duration,
    }
    return run_task_results, driver_run_profiling


def flow_run_driver_batch(job_info, driver, data_list):
    """Submit a prepared circuit list through a driver's native batch API."""
    driver_run_started_at = time.time()
    wait_for = [init_driver, transpile]

    # Enforce a Prefect task-level timeout derived from the device
    # config max_job_wait_time, consistent with flow_run_driver.
    task_timeout = _resolve_driver_task_timeout(driver)
    # ensure sdk timeouts gracefully before driver_run timeout, leave extra 60s
    _task_timeout = task_timeout + 60

    run_task = driver_run_batch.with_options(
        timeout_seconds=_task_timeout
    ).submit(job_info, driver, data_list, wait_for=wait_for)

    try:
        run_task_results = run_task.result()
    except Exception as exc:
        if type(exc).__name__ not in ("TaskRunTimeoutError", "TimeoutError"):
            raise
        job_id = job_info["data"]["job_id"]
        logger.error(
            f"driver_run_batch task timed out after {task_timeout}s "
            f"(job_id={job_id})"
        )
        run_task_results = {
            "results": None,
            "error": ValueError(
                f"Driver batch run exceeded max_job_wait_time={task_timeout}s"
            ),
        }

    driver_run_ended_at = time.time()
    driver_run_profiling = {
        "driver_run_started_at": driver_run_started_at,
        "driver_run_ended_at": driver_run_ended_at,
        "driver_run_duration": driver_run_ended_at - driver_run_started_at,
    }
    return run_task_results, driver_run_profiling


def format_run_results(driver, job_id, data_index):
    """Format run results.

    Args:
        driver: driver
        job_id: job id
        data_index: data index

    Returns:
        formatted results
    """
    results = None
    ended_at = None
    job_status = None
    driver_results_fetch_mode = None

    if driver:
        driver_results_fetch_mode = driver.results_fetch_mode

    job_results = {
        "results": None,
        "metadata": {
            "results_fetch_mode": driver_results_fetch_mode,
            "status": None,
            "ended_at": None,
        },
        "error": None,
    }

    if driver_results_fetch_mode == Constant.RESULTS_FETCH_MODE_SYNC:
        # sync mode: get results immediately
        results = driver.get_results(job_id, data_index)
        raw_results = driver.get_raw_results(job_id, data_index)
        job_status = Constant.JOB_STATUS_COMPLETED
        ended_at = Library.get_current_datetime().isoformat()
        machine_profiling = driver.get_machine_profiling(job_id, data_index)
        optimized_circuit = driver.get_optimized_circuit()
    elif driver_results_fetch_mode == Constant.RESULTS_FETCH_MODE_ASYNC:
        # async mode: get results in the async set-job-results call
        job_status = Constant.JOB_STATUS_RUNNING

    job_results["results"] = results
    if raw_results:
        job_results["raw_results"] = raw_results
    if optimized_circuit:
        job_results["metadata"]["optimized_source_code"] = optimized_circuit
    job_results["metadata"]["status"] = job_status
    job_results["metadata"]["ended_at"] = ended_at
    job_results["machine_profiling"] = machine_profiling
    return job_results


def format_error_results(
    driver, err_cls, err_msg, vendor_error_code=None, vendor_error_message=None
):
    """Format error results.

    Args:
        driver: driver
        err_cls: error class
        err_msg: error message
        vendor_error_code: vendor error code
        vendor_error_message: vendor error message

    Returns:
        formatted error results
    """
    driver_results_fetch_mode = None

    if driver:
        driver_results_fetch_mode = driver.results_fetch_mode

    job_results = {
        "results": None,
        "metadata": {
            "results_fetch_mode": driver_results_fetch_mode,
            "status": None,
            "ended_at": None,
        },
        "profiling": {},
        "error": None,
    }

    err = err_cls(
        err_msg,
        vendor_error_code=vendor_error_code,
        vendor_error_message=vendor_error_message,
    )
    job_results["metadata"]["status"] = Constant.JOB_STATUS_FAILED
    job_results["metadata"]["ended_at"] = (
        Library.get_current_datetime().isoformat()
    )
    job_results["error"] = {
        "code": err.get_error_code(),
        "message": err.get_err_msgs(),
    }
    vendor_error_code = err.get_vendor_error_code()
    if vendor_error_code:
        job_results["error"]["vendor_error_code"] = vendor_error_code

    vendor_error_message = err.get_vendor_err_msgs()
    if vendor_error_message:
        job_results["error"]["vendor_error_message"] = vendor_error_message

    driver_name = "Unknown driver"
    if driver:
        driver_name = driver.name
    logger.error(f"{err.get_err_msgs()} [{driver_name}]")
    return job_results
