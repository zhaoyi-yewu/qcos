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
import logging
import tempfile

from schema import Optional

from wy_qcos.common.constant import Constant
from wy_qcos.common.library import Library
from wy_qcos.device.device import Device
from wy_qcos.common.cmss.measure import Measure

logger = logging.getLogger(__name__)


class DriverBase:
    """Quantum Computer base driver."""

    # Data types
    DATA_TYPE_GATE_SEQUENCE = "gate_sequence"
    DATA_TYPE_QUBO = "qubo"
    DATA_TYPE_QASM2 = "qasm2"
    DATA_TYPE_QASM3 = "qasm3"
    DATA_TYPES = [
        DATA_TYPE_GATE_SEQUENCE,
        DATA_TYPE_QUBO,
        DATA_TYPE_QASM2,
        DATA_TYPE_QASM3,
    ]

    # TASK STAGES
    TASK_STAGE_START = "start"
    TASK_STAGE_INIT = "init"
    TASK_STAGE_LOADING = "loading"
    TASK_STAGE_VALIDATING = "validating"
    TASK_STAGE_USER_AUTHENTICATION = "user_authentication"
    TASK_STAGE_CHECK_DEVICE_STATUS = "check_device_status"
    TASK_STAGE_COMPILE = "compile"
    TASK_STAGE_UPLOAD_FILE = "upload_file"
    TASK_STAGE_PREPARE_DATA = "prepare_data"
    TASK_STAGE_SUBMIT_TASK = "submit_task"
    TASK_STAGE_WAIT_TASK = "wait_task"
    TASK_STAGE_GET_RESULTS = "get_results"
    TASK_STAGE_COMPLETE = "complete"

    # http request headers
    default_headers = {
        "accept": "application/json, text/plain, */*",
        "accept-language": "zh-CN",
    }
    auth_headers = {
        "accept": "application/json, text/plain, */*",
        "accept-language": "zh-CN",
        "Authorization": None,
    }

    temp_driver_dir = f"/{tempfile.gettempdir()}/qcos/drivers/"

    def __init__(self):
        # driver version
        self.version = "unknown"
        # debug
        self.debug = False
        # driver name
        self.name = self.__class__.__name__
        # driver alias name
        self.alias_name = None
        # description
        self.description = None
        # device vendor name
        self.vendor_name = None
        # whether the driver is deprecated
        self.deprecated = False
        # module name
        self._module_name = None
        # package path list
        self._package_paths = None
        # class name
        self._class_name = None
        # transpiler type
        self.transpiler = Constant.TRANSPILER_CMSS
        # supported code types
        self.supported_code_types = []
        # quantum computer technology type
        self.tech_type = Constant.TECH_TYPE_NONE
        # enable circuit aggregation or not
        self.enable_circuit_aggregation = False
        # enable native multi-circuit submission or not. This is distinct from
        # circuit aggregation: batch submission keeps circuits independent and
        # sends them to the backend in one request.
        self.enable_batch_submission = False
        self.max_batch_circuits = 1
        # max number of qubits
        self.max_qubits = 0
        # available number of qubits.
        # This value may vary according to the status of quantum hardware
        self.available_qubits = -1
        # supported basis gates
        self.supported_basis_gates = None
        # supported transpilers
        self.supported_transpilers = []
        # enable device monitor
        self.enable_device_monitor = False
        # enable device manager
        self.enable_device_mgr = False
        # task stage to track progress
        # task stages and percentages
        self.task_stages = {
            self.TASK_STAGE_START: 0,
            self.TASK_STAGE_WAIT_TASK: 50,
            self.TASK_STAGE_COMPLETE: 100,
        }

        # job runtime data
        self.job_runtime_data = {
            "run_progress": 0,
            "device_status": Device.DEVICE_STATUS_UNKNOWN,
            "configs": {},
            # results from run(): fetches the results from quantum computer
            # format: {JOB_ID: {"results": RESULTS}}
            "results": {},
            "raw_results": {},
            # format: {JOB_ID: {"machine_profiling": MACHINE_PROFILING}}
            "machine_profiling": {},
        }

        # measurement results fetch mode
        self.results_fetch_mode = Constant.RESULTS_FETCH_MODE_SYNC
        # default data type in run()
        self.default_data_type = DriverBase.DATA_TYPE_GATE_SEQUENCE
        # driver_options
        self.driver_options = {
            "max_qubits": 10,
            "enable_wirecut": False,
            "wirecut_qubit_width": 0,
            "max_job_wait_time": None,
            "job_query_interval": None,
            "compute_fidelity": False,
            "enable_raw_results": False,
            "compiler": None,
            "target_qubits": [],
            "qes": {
                "dynamical_decoupling": {
                    "enable": False,
                },
            },
            "qem": {
                "readout_error": {
                    "enable": False,
                },
            },
        }
        # driver_options schema
        self.driver_options_schema = {
            Optional("sleep"): int,
            Optional("enable_wirecut"): bool,
            Optional("wirecut_qubit_width"): int,
            Optional("max_job_wait_time"): int,
            Optional("job_query_interval"): int,
            Optional("compute_fidelity"): bool,
            Optional("enable_raw_results"): bool,
            Optional("compiler"): str,
            Optional("target_qubits"): list,
            Optional("qes"): {
                Optional("dynamical_decoupling"): {
                    Optional("enable"): bool,
                }
            },
            Optional("qem"): {
                Optional("readout_error"): {
                    Optional("enable"): bool,
                }
            },
        }
        self.driver_options_metadata = {
            "sleep": {
                "alias_name": "执行休眠时间",
                "description": (
                    "控制驱动执行流程中的休眠时长，适用于支持该参数的驱动。"
                ),
            },
            "enable_wirecut": {
                "alias_name": "启用线路拆分",
                "description": (
                    "是否按驱动能力自动拆分量子线路，"
                    "与作业通用选项同名时以驱动字段为准。"
                ),
            },
            "wirecut_qubit_width": {
                "alias_name": "拆分比特宽度",
                "description": (
                    "指定线路拆分后的目标比特宽度，"
                    "实际可用范围受设备和线路规模限制。"
                ),
                "field_constraints": {
                    "runtime": {
                        "minimum": 2,
                        "custom": [
                            {
                                "when": "启用线路拆分",
                                "rule": (
                                    "宽度必须非零且至少为 2，"
                                    "并不能超过设备与线路可支持的范围。"
                                ),
                            }
                        ],
                    }
                },
            },
            "max_job_wait_time": {
                "alias_name": "作业最长等待时间",
                "description": (
                    "设置驱动等待作业结束的最长时间，"
                    "时间单位沿用驱动任务管理配置。"
                ),
            },
            "job_query_interval": {
                "alias_name": "作业查询间隔",
                "description": (
                    "设置驱动轮询远端作业状态的时间间隔，"
                    "适用于需要查询结果的设备。"
                ),
            },
            "compute_fidelity": {
                "alias_name": "计算保真度",
                "description": (
                    "是否在驱动支持的执行流程中计算并返回线路保真度信息。"
                ),
            },
            "enable_raw_results": {
                "alias_name": "返回原始结果",
                "description": (
                    "是否保留并返回设备原始执行结果，"
                    "适用于支持原始结果输出的驱动。"
                ),
            },
            "compiler": {
                "alias_name": "编译器名称",
                "description": (
                    "指定驱动执行前使用的编译器名称，"
                    "可用值由当前驱动实现决定。"
                ),
            },
            "target_qubits": {
                "alias_name": "目标物理比特",
                "description": (
                    "指定执行线路的目标物理比特列表，"
                    "索引有效性和连通性由当前设备决定。"
                ),
                "field_constraints": {
                    "runtime": {
                        "custom": [
                            {
                                "when": "指定目标物理比特",
                                "rule": (
                                    "比特索引必须位于设备有效范围内，"
                                    "不得重复，并满足设备连通性要求。"
                                ),
                            }
                        ]
                    }
                },
            },
            "qes": {
                "alias_name": "量子误差抑制",
                "description": "集中配置驱动提供的量子误差抑制能力。",
                "dynamical_decoupling": {
                    "alias_name": "动态解耦配置",
                    "description": "配置驱动内置的动态解耦误差抑制流程。",
                    "enable": {
                        "alias_name": "启用动态解耦",
                        "description": (
                            "是否在支持的驱动执行流程中启用动态解耦。"
                        ),
                    },
                },
            },
            "qem": {
                "alias_name": "量子误差缓解",
                "description": "集中配置驱动内置的量子误差缓解能力。",
                "readout_error": {
                    "alias_name": "读出误差配置",
                    "description": "配置驱动内置的读出误差缓解流程。",
                    "enable": {
                        "alias_name": "启用读出误差缓解",
                        "description": (
                            "是否在支持的驱动执行流程中启用读出误差缓解。"
                        ),
                    },
                },
            },
        }
        self.qec_options_metadata = {}

        # transpiler_option schema for specific driver
        self.transpiler_options_schema = {}

        # constrains for scheduling
        self.input_constrains = {
            "job_shots": None,
        }

        self.max_job_wait_time = Constant.DEFAULT_JOB_WAIT_TIME
        self.job_query_interval = Constant.DEFAULT_JOB_QUERY_INTERVAL

    def validate_driver(self):
        """Validate driver."""
        success = True
        err_msgs = []

        if self.transpiler not in self.supported_transpilers:
            success = False
            err_msgs.append(
                "driver.transpiler must be specified in "
                "driver.supported_transpilers list"
            )

        return success, "\n".join(err_msgs)

    def validate_driver_configs(self, configs):
        """Validate driver configs.

        Args:
            configs: configs to validate

        Returns:
            success, err_msgs
        """
        raise NotImplementedError(
            f"Driver: {self.__class__.__name__} "
            f"must implement method: validate_driver_configs"
        )

    def init_driver(self):
        """Init driver."""
        raise NotImplementedError(
            f"Driver: {self.__class__.__name__} "
            f"must implement method: init_driver"
        )

    def close_driver(self):
        """Close driver."""
        raise NotImplementedError(
            f"Driver: {self.__class__.__name__} "
            f"must implement method: close_driver"
        )

    def get_driver_options_schema(self):
        """Get driver options schema.

        Returns:
            driver options schema
        """
        return self.driver_options_schema

    def get_driver_options_metadata(self):
        """Get display metadata without changing the validation schema."""
        return copy.deepcopy(self.driver_options_metadata)

    def get_qec_options_schema(self):
        """Get QEC (quantum error correction) options schema.

        Default implementation returns None, meaning the driver does not
        impose any QEC-specific schema constraints beyond the generic
        args_schema.QEC_OPTIONS already applied at the API layer.
        Drivers that support QEC (e.g. DriverStim) should override this
        method and return their own schema dict.

        Returns:
            QEC options schema dict, or None when the driver has no
            QEC-specific constraints
        """
        return None

    def get_qec_options_metadata(self):
        """Get QEC display metadata for the current driver."""
        return copy.deepcopy(self.qec_options_metadata)

    def update_driver_options(self, driver_options):
        """Update driver options.

        Args:
            driver_options: new driver options
        """
        self.driver_options.update(driver_options)

    def update_driver_params_from_options(self):
        """Update driver params from driver options.

        Sync instance attributes from driver_options dict, so that
        user-provided values in driver_options take effect.
        """
        max_job_wait_time = self.driver_options.get("max_job_wait_time", None)
        if max_job_wait_time:
            self.max_job_wait_time = max_job_wait_time
        job_query_interval = self.driver_options.get(
            "job_query_interval", None
        )
        if job_query_interval:
            self.job_query_interval = job_query_interval

    def get_driver_info(self):
        """Show driver info."""
        show_list = [
            f"[{self.__class__.__name__}]",
            f"name: {self.name}",
            f"alias_name: {self.alias_name}",
            f"description: {self.get_description()}",
            f"version: {self.version}",
            f"transpiler: {self.transpiler}",
            f"enable_circuit_aggregation: {self.enable_circuit_aggregation}",
            f"enable_batch_submission: {self.enable_batch_submission}",
            f"max_batch_circuits: {self.max_batch_circuits}",
            f"results_fetch_mode: {self.results_fetch_mode}",
            f"max_qubits: {self.max_qubits}",
            f"enable_device_monitor: {self.enable_device_monitor}",
            f"enable_device_mgr: {self.enable_device_mgr}",
        ]
        return "\n".join(show_list)

    def set_name(self, name):
        """Set driver name.

        Args:
            name: driver_name
        """
        self.name = name

    def get_name(self):
        """Get driver name.

        Returns:
            driver name
        """
        return self.name

    def set_alias_name(self, alias_name):
        """Set driver alias name.

        Args:
            alias_name: alias_name
        """
        self.alias_name = alias_name

    def get_alias_name(self):
        """Get driver alias name.

        Returns:
            driver alias name
        """
        return self.alias_name

    def get_description(self):
        """Get driver description.

        Returns:
            driver description
        """
        if self.description is None:
            return Library.get_brief_description(self.__doc__)
        return self.description

    def set_module_name(self, module_name):
        """Set module name.

        Args:
            module_name: module name
        """
        self._module_name = module_name

    def get_module_name(self):
        """Get module name.

        Returns:
            module name
        """
        return self._module_name

    def set_package_paths(self, package_paths: list):
        """Set package paths.

        Args:
            package_paths: package path list
        """
        self._package_paths = package_paths

    def get_package_paths(self):
        """Get package paths.

        Returns:
            package path list
        """
        return self._package_paths

    def set_class_name(self, class_name):
        """Set class name.

        Args:
            class_name: class name
        """
        self._class_name = class_name

    def get_class_name(self):
        """Get class name.

        Returns:
            class name
        """
        return self._class_name

    def get_transpiler(self):
        """Get transpiler."""
        return self.transpiler

    def get_supported_code_types(self):
        """Get supported code types."""
        return self.supported_code_types

    def set_supported_code_types(self, supported_code_types):
        """Set supported code types."""
        self.supported_code_types = supported_code_types

    def get_supported_basis_gates(self):
        """Get supported basis gates.

        Returns:
            list of supported basis gates
        """
        return self.supported_basis_gates

    def get_supported_transpilers(self):
        """Get supported transpilers.

        Returns:
            list of supported transpilers
        """
        return self.supported_transpilers

    def get_tech_type(self):
        """Get tech type."""
        return self.tech_type

    def set_progress(self, progress):
        """Set progress.

        Args:
            progress: progress percentage in integer between 0 and 100
        """
        self.job_runtime_data["run_progress"] = progress

    def set_progress_by_task(self, task_name):
        """Set progress by task name.

        Args:
            task_name: task name
        """
        progress = self.task_stages.get(task_name, None)
        if progress is not None:
            self.job_runtime_data["run_progress"] = progress

    def get_progress(self):
        """Get progress.

        Returns:
            progress percentage in integer between 0 and 100
        """
        return self.job_runtime_data["run_progress"]

    def set_device_status(self, device_status):
        """Set device status.

        Args:
            device_status: device status
        """
        self.job_runtime_data["device_status"] = device_status

    def set_configs(self, configs):
        """Set configs.

        Args:
            configs: configs to set
        """
        self.job_runtime_data["configs"] = configs

    def get_configs(self):
        """Get configs.

        Returns:
            configs
        """
        return self.job_runtime_data["configs"]

    def update_driver_params_from_configs(self):
        """Update driver params from configs."""
        configs = self.job_runtime_data["configs"]
        max_job_wait_time = configs.get("max_job_wait_time", None)
        if max_job_wait_time:
            self.max_job_wait_time = max_job_wait_time
        job_query_interval = configs.get("job_query_interval", None)
        if job_query_interval:
            self.job_query_interval = job_query_interval

    def fetch_configs(self):
        """Fetch configs.

        Returns:
            remote transpiler configs
        """
        raise NotImplementedError(
            f"Driver: {self.__class__.__name__} "
            f"must implement method: fetch_configs"
        )

    def run(
        self,
        job_id,
        num_qubits,
        data,
        data_type=DATA_TYPE_GATE_SEQUENCE,
        shots=1,
        qec_options=None,
    ):
        """Run job.

        Args:
            job_id: job ID
            num_qubits: number of qubits
            data: data
            data_type: data type (Default value = DATA_TYPE_GATE_SEQUENCE)
            shots: shots (Default value = 1)
            qec_options: qec options
        """
        raise NotImplementedError(
            f"Driver: {self.__class__.__name__} must implement method: run"
        )

    def run_batch(
        self,
        job_id,
        data,
        data_type=DATA_TYPE_GATE_SEQUENCE,
        shots=1,
        qec_options=None,
    ):
        """Run multiple independent circuits in one backend submission.

        Drivers must opt in with ``enable_batch_submission`` and override this
        method. Each item in ``data`` carries the same fields as a single
        ``run`` call plus its own ``num_qubits`` value.
        """
        raise NotImplementedError(
            f"Driver: {self.__class__.__name__} "
            "must implement method: run_batch"
        )

    def dry_run(
        self,
        job_id,
        num_qubits,
        data,
        data_type=DATA_TYPE_GATE_SEQUENCE,
        shots=1,
        qec_options=None,
    ):
        """Dry-run job.

        Args:
            job_id: job ID
            num_qubits: number of qubits
            data: data
            data_type: data type (Default value = DATA_TYPE_GATE_SEQUENCE)
            shots: shots (Default value = 1)
            qec_options: qec options
        """
        data_index = data["index"]
        logger.info(
            f"Dry-run: job_id: {job_id}, shots: {shots}, "
            f"num_qubits: {num_qubits}, "
            f"data_type: {data_type}, data: {data}"
        )

        result = self.get_fake_results(num_qubits, shots, data)
        self.set_results(
            job_id,
            data_index,
            results=result,
            result_type=Constant.RESULT_TYPE_SAMPLING,
        )

    def cancel(self, job_id):
        """Cancel running job in driver.

        Driver should clean up any resources of the job

        Args:
            job_id: job ID
        """
        raise NotImplementedError(
            f"Driver: {self.__class__.__name__} must implement method: cancel"
        )

    def set_results(
        self,
        job_id,
        data_index,
        results,
        raw_results=None,
        result_type=Constant.RESULT_TYPE_TEXT,
        machine_profiling={},
    ):
        """Set job results.

        Sample: results = {"00": 9, "11": 1}.

        Args:
            job_id: job ID
            data_index: code index
            results: results dict, keys are binary strings
                     (e.g. "00", "11"), values are integer counts.
            raw_results: raw results dict (vendor raw results)
            result_type: sampling, estimation, qubo, text etc
            machine_profiling: machine profiling
        Raises:
            ValueError: if results is not a dict.
        """
        # validate results schema
        success, err_msgs = Library.validate_results(result_type, results)
        if not success:
            raise ValueError(err_msgs)

        # set job results
        if job_id not in self.job_runtime_data["results"]:
            self.job_runtime_data["results"][job_id] = {}
        self.job_runtime_data["results"][job_id][data_index] = results

        # set job raw results
        if job_id not in self.job_runtime_data["raw_results"]:
            self.job_runtime_data["raw_results"][job_id] = {}
        self.job_runtime_data["raw_results"][job_id][data_index] = raw_results

        # check machine profiling, delete invalid profiling fields
        machine_started_at = machine_profiling.get("machine_started_at", None)
        machine_ended_at = machine_profiling.get("machine_ended_at", None)
        machine_duration = machine_profiling.get("machine_duration", None)
        if machine_started_at and not isinstance(
            machine_started_at, (float, str)
        ):
            del machine_profiling["machine_started_at"]
        if machine_ended_at and not isinstance(machine_ended_at, (float, str)):
            del machine_profiling["machine_ended_at"]
        if machine_duration and not isinstance(machine_duration, (float, int)):
            del machine_profiling["machine_duration"]

        # set machine profiling
        if job_id not in self.job_runtime_data["machine_profiling"]:
            self.job_runtime_data["machine_profiling"][job_id] = {}
        self.job_runtime_data["machine_profiling"][job_id][data_index] = (
            machine_profiling
        )

    def get_results(self, job_id=None, data_index=None):
        """Get results.

        Args:
            job_id: job ID (Default value = None)
            data_index: code index (Default value = None)

        Returns:
            results
        """
        if job_id is not None:
            if data_index is not None:
                return Library.get_nested_dict_value(
                    self.job_runtime_data["results"],
                    job_id,
                    data_index,
                    default=None,
                )
            return Library.get_nested_dict_value(
                self.job_runtime_data["results"], job_id, default=None
            )
        return self.job_runtime_data["results"]

    def get_raw_results(self, job_id=None, data_index=None):
        """Get results.

        Args:
            job_id: job ID (Default value = None)
            data_index: code index (Default value = None)

        Returns:
            raw results
        """
        if job_id is not None:
            if data_index is not None:
                return Library.get_nested_dict_value(
                    self.job_runtime_data["raw_results"],
                    job_id,
                    data_index,
                    default=None,
                )
            return Library.get_nested_dict_value(
                self.job_runtime_data["raw_results"], job_id, default=None
            )
        return self.job_runtime_data["raw_results"]

    def get_machine_profiling(self, job_id=None, data_index=None):
        """Get machine profiling.

        Args:
            job_id: job ID (Default value = None)
            data_index: code index (Default value = None)

        Returns:
            machine profiling
        """
        if job_id is not None:
            if data_index is not None:
                return Library.get_nested_dict_value(
                    self.job_runtime_data["machine_profiling"],
                    job_id,
                    data_index,
                    default=None,
                )
            return Library.get_nested_dict_value(
                self.job_runtime_data["machine_profiling"],
                job_id,
                default=None,
            )
        return self.job_runtime_data["machine_profiling"]

    def get_default_data_type(self):
        """Get default data type.

        Returns:
            default data type
        """
        return self.default_data_type

    def set_max_qubits(self, max_qubits):
        """Set max qubits.

        Args:
            max_qubits: max qubits
        """
        self.max_qubits = max_qubits

    def get_max_qubits(self):
        """Get max qubits.

        Returns:
            max qubits
        """
        return self.max_qubits

    def get_available_qubits(self):
        """Get available qubits.

        Returns:
            available qubits
        """
        return self.available_qubits

    def get_fake_results(self, num_qubits, shots, data):
        """Get fake results.

        Args:
            num_qubits: number of qubits
            shots: number of shots
            data: source data
        """
        bit_length = 0
        gate_list = data["transpile_results"]
        measure_qubits = set()
        if gate_list:
            for obj in gate_list:
                # The high-performance transpiler returns nanobind operation
                # objects, which do not inherit from the Python Measure class.
                # Both implementations expose the same operation protocol.
                is_measure = isinstance(obj, Measure) or (
                    getattr(obj, "name", "") == "measure"
                )
                if is_measure:
                    measure_qubits.update(getattr(obj, "targets", []))
            bit_length = len(measure_qubits)
        else:
            if not num_qubits:
                max_qubits = self.max_qubits
                if not max_qubits:
                    max_qubits = 5
                num_qubits = max_qubits
            bit_length = num_qubits
        return Library.generate_binary_combinations(bit_length, shots)

    def get_enable_wirecut(self):
        """Get enable wirecut.

        Returns:
            bool: enable wirecut
        """
        return self.driver_options["enable_wirecut"]

    def get_wirecut_qubit_width(self):
        """Get wirecut qubit width.

        Returns:
            int: wirecut qubit width
        """
        return self.driver_options["wirecut_qubit_width"]

    def get_driver_options(self):
        """Get driver options.

        Returns:
            dict: driver options
        """
        return self.driver_options

    def calibrate_device(self, data):
        """Calibrate device.

        Args:
            data: calibration data
        """
        logger.info("Start to calibrate")

    def set_device_options(self, data):
        """Set Device options.

        Args:
            data: Device options data
        """
        results = None
        return results

    def get_device_options(self, data):
        """Get Device options.

        Args:
            data: data
        """
        results = None
        return results

    def fetch_running_info(self):
        """Fetch running info.

        Returns:
            remote device running info
        """
        raise NotImplementedError(
            f"Driver: {self.__class__.__name__} "
            f"must implement method: fetch_running_info"
        )

    def set_optimized_circuit(self, optimized_circuit):
        """Set optimized circuit.

        Args:
            optimized_circuit: the optimized circuit
        """
        raise NotImplementedError(
            f"Driver: {self.__class__.__name__} "
            f"must implement method: set_optimized_circuit"
        )

    def get_optimized_circuit(self):
        """Get optimized circuit."""
        return None
