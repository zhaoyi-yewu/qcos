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
# pylint: disable=bad-continuation

"""Unit tests for the qboson Tiangong base driver."""

import json
from unittest.mock import patch

import pytest

from wy_qcos.common.constant import Constant
from wy_qcos.common.library import Library, _s
from wy_qcos.driver.qboson.driver_tiangong_base import DriverTiangongBase

driver_tiangong_base = DriverTiangongBase()
job_id = "00000000-0000-4000-8000-000000000001"
data_index = "123456"
num_qubits = 5
data = {"index": 0, "source_code": "code", "transpile_results": []}
data_type = driver_tiangong_base.DATA_TYPE_GATE_SEQUENCE
shots = 1024
user_id = "000000000000001"
passwd_sdk_code = _s("")


@pytest.mark.driver
class TestDriverTiangongBase:
    """Test cases for the DriverTiangongBase driver."""

    def test_init_driver(self):
        """Test driver initialization."""
        assert driver_tiangong_base.init_driver() is None

    def test_supported_transpilers(self):
        """Test transpiler declaration matches QUBO device requirements.

        The device group routes qubo jobs here, so the driver must
        accept the QUBO transpiler (cmss_qubo) in addition to the
        legacy passthrough dummy transpiler, which stays the default.
        """
        assert (
            Constant.TRANSPILER_DUMMY
            in driver_tiangong_base.supported_transpilers
        )
        assert (
            Constant.TRANSPILER_CMSS_QUBO
            in driver_tiangong_base.supported_transpilers
        )
        assert driver_tiangong_base.transpiler == Constant.TRANSPILER_DUMMY
        assert driver_tiangong_base.supported_code_types == [
            Constant.CODE_TYPE_QUBO
        ]

    def test_validate_driver_configs(self):
        """Test driver configuration validation."""
        configs = {
            "domain_url_auth": "https://open-pre.qboson.com",
            "domain_url_task": "https://new-open-pre.qboson.com/",
            "user_id": "000000000000001",
            "password_sdk_code": "",
            "quota_type": "CPQC-1000",
        }
        success, err_msg = driver_tiangong_base.validate_driver_configs(
            configs
        )
        assert success is True

        configs = {}
        success, err_msg = driver_tiangong_base.validate_driver_configs(
            configs
        )
        assert success is False

    @pytest.mark.smoke
    @patch.object(DriverTiangongBase, "get_task_results")
    @patch.object(Library, "loop_with_timeout")
    @patch.object(DriverTiangongBase, "submit_tasks")
    @patch.object(DriverTiangongBase, "user_auth")
    @patch.object(Library, "is_valid_url")
    def test_run(
        self,
        mock_is_valid_url,
        mock_user_auth,
        mock_submit_tasks,
        mock_loop_with_timeout,
        mock_get_task_status,
    ):
        """Test the run workflow with mocked dependencies."""
        mock_is_valid_url.return_value = False
        with pytest.raises(ValueError) as context:
            driver_tiangong_base.run(job_id, num_qubits, data, data_type)
        assert "Invalid URL " in str(context.value)

        mock_is_valid_url.return_value = True
        mock_loop_with_timeout.return_value = iter([False, "", None])
        with pytest.raises(ValueError) as context:
            driver_tiangong_base.run(job_id, num_qubits, data, data_type)
        assert "Authorize failed " in str(context.value)

        mock_loop_with_timeout.side_effect = [
            iter([True, "", "fakeToken"]),
            iter([False, "", "123"]),
        ]
        # mock_submit_tasks.return_value = iter([False, "", "123"])
        with pytest.raises(ValueError) as context:
            driver_tiangong_base.run(job_id, num_qubits, data, data_type)
        assert "Failed to submit task: " in str(context.value)

        mock_loop_with_timeout.side_effect = [
            iter([True, "", "fakeToken"]),
            iter([True, "", "123"]),
            iter([False, "", ""]),
        ]
        with pytest.raises(ValueError) as context:
            driver_tiangong_base.run(job_id, num_qubits, data, data_type)
        assert "Failed to wait for task " in str(context.value)

        mock_loop_with_timeout.side_effect = [
            iter([True, "", "fakeToken"]),
            iter([True, "", "123"]),
            iter([True, "", ""]),
        ]
        mock_get_task_status.return_value = iter([False, "", ""])
        with pytest.raises(ValueError) as context:
            driver_tiangong_base.run(job_id, num_qubits, data, data_type)
        assert "Failed to get task results " in str(context.value)

        mock_loop_with_timeout.side_effect = [
            iter([True, "", "fakeToken"]),
            iter([True, "", "123"]),
            iter([True, "", ""]),
        ]
        mock_get_task_status.return_value = iter([True, "", "-109"])
        assert (
            driver_tiangong_base.run(job_id, num_qubits, data, data_type)
            is None
        )

    def test_cancel(self):
        """Test job cancellation."""
        assert driver_tiangong_base.cancel(job_id) is None

    @patch.object(Library, "call_http_api")
    def test_user_auth(self, mock_call_http_api):
        """Test user authentication."""
        json_dict = {
            "code": "",
            "msg": "",
        }
        mock_call_http_api.return_value = iter([
            503,
            "",
            json.dumps(json_dict),
            "",
        ])
        success, err_msg, token = driver_tiangong_base.user_auth(
            user_id, passwd_sdk_code
        )
        assert success is False

        json_dict = {"code": "0", "msg": "", "data": {"token": "ABCD"}}
        mock_call_http_api.return_value = iter([
            200,
            "",
            json.dumps(json_dict),
            "",
        ])
        success, err_msg, token = driver_tiangong_base.user_auth(
            user_id, passwd_sdk_code
        )
        assert success is True

    @patch.object(Library, "call_http_api")
    def test_submit_tasks(self, mock_call_http_api):
        """Test task submission."""
        json_dict = {"code": "0", "msg": "", "data": {"task_id": "1"}}
        mock_call_http_api.return_value = iter([
            200,
            "",
            json.dumps(json_dict),
            "",
        ])
        success, err_msg, task_id = driver_tiangong_base.submit_tasks(
            job_id, data_index, data
        )
        assert success is True
        assert task_id == "1"

    @patch.object(DriverTiangongBase, "get_task_realtime_result")
    def test_check_task_status(self, mock_get_task_realtime_result):
        """Test task status checking."""
        mock_get_task_realtime_result.return_value = iter([
            False,
            "",
            {"task_status": driver_tiangong_base.task_status_completed},
        ])
        success, _, _ = driver_tiangong_base.check_task_status("1", 5)
        assert success is False

        mock_get_task_realtime_result.return_value = iter([
            True,
            "",
            {"task_status": driver_tiangong_base.task_status_completed},
        ])
        success, _, _ = driver_tiangong_base.check_task_status(
            "1", [driver_tiangong_base.task_status_completed]
        )
        assert success is True

    @patch.object(Library, "call_http_api")
    def test_get_task_realtime_result(self, mock_call_http_api):
        """Test fetching realtime task results."""
        json_dict = {
            "code": "0",
            "msg": "",
            "data": {
                "task_status": 1,
                "solution_values": [-109],
                "solution_data": [-109],
                "visual_data": [80],
            },
        }
        mock_call_http_api.return_value = iter([
            200,
            "",
            json.dumps(json_dict),
            "",
        ])
        success, err_msg, realtime_status = (
            driver_tiangong_base.get_task_realtime_result("2")
        )
        assert success is True
        assert realtime_status["task_status"] == 1
        assert realtime_status["solution_values"] == [-109]
        assert realtime_status["solution_data"] == [-109]
        assert realtime_status["visual_data"] == [80]

    @patch.object(DriverTiangongBase, "get_task_realtime_result")
    def test_get_results(self, mock_get_task_realtime_result):
        """Test getting results through the realtime API."""
        mock_get_task_realtime_result.return_value = iter([
            False,
            "",
            {"task_status": driver_tiangong_base.task_status_completed},
        ])
        success, err_msg, realtime_status = (
            driver_tiangong_base.get_task_realtime_result("2")
        )
        assert success is False

        mock_get_task_realtime_result.return_value = iter([
            True,
            "",
            {"task_result": -109},
        ])
        success, err_msg, realtime_status = (
            driver_tiangong_base.get_task_realtime_result("2")
        )
        assert success is True
        assert realtime_status["task_result"] == -109

    @patch.object(DriverTiangongBase, "get_task_realtime_result")
    def test_get_task_results(self, mock_get_task_realtime_result):
        """Test parsing complete task results."""
        mock_get_task_realtime_result.return_value = (
            True,
            "",
            {
                "solution_values": [-109, -200, -300],
                "solution_data": [
                    [1, -1, 0],
                    [0, 1, -1],
                    [-1, 0, 1],
                ],
                "visual_data": [80, 70, 60],
                "solution_url": "https://example.com/result.csv",
                "time_consume": "100000.0",
                "estimated_time": "2025-09-19 17:38:35",
            },
        )
        success, err_msg, results = driver_tiangong_base.get_task_results("1")
        assert success is True
        assert results["visual_data"] == [80, 70, 60]
        assert results["solution_url"] == "https://example.com/result.csv"
        assert results["time_consume"] == "100000.0"
        assert results["estimated_time"] == "2025-09-19 17:38:35"
        out_data = results["out_data"]
        assert len(out_data) == 3
        assert out_data[0]["result"] == 1
        assert out_data[0]["quboValue"] == -109
        assert out_data[0]["solutionVector"] == [1, -1, 0]
        assert out_data[1]["result"] == 2
        assert out_data[1]["quboValue"] == -200
        assert out_data[1]["solutionVector"] == [0, 1, -1]
        assert out_data[2]["result"] == 3
        assert out_data[2]["quboValue"] == -300
        assert out_data[2]["solutionVector"] == [-1, 0, 1]

    @patch.object(DriverTiangongBase, "get_task_realtime_result")
    def test_get_task_results_empty(self, mock_get_task_realtime_result):
        """Test parsing empty task results."""
        mock_get_task_realtime_result.return_value = (
            True,
            "",
            {},
        )
        success, err_msg, results = driver_tiangong_base.get_task_results("1")
        assert success is True
        assert results["out_data"] == []
        assert results["visual_data"] is None
        assert results["solution_url"] is None

    @patch.object(DriverTiangongBase, "get_task_realtime_result")
    def test_get_task_results_length_mismatch(
        self, mock_get_task_realtime_result
    ):
        """Test mismatched result lengths raise an error."""
        mock_get_task_realtime_result.return_value = (
            True,
            "",
            {
                "solution_values": [-109, -200],
                "solution_data": [[1, -1, 0]],
            },
        )
        with pytest.raises(ValueError, match="Invalid result"):
            driver_tiangong_base.get_task_results("1")

    @patch.object(DriverTiangongBase, "get_task_realtime_result")
    def test_get_task_results_failed(self, mock_get_task_realtime_result):
        """Test failed task results raise an error."""
        mock_get_task_realtime_result.return_value = (
            False,
            "Task failed",
            None,
        )
        with pytest.raises(ValueError, match="Failed to get task results"):
            driver_tiangong_base.get_task_results("1")
