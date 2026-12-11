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

import re
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import numpy as np
from loguru import logger
from lqcloud import LQCloudProvider
from lqcloud.sequence import Sequence, gate
from schema import And, Optional, Or, Schema

from wy_qcos.common.cmss.qasm_converter import QasmConverter
from wy_qcos.common.constant import Constant, HttpMethod
from wy_qcos.common.errors import BaseException
from wy_qcos.common.library import _s, Library
from wy_qcos.device.device import Device
from wy_qcos.common.cmss.quantum_circuit import QuantumCircuit as QCircuit
from wy_qcos.driver.driver_pulse_base import DriverPulseBase
from wy_qcos.transpiler.high_performance import BaseOperation, OperationType


class DriverLqMQ02Pulse(DriverPulseBase):
    """逻辑比特 MQ02 超导脉冲驱动.

    Logical Qubit MQ02 pulse driver
    https://cloud.logicalqubit.com.
    """

    def __init__(self) -> None:
        super().__init__()
        self.vendor_name = "逻辑比特"
        self.deprecated = False
        self.backend = None
        self.provider = None
        self.qpu_name = None
        self.url = None
        self.token = None
        self.version = "0.0.1"
        self.alias_name = "逻辑比特 MQ02 超导脉冲驱动"
        self.description = "逻辑比特 MQ02 超导脉冲驱动"
        self.transpiler = Constant.TRANSPILER_CMSS
        self.tech_type = Constant.TECH_TYPE_SUPERCONDUCTING
        self.supported_basis_gates = [
            Constant.SINGLE_QUBIT_GATE_H,
            Constant.SINGLE_QUBIT_GATE_I,
            Constant.SINGLE_QUBIT_GATE_P,
            Constant.SINGLE_QUBIT_GATE_R,
            Constant.SINGLE_QUBIT_GATE_RX,
            Constant.SINGLE_QUBIT_GATE_RY,
            Constant.SINGLE_QUBIT_GATE_S,
            Constant.SINGLE_QUBIT_GATE_SDG,
            Constant.SINGLE_QUBIT_GATE_SX,
            Constant.SINGLE_QUBIT_GATE_SXDG,
            Constant.SINGLE_QUBIT_GATE_T,
            Constant.SINGLE_QUBIT_GATE_TDG,
            Constant.SINGLE_QUBIT_GATE_U,
            Constant.SINGLE_QUBIT_GATE_U1,
            Constant.SINGLE_QUBIT_GATE_U2,
            Constant.SINGLE_QUBIT_GATE_U3,
            Constant.SINGLE_QUBIT_GATE_X,
            Constant.SINGLE_QUBIT_GATE_Y,
            Constant.SINGLE_QUBIT_GATE_Z,
            Constant.SINGLE_QUBIT_GATE_RZ,
            Constant.TWO_QUBIT_GATE_CX,
        ]
        self.supported_transpilers = [
            Constant.TRANSPILER_DUMMY,
            Constant.TRANSPILER_CMSS,
            Constant.TRANSPILER_HIGH_PERFORMANCE_CMSS,
        ]
        self.enable_circuit_aggregation = False
        self.enable_batch_submission = True
        self.optimized_circuit = None
        self.max_qubits = 17
        # task stages and percentages
        self.task_stages = {
            self.TASK_STAGE_START: 0,
            self.TASK_STAGE_INIT: 10,
            self.TASK_STAGE_SUBMIT_TASK: 20,
            self.TASK_STAGE_WAIT_TASK: 30,
            self.TASK_STAGE_GET_RESULTS: 95,
            self.TASK_STAGE_COMPLETE: 100,
        }
        self.enable_device_monitor = True
        # input constrains for scheduling
        self.input_constrains["job_shots"] = Schema(
            And(
                int,
                lambda x: 1 <= x <= 50000,  # min: 1, max: 50000
            )
        )
        # transpiler_option schema for specific driver
        # enable_mapping: only true is allowed
        self.transpiler_options_schema["enable_mapping"] = (
            Optional("enable_mapping", default=True),
            True,
        )

    def init_driver(self):
        """Init driver."""
        extra_configs = self.get_configs()
        self.token = extra_configs.get("token", "")
        self.url = extra_configs.get("url", "")
        self.qpu_name = extra_configs.get("chip_name", "")
        self.provider = LQCloudProvider(
            api_key=self.token,
            url=self.url,
        )
        self.set_device_status(Device.DEVICE_STATUS_ONLINE)

    def close_driver(self):
        """Close driver."""

    def cancel(self, job_id):
        """Cancel running job in driver.

        Driver should clean up any resources of the job

        Args:
            job_id: job ID
        """
        logger.info(f"Cancel job: job_id: {job_id}")

    def update_driver_options(self, driver_options):
        """Update driver options.

        Args:
            driver_options: new driver options
        """
        self.driver_options.update(driver_options)

    def fetch_configs(self):
        """Fetch configs."""
        extra_configs = self.get_configs()
        self.token = extra_configs.get("token", "")
        self.url = extra_configs.get("url", "")
        self.qpu_name = extra_configs.get("chip_name", "")
        try:
            self.provider = LQCloudProvider(
                api_key=self.token,
                url=self.url,
            )
            self.backend = self.provider.get_backend(self.qpu_name)
        except Exception as e:
            raise ValueError(f"Logical_qubit exception: {e}") from e

    def validate_driver_configs(self, configs):
        """Validate driver configs.

        Args:
            configs: configs dictionary

        Returns:
            success or fail, err_msg
        """
        success = True
        err_msg = None

        driver_config_schema = {
            "token": str,
            "chip_name": str,
            "url": str,
            "transpiler": {
                "qpu_configs": {
                    "qubits": int,
                    "coupler_map": {str: [str]},
                    "readout_error": {str: Or(float, int)},
                    "coupler_error": {str: Or(float, int)},
                }
            },
        }
        _success, err_msgs = Library.validate_schema(
            configs, driver_config_schema, ignore_extra_keys=True
        )
        if not _success:
            _err_msg = "\n".join(err_msgs)
            err_msg = f"driver config file error: {_err_msg}"
            success = False

        return success, err_msg

    def convert_code_to_qasm(
        self, num_qubits: int, src_code: str, transpile_results
    ):
        """Convert code.

        Args:
            num_qubits: num qubits
            src_code: src code
            transpile_results: transpile results

        Returns:
            converted code
        """
        if transpile_results is None or len(transpile_results) == 0:
            return src_code

        if not isinstance(transpile_results, list):
            return src_code

        for op in transpile_results:
            if not isinstance(op, BaseOperation):
                return src_code

        circ = QCircuit(num_qubits)
        circ.append_operations(transpile_results)
        converter = QasmConverter(circ)
        qasm_code = converter.to_qasm2()
        return qasm_code

    @staticmethod
    def _gate_parameters(gate_name, parameters, expected):
        """Validate and return finite numeric gate parameters."""
        if len(parameters) != expected:
            raise ValueError(
                f"gate '{gate_name}' expects {expected} parameter(s), "
                f"got {len(parameters)}"
            )
        values = tuple(float(value) for value in parameters)
        if not all(np.isfinite(value) for value in values):
            raise ValueError(f"gate '{gate_name}' parameters must be finite")
        return values

    @staticmethod
    def _apply_virtual_z(seq, qubit, phase):
        """Apply a zero-duration Z rotation in the software frame."""
        gate.virtual_z(seq, qubit, phase=phase)

    def _apply_u_gate(self, seq, qubit, start, theta, phi, lam):
        """Apply U(theta, phi, lambda) with one DRAG pulse at most.

        U(theta, phi, lambda) is, up to global phase,
        RZ(phi) RY(theta) RZ(lambda). The two RZ rotations are virtual,
        leaving only one calibrated arbitrary-angle XY pulse.
        """
        self._apply_virtual_z(seq, qubit, lam)
        start = gate.phased_x(
            seq, qubit, start=start, theta=theta, phi=np.pi / 2
        )
        self._apply_virtual_z(seq, qubit, phi)
        return start

    def apply_gate(
        self, gate_name, seq, qubit, start, theta=0.0, parameters=None
    ):
        """Append a supported single-qubit gate to a pulse sequence.

        Args:
            gate_name: gate name
            seq: Sequence
            qubit: qubit parms
            start: start time
            theta: backward-compatible parameter for one-parameter gates
            parameters: complete gate parameter sequence

        Returns:
            end times
        """
        gate_name = gate_name.lower()
        parameter_counts = {
            "p": 1,
            "r": 2,
            "rx": 1,
            "ry": 1,
            "rz": 1,
            "u": 3,
            "u1": 1,
            "u2": 2,
            "u3": 3,
        }
        if parameters is None:
            parameters = (theta,) if gate_name in parameter_counts else ()
        parameters = self._gate_parameters(
            gate_name, parameters, parameter_counts.get(gate_name, 0)
        )

        if gate_name in ("id", "i"):
            return start
        if gate_name == "x":
            return gate.xy_gate(
                seq, qubit, start=start, phase=0.0, gate_name="pi"
            )
        if gate_name == "y":
            return gate.xy_gate(
                seq, qubit, start=start, phase=np.pi / 2, gate_name="pi"
            )
        if gate_name == "z":
            self._apply_virtual_z(seq, qubit, np.pi)
            return start
        if gate_name == "s":
            self._apply_virtual_z(seq, qubit, np.pi / 2)
            return start
        if gate_name == "sdg":
            self._apply_virtual_z(seq, qubit, -np.pi / 2)
            return start
        if gate_name == "t":
            self._apply_virtual_z(seq, qubit, np.pi / 4)
            return start
        if gate_name == "tdg":
            self._apply_virtual_z(seq, qubit, -np.pi / 4)
            return start
        if gate_name in ("p", "rz", "u1"):
            self._apply_virtual_z(seq, qubit, parameters[0])
            return start
        if gate_name in ("sx", "sxdg"):
            phase = 0.0 if gate_name == "sx" else np.pi
            return gate.xy_gate(
                seq, qubit, start=start, phase=phase, gate_name="pih"
            )
        if gate_name in ("rx", "ry"):
            phase = 0.0 if gate_name == "rx" else np.pi / 2
            return gate.phased_x(
                seq,
                qubit,
                start=start,
                theta=parameters[0],
                phi=phase,
            )
        if gate_name == "r":
            return gate.phased_x(
                seq,
                qubit,
                start=start,
                theta=parameters[0],
                phi=parameters[1],
            )
        if gate_name == "u2":
            return self._apply_u_gate(
                seq,
                qubit,
                start,
                np.pi / 2,
                parameters[0],
                parameters[1],
            )
        if gate_name in ("u", "u3"):
            return self._apply_u_gate(seq, qubit, start, *parameters)
        if gate_name == "h":
            self._apply_virtual_z(seq, qubit, np.pi / 2)
            start = gate.xy_gate(
                seq, qubit, start=start, phase=0.0, gate_name="pih"
            )
            self._apply_virtual_z(seq, qubit, np.pi / 2)
            return start
        raise ValueError(f"unsupported pulse gate: {gate_name}")

    def convert_code(self, transpile_results, phys_to_logical):
        """Convert code.

        Args:
            transpile_results: transpile results
            phys_to_logical: phys to logical

        Returns:
            converted code
        """
        params = self.backend.get_qpu_params(refresh=True)
        seq = Sequence()
        qubit_end_times = {}
        measure_qubits = {}
        for operation in transpile_results:
            gate_name = operation.name.lower()
            targets = list(operation.targets)
            if gate_name == "measure":
                if len(targets) != 1:
                    raise ValueError("measure expects exactly one qubit")
                qubit_id = targets[0]
                measure_qubits.setdefault(qubit_id, params.qubit(qubit_id))
                continue
            if (
                operation.operation_type
                == OperationType.DOUBLE_QUBIT_OPERATION
                or operation.operation_type == 2
                or len(targets) != 1
            ):
                raise ValueError(
                    f"pulse gate '{gate_name}' on {len(targets)} qubits is "
                    "not supported by lqcloud.sequence 0.5.0"
                )

            qubit_id = targets[0]
            start = qubit_end_times.get(qubit_id, 0.0)
            qubit_end_times[qubit_id] = self.apply_gate(
                gate_name,
                seq,
                params.qubit(qubit_id),
                start,
                parameters=tuple(operation.arg_value),
            )

        # Independent qubits are scheduled in parallel. All readout pulses
        # start together after the latest drive pulse instead of serialising
        # one long readout window per qubit.
        measure_start = max(qubit_end_times.values(), default=0.0)
        for qubit in measure_qubits.values():
            gate.measure_ring_flattop(seq, qubit, start=measure_start)
        return seq

    def get_device_info(self):
        """Get device info.

        Returns:
            device info
        """
        try:
            self.backend = self.provider.get_backend(self.qpu_name)
            cfg = self.backend.refresh_config(clear_provider_cache=True)
            return True, None, cfg
        except Exception as e:
            return False, str(e) if str(e) else "request failed", None

    @staticmethod
    def _phys_to_logical(final_layout):
        """Convert one transpiled circuit layout for LQCloud measurement."""
        if not isinstance(final_layout, dict) or not final_layout:
            raise ValueError("final_layout_dict is required")
        layout = next(iter(final_layout.values()))
        return {
            int(physical): int(logical) for logical, physical in layout.items()
        }

    @staticmethod
    def _machine_profiling(results):
        """Extract QCOS machine profiling fields from an LQCloud result."""
        metadata = getattr(results, "metadata", {}) or {}
        machine_profiling = {}
        machine_started_at = metadata.get("started_at", None)
        if machine_started_at:
            machine_started_at = datetime.fromisoformat(machine_started_at)
            dt_utc = machine_started_at.replace(tzinfo=timezone.utc)
            dt_beijing = dt_utc.astimezone(ZoneInfo("Asia/Shanghai"))
            machine_profiling["machine_started_at"] = dt_beijing.timestamp()

        result_metadata = metadata.get("result", {}).get("metadata", None)
        if result_metadata:
            machine_ended_at = result_metadata.get("date", None)
            if machine_ended_at:
                machine_ended_at = machine_ended_at.rstrip("Z")
        else:
            machine_ended_at = metadata.get("completed_at", None)
        if machine_ended_at:
            machine_ended_at = datetime.fromisoformat(machine_ended_at)
            if result_metadata:
                dt_beijing = machine_ended_at.replace(
                    tzinfo=ZoneInfo("Asia/Shanghai")
                )
            else:
                dt_utc = machine_ended_at.replace(tzinfo=timezone.utc)
                dt_beijing = dt_utc.astimezone(ZoneInfo("Asia/Shanghai"))
            machine_profiling["machine_ended_at"] = dt_beijing.timestamp()

        machine_duration = metadata.get("execution_time", None)
        if machine_duration:
            machine_profiling["machine_duration"] = float(machine_duration)
        return machine_profiling

    def fetch_running_info(self):
        """Fetch running info.

        Returns:
            remote device running info
        """
        success, err_msg, cfg = self.get_device_info()
        device_running_info = {}
        if not success:
            logger.warning(f"Failed to get device info: {err_msg}")
            device_running_info["status"] = Device.DEVICE_STATUS_DISCONNECTED
            device_running_info["details"] = {}
            return device_running_info

        fidelity_2q_values_list = []
        for qubit in cfg["properties"]["coupler_metrics"]:
            qubit_couple = qubit.get("qubits")
            double_qubit_fidelity = qubit.get("cz_fidelity")
            qubits_data = {
                "qubits": qubit_couple,
                "cz_fidelity": double_qubit_fidelity,
            }
            fidelity_2q_values_list.append(qubits_data)

        fidelity_1q_values_list = []
        for qubit in cfg["properties"]["qubit_metrics"]:
            idx = qubit.get("id")
            single_fidelity = qubit.get("xeb_fidelity", 0.0)
            t1_time = qubit.get("t1", 0.0)
            t2_time = qubit.get("t2", 0.0)
            t2_star_time = qubit.get("t2_star", 0.0)
            readout_fidelity_0 = qubit.get("measure_f0", 0.0)
            readout_fidelity_1 = qubit.get("measure_f1", 0.0)
            qubit_data = {
                "qubit_id": idx,
                "xeb_fidelity": single_fidelity,
                "t1": t1_time,
                "t2": t2_time,
                "t2_star": t2_star_time,
                "readout_fidelity_0": readout_fidelity_0,
                "readout_fidelity_1": readout_fidelity_1,
            }
            fidelity_1q_values_list.append(qubit_data)

        device_running_info["details"] = {}
        device_running_info["details"]["calibration"] = {}
        qpu_update_time = cfg["properties"].get("last_update", None)
        if qpu_update_time:
            # Support both the legacy "YYYY-MM-DD HH:MM:SS" local time
            # and ISO 8601 with timezone, e.g.
            # "2026-11-30T07:19:18.106797+00:00".
            dt_obj = datetime.fromisoformat(
                qpu_update_time.replace("Z", "+00:00")
            )
            result = Library.to_iso(dt_obj.timestamp())
            if "." not in result:
                result = result + ".000000"
            device_running_info["details"]["calibration"][
                "last_updated_at"
            ] = result

        api_key = self.token
        headers = {
            "X-API-Key": api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        url = f"{self.url}/api/v1/qpus/queue-stats"
        status_code, reason, text, response_obj = Library.call_http_api(
            url, method=HttpMethod.GET, headers=headers, verify_ssl=True
        )
        data = response_obj.json()
        queued = (data.get(self.qpu_name)).get("queued")
        running = (data.get(self.qpu_name)).get("running")
        total = (data.get(self.qpu_name)).get("total_pending")

        vendor_job_count = {
            "queued": queued,
            "running": running,
            "total": total,
        }
        available_qubits = cfg.get("qubits")
        device_running_info["available_qubits"] = available_qubits

        status = cfg.get("status", "offline")
        if status == "active":
            device_running_info["status"] = Device.DEVICE_STATUS_ONLINE
        elif status == "maintenance":
            device_running_info["status"] = Device.DEVICE_STATUS_MAINTAIN
        else:
            device_running_info["status"] = Device.DEVICE_STATUS_OFFLINE
        device_running_info["details"]["calibration"]["qubit_metrics"] = (
            fidelity_1q_values_list
        )
        device_running_info["details"]["calibration"]["coupler_metrics"] = (
            fidelity_2q_values_list
        )
        device_running_info["details"]["vendor_job_count"] = vendor_job_count
        return device_running_info

    def run(
        self, job_id, num_qubits, data, data_type, shots=1, qec_options=None
    ):
        """Run job.

        Args:
            job_id: job ID
            num_qubits: number of qubits
            data: data
            data_type: data type
            shots: shots (Default value = 1)
            qec_options: qec options
        """
        # pylint: disable=duplicate-code
        data_index = data["index"]
        logger.info(
            f"job_id: {job_id}, shots: {shots}, num_qubits: {num_qubits}, "
            f"data_type: {data_type}, data: {data}"
        )
        src_code = data["source_code"]
        final_layout = data["final_layout_dict"]
        if final_layout is None:
            err = {
                "error_message": "please enable mapping.",
                "vendor_error_code": None,
                "vendor_error_message": None,
            }
            raise ValueError(err)
        phys_to_logical = self._phys_to_logical(final_layout)

        self.set_progress_by_task(self.TASK_STAGE_START)
        self.set_device_status(Device.DEVICE_STATUS_BUSY)

        # 1. Convert code
        logger.info("1. convert code")
        self.set_progress_by_task(self.TASK_STAGE_VALIDATING)
        transpile_results = data["transpile_results"]
        final_code = self.convert_code(transpile_results, phys_to_logical)

        # 2. Submit task
        logger.info("2. submit task")
        self.set_progress_by_task(self.TASK_STAGE_SUBMIT_TASK)
        success, err_cls, task = self.submit_task(final_code, shots)
        if not success:
            vendor_error_code, vendor_error_message = (
                self.convert_error_message(err_cls)
            )
            error_msg = "failed to submit task"
            vendor_error_code = vendor_error_code
            vendor_error_message = vendor_error_message
            raise BaseException(
                error_msg,
                vendor_error_code=vendor_error_code,
                vendor_error_message=vendor_error_message,
            )

        # 3. Wait task results
        logger.info("3. wait task results")
        self.set_progress_by_task(self.TASK_STAGE_WAIT_TASK)
        success, err_cls, _results = self.get_task_results(task)
        if not success:
            vendor_error_code, vendor_error_message = (
                self.convert_error_message(err_cls)
            )
            error_msg = "failed to get task result"
            vendor_error_code = vendor_error_code
            vendor_error_message = vendor_error_message
            raise BaseException(
                error_msg,
                vendor_error_code=vendor_error_code,
                vendor_error_message=vendor_error_message,
            )

        # 4. Get task results
        logger.info("4. get task results")
        self.set_progress_by_task(self.TASK_STAGE_GET_RESULTS)
        results = self.convert_results(_results)
        optimization = self.convert_code_to_qasm(
            num_qubits, src_code, transpile_results
        )

        machine_profiling = self._machine_profiling(_results)

        # set results
        enable_raw_results = self.driver_options.get(
            "enable_raw_results", False
        )
        raw_results = None
        if enable_raw_results:
            raw_results = _results.metadata
        self.set_results(
            job_id,
            data_index,
            results=results,
            raw_results=raw_results,
            result_type=Constant.RESULT_TYPE_SAMPLING,
            machine_profiling=machine_profiling,
        )
        self.set_optimized_circuit(optimization)
        # 5. Save results and set driver status to ONLINE
        self.set_device_status(Device.DEVICE_STATUS_ONLINE)

    def submit_task(self, qc, shots):
        """Submit task.

        Args:
            qc: task info
            shots: circuit shots

        Returns:
            task
        """
        try:
            task = self.backend.run_sequence(
                qc,
                shots=shots,
            )
            return True, None, task
        except Exception as e:
            return False, e, None

    def get_task_results(self, task):
        """Get task results.

        Args:
            task: task
        Returns:
            success, response
        """
        success = False
        try:
            result = task.result(
                timeout=self.max_job_wait_time, wait=self.job_query_interval
            )
            if result:
                success = True
            return success, None, result
        except Exception as e:
            return success, e, None

    def convert_results(self, results):
        """Convert results.

        Args:
            results: task results

        Returns:
            converted task results
        """
        dict_result = results.get_counts()
        if isinstance(dict_result, list):
            return [
                {key: value for key, value in counts.items() if value != 0}
                for counts in dict_result
            ]
        cleaned_dict_result = {k: v for k, v in dict_result.items() if v != 0}
        cleaned_dict_result = {
            k: v for k, v in cleaned_dict_result.items() if "2" not in k
        }
        return cleaned_dict_result

    def set_optimized_circuit(self, optimized_circuit):
        """Set optimized circuit.

        Args:
            optimized_circuit: the optimized circuit
        """
        self.optimized_circuit = optimized_circuit

    def get_optimized_circuit(self):
        """Get optimized circuit.

        Returns:
            optimized_circuit
        """
        return self.optimized_circuit

    def convert_error_message(self, err):
        """Convert errors.

        Returns:
            Converted errors
        """
        errors_mapping = {
            "validation_error": "提交内容不合法，请修改线路参数。",
            "config_error": "QPU配置数据缺失，请联系管理员。",
            "hardware_error": "QPU运行发生错误，请稍后重试。",
            "readout_error": "读出信号后处理失败，请稍后重试。",
            "timeout_error": "单次任务在QPU侧执行超时，请稍后重试。",
            "internal_error": "未归类的异常。",
            "actor_unavailable": "测控进程暂时失联，请稍后重试。",
            "dispatch_busy": "QPU队列已满，下发被拒，请稍后重试。",
            "dispatch_network": "任务下发时网络错误，请稍后重试。",
            "dispatch_timeout": "下发任务超时，请稍后重试。",
            "dispatch_validation": "QPU拒绝了这个任务，请修改线路参数。",
            "dispatch_unknown": "下发阶段未归类异常。",
            "poll_network": "轮询任务状态时出错，请稍后重试。",
            "poll_timeout": "轮询任务状态时出错，请稍后重试。",
            "poll_http_error": "轮询任务状态时出错，请稍后重试。",
            "poll_unknown": "轮询任务状态时出错，请稍后重试。",
            "job_lost": "任务在 QPU上已过期或丢失，请重新提交任务。",
            "qpu_unreachable": "QPU连续多次不可达，请稍后重试。",
            "qpu_unavailable": "QPU切到下线/维护，在途任务失败，请等待恢复。",
        }
        errors_code_mapping = {
            400: "shots 参数超出允许范围或QPU不可用。",
            402: "无法提交任务，请联系管理员。",
            409: "前一次相同Idempotency-Key的请求仍在处理，请稍后重试。",
            413: "Command payload 过大，请拆分批次。",
            429: "提交过于频繁或活跃任务数过多，请稍后重试。",
            503: "任务队列暂时不可用，请稍后重试。",
        }
        message = str(err)
        http_code = None
        pattern = _s(r"HTTP\s*(\d+)")
        match = re.search(pattern, message)
        if match:
            http_code = int(match.group(1))
            if http_code in errors_code_mapping:
                message = errors_code_mapping[http_code]
            return http_code, message

        if err.error_type in errors_mapping:
            message = errors_mapping[err.error_type]
        return http_code, message
