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

import logging
import multiprocessing

import pytest

from wy_qcos.common.constant import Constant
from wy_qcos.common.library import Library
from wy_qcos.tests.system_tests.common.library import StLibrary
from wy_qcos.tests.system_tests.conftest import GLOBAL_CONFIGS, SAMPLES
from .wy_hanyuan1_api_server import main

logger = logging.getLogger(__name__)


@pytest.mark.usefixtures("global_configs")
@pytest.mark.driver
class TestJob:
    """Test Job for Wuyue Hanyuan1 / Hanyuan1 Sim drivers."""

    test_job_names = [
        "test_wy_hanyuan1_submit_job",
        "test_wy_hanyuan1_sim_submit_job",
    ]

    @classmethod
    def setup_class(cls):
        """Initialize test environment."""
        cls.admin_client = GLOBAL_CONFIGS["admin_client"]
        cls.timeout = GLOBAL_CONFIGS["timeout"]
        cls.interval = GLOBAL_CONFIGS["interval"]
        cls.samples_dir = GLOBAL_CONFIGS["samples_dir"]
        cls.api_host = "127.0.0.1"
        cls.api_port = 18609
        cls.mock_process = multiprocessing.Process(
            target=main,
            daemon=True,
            kwargs={"port": cls.api_port},
        )
        cls.mock_process.start()

        # Wait until the mock API server is ready to accept connections
        connected = Library.wait_network_connection(
            cls.api_host,
            port=cls.api_port,
        )
        assert connected, (
            f"Failed to connect to mock server at "
            f"{cls.api_host}:{cls.api_port}"
        )

        # Initialize and clean up test resources
        StLibrary.cleanup_test_jobs(cls.admin_client, cls.test_job_names)

    @classmethod
    def teardown_class(cls):
        """Clean up test environment."""
        StLibrary.cleanup_test_jobs(cls.admin_client, cls.test_job_names)

        logger.info("Stop mock hanyuan1 server")
        cls.mock_process.terminate()

    @pytest.mark.smoke
    def test_wy_hanyuan1_submit_job(self):
        """Test submitting a QASM2 job to wy_hanyuan1 backend."""
        job_info = {
            "job_id": str(Library.create_uuid(prefix=[0xF0])),
            "job_name": "test_wy_hanyuan1_submit_job",
            "source_code_list": [SAMPLES["simple-qasm.qasm"]],
            "code_type": Constant.CODE_TYPE_QASM,
            "job_type": Constant.JOB_TYPE_SAMPLING,
            "job_priority": Constant.DEFAULT_JOB_PRIORITY,
            "description": "description: test_wy_hanyuan1_submit_job",
            "backend": "wy_hanyuan1",
            "shots": 100,
            "circuit_aggregation": None,
            "driver_options": None,
            "transpiler": Constant.TRANSPILER_CMSS,
            "transpiler_options": {
                "enable_mapping": False,
            },
            "profiling": None,
            "callbacks": None,
            "dry_run": False,
        }
        self.admin_client.set_device(job_info["backend"], state="online")
        try:
            StLibrary.submit_job(self.admin_client, job_info)
            success, err_msg, job_results = StLibrary.wait_and_get_job_result(
                self.admin_client,
                job_info,
                self.timeout,
                self.interval,
            )
            if success:
                StLibrary.delete_job(self.admin_client, job_info["job_id"])
                assert (
                    job_results["result"]["job_status"]
                    == Constant.JOB_STATUS_COMPLETED
                )
            else:
                logger.warning(
                    f"Job failed. err_msg: {err_msg}, "
                    f"job_results: {job_results}"
                )
            assert success is True
        finally:
            # restore device state to auto
            self.admin_client.set_device(job_info["backend"], state="auto")

    @pytest.mark.smoke
    def test_wy_hanyuan1_sim_submit_job(self):
        """Test submitting a QASM2 job to wy_hanyuan1_sim backend."""
        job_info = {
            "job_id": str(Library.create_uuid(prefix=[0xF0])),
            "job_name": "test_wy_hanyuan1_sim_submit_job",
            "source_code_list": [SAMPLES["simple-qasm.qasm"]],
            "code_type": Constant.CODE_TYPE_QASM,
            "job_type": Constant.JOB_TYPE_SAMPLING,
            "job_priority": Constant.DEFAULT_JOB_PRIORITY,
            "description": "description: test_wy_hanyuan1_sim_submit_job",
            "backend": "wy_hanyuan1_sim",
            "shots": 100,
            "circuit_aggregation": None,
            "driver_options": None,
            "transpiler": Constant.TRANSPILER_CMSS,
            "transpiler_options": {
                "enable_mapping": False,
            },
            "profiling": None,
            "callbacks": None,
            "dry_run": False,
        }
        self.admin_client.set_device(job_info["backend"], state="online")
        try:
            StLibrary.submit_job(self.admin_client, job_info)
            success, err_msg, job_results = StLibrary.wait_and_get_job_result(
                self.admin_client,
                job_info,
                self.timeout,
                self.interval,
            )
            if success:
                StLibrary.delete_job(self.admin_client, job_info["job_id"])
                assert (
                    job_results["result"]["job_status"]
                    == Constant.JOB_STATUS_COMPLETED
                )
            else:
                logger.warning(
                    f"Job failed. err_msg: {err_msg}, "
                    f"job_results: {job_results}"
                )
            assert success is True
        finally:
            # restore device state to auto
            self.admin_client.set_device(job_info["backend"], state="auto")
