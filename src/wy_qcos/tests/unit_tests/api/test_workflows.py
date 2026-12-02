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

"""Unit tests for Workflow worker and work pool APIs."""

from unittest.mock import MagicMock

import pytest

from wy_qcos.api.posiq.routes_jsonrpc import errors as jsonrpc_errors
from wy_qcos.api.posiq.routes_jsonrpc.workflows import (
    get_worker,
    get_work_pools,
    list_work_pools,
    list_workers,
    restart_worker,
)


def _make_work_pool_info():
    """Build a complete work pool response payload."""
    return {
        "work_pool_name": "dev|dummy",
        "work_pool_type": "dev",
        "work_pool_infra_type": "process",
        "concurrency_limit": 10,
        "status": "ready",
        "healthy": True,
        "enable": True,
        "queue_names": ["dev|dummy_1"],
        "queues": [
            {
                "queue_name": "dev|dummy_1",
                "concurrency_limit": 5,
                "priority": 1,
                "status": "ready",
                "enable": True,
                "healthy": True,
                "late_runs_count": 2,
            }
        ],
    }


class TestWorkflows:
    """Tests for Workflow worker and work pool routes."""

    def test_list_workers(self):
        """Test list_workers with mocked task manager."""
        mock_request = MagicMock()
        mock_task_manager = MagicMock()
        mock_task_manager.list_workers.return_value = [
            {
                "worker_name": "worker1",
                "work_pool": "pool1",
                "device_name": "dev1",
                "worker_status": "online",
                "pid": 1234,
            }
        ]
        mock_request.app.state._task_manager = mock_task_manager

        response_info = list_workers(mock_request, None, None)

        assert len(response_info.workers) == 1
        assert response_info.workers[0].worker_name == "worker1"

    def test_list_workers_no_task_manager(self):
        """Test list_workers when task manager is not initialized."""
        mock_request = MagicMock()
        mock_request.app.state._task_manager = None

        with pytest.raises(jsonrpc_errors.BadRequestError):
            list_workers(mock_request, None, None)

    def test_get_worker(self):
        """Test get_worker with a mocked task manager."""
        mock_request = MagicMock()
        mock_task_manager = MagicMock()
        mock_task_manager.get_worker.return_value = {
            "worker_name": "worker1",
            "work_pool": "pool1",
            "device_name": "dev1",
            "worker_status": "online",
            "pid": 1234,
        }
        mock_request.app.state._task_manager = mock_task_manager
        mock_body = MagicMock()
        mock_body.worker_name = "worker1"

        response_info = get_worker(mock_request, mock_body, None)

        assert response_info.worker_name == "worker1"
        assert response_info.work_pool == "pool1"
        mock_task_manager.get_worker.assert_called_once_with("worker1")

    def test_get_worker_not_found(self):
        """Test get_worker when the requested worker does not exist."""
        mock_request = MagicMock()
        mock_task_manager = MagicMock()
        mock_task_manager.get_worker.return_value = None
        mock_request.app.state._task_manager = mock_task_manager
        mock_body = MagicMock()
        mock_body.worker_name = "missing"

        with pytest.raises(jsonrpc_errors.NotFoundError):
            get_worker(mock_request, mock_body, None)

    def test_list_work_pools(self):
        """Test list_work_pools with complete queue details."""
        mock_request = MagicMock()
        mock_task_manager = MagicMock()
        mock_task_manager.list_work_pools.return_value = [
            _make_work_pool_info()
        ]
        mock_request.app.state._task_manager = mock_task_manager

        response_info = list_work_pools(mock_request, None, None)

        assert len(response_info.work_pools) == 1
        pool = response_info.work_pools[0]
        assert pool.work_pool_name == "dev|dummy"
        assert pool.concurrency_limit == 10
        assert pool.healthy is True
        assert pool.queue_names == ["dev|dummy_1"]
        assert pool.queues[0].priority == 1
        assert pool.queues[0].late_runs_count == 2

    def test_get_work_pools(self):
        """Test get_work_pools with multiple requested pool names."""
        mock_request = MagicMock()
        mock_task_manager = MagicMock()
        mock_task_manager.get_work_pools.return_value = [
            _make_work_pool_info()
        ]
        mock_request.app.state._task_manager = mock_task_manager
        mock_body = MagicMock()
        mock_body.work_pool_names = ["dev|dummy"]

        response_info = get_work_pools(mock_request, mock_body, None)

        assert len(response_info.work_pools) == 1
        assert response_info.work_pools[0].queues[0].enable is True
        mock_task_manager.get_work_pools.assert_called_once_with(["dev|dummy"])

    def test_restart_worker(self):
        """Test restart_worker with mocked task manager."""
        mock_request = MagicMock()
        mock_task_manager = MagicMock()
        mock_task_manager.restart_worker.return_value = (True, "restarted")
        mock_request.app.state._task_manager = mock_task_manager
        mock_body = MagicMock()
        mock_body.worker_name = "worker1"

        response_info = restart_worker(mock_request, mock_body, None)

        assert response_info.success is True
        assert response_info.worker_name == "worker1"

    def test_restart_worker_empty_name(self):
        """Test restart_worker with empty worker name."""
        mock_request = MagicMock()
        mock_task_manager = MagicMock()
        mock_request.app.state._task_manager = mock_task_manager
        mock_body = MagicMock()
        mock_body.worker_name = ""

        with pytest.raises(jsonrpc_errors.BadRequestError):
            restart_worker(mock_request, mock_body, None)

    def test_restart_worker_no_task_manager(self):
        """Test restart_worker when task manager is not initialized."""
        mock_request = MagicMock()
        mock_request.app.state._task_manager = None
        mock_body = MagicMock()
        mock_body.worker_name = "worker1"

        with pytest.raises(jsonrpc_errors.BadRequestError):
            restart_worker(mock_request, mock_body, None)
