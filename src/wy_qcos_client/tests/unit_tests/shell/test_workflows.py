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

"""Tests for Workflow shell commands."""

from argparse import Namespace
from unittest.mock import patch, Mock

from cliff.commandmanager import CommandManager

from wy_qcos_client.client import Client
from wy_qcos_client.shell import (
    QcosShell,
    CommandHelper,
    GetWorker,
    GetWorkPools,
    ListWorkPools,
    ListWorkers,
    RestartWorker,
)
from wy_qcos_client.common.qcos_version import QcosVersion


DESCRIPTION = "QCOS command line interface"
VERSION = QcosVersion.VERSION
command_manager = CommandManager("qcos")
shell = QcosShell(DESCRIPTION, VERSION, command_manager)
shell.client = Client()
list_workers = ListWorkers(shell, None)
get_worker = GetWorker(shell, None)
list_work_pools = ListWorkPools(shell, None)
get_work_pools = GetWorkPools(shell, None)
restart_worker = RestartWorker(shell, None)


def _make_work_pool_info():
    """Build a work pool result for CLI tests."""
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


def test_workflow_command_group():
    """All worker and work pool commands belong to Workflow."""
    commands = [
        list_workers,
        get_worker,
        list_work_pools,
        get_work_pools,
        restart_worker,
    ]
    assert all(
        command.group == QcosShell.CMD_GROUP_WORKFLOW for command in commands
    )


class TestListWorkers:
    """Tests for ListWorkers command."""

    def test_get_parser(self):
        """Test parser creation for ListWorkers command."""
        parser = list_workers.get_parser("")
        assert parser is not None

    @patch.object(CommandHelper, "get_table_list_data")
    @patch.object(CommandHelper, "check_results")
    @patch.object(Client, "list_workers")
    def test_take_action(self, mock_list, mock_check, mock_table):
        """Test ListWorkers take_action method."""
        mock_list.return_value = iter([None, None, None, None])
        mock_check.return_value = {
            "workers": [
                {
                    "worker_name": "proc|dev|dummy",
                    "work_pool": "device|dummy",
                    "device_name": "dummy",
                    "worker_status": "ONLINE",
                    "pid": 123,
                }
            ]
        }
        mock_table.return_value = (
            [
                "worker_name",
                "work_pool",
                "device_name",
                "worker_status",
                "pid",
            ],
            [
                [
                    "proc|dev|dummy",
                    "device|dummy",
                    "dummy",
                    "ONLINE",
                    123,
                ]
            ],
        )

        mock_client = Mock(spec=Namespace)
        mock_client.filters = None
        mock_client.page = None
        mock_client.page_size = None
        mock_client.sort = None
        mock_client.search = None
        result = list_workers.take_action(mock_client)
        assert result is not None
        mock_list.assert_called_once()


class TestGetWorker:
    """Tests for GetWorker command."""

    def test_get_parser(self):
        """Test parser creation for GetWorker command."""
        parser = get_worker.get_parser("")
        actions = {action.dest: action for action in parser._actions}
        assert "worker_name" in actions

    @patch.object(CommandHelper, "get_table_data")
    @patch.object(CommandHelper, "check_results")
    @patch.object(Client, "get_worker")
    def test_take_action(self, mock_get, mock_check, mock_table):
        """Test GetWorker take_action method."""
        mock_get.return_value = iter([None, None, None, None])
        mock_check.return_value = {
            "worker_name": "proc|dev|dummy",
            "work_pool": "dev|dummy",
            "device_name": "dummy",
            "worker_status": "online",
            "pid": 123,
        }
        mock_table.return_value = (("WORKER_NAME",), ("proc|dev|dummy",))
        mock_client = Mock(spec=Namespace)
        mock_client.worker_name = "proc|dev|dummy"

        result = get_worker.take_action(mock_client)

        assert result is not None
        mock_get.assert_called_once_with(worker_name="proc|dev|dummy")


class TestListWorkPools:
    """Tests for ListWorkPools command."""

    def test_get_parser(self):
        """Test parser creation for ListWorkPools command."""
        parser = list_work_pools.get_parser("")
        actions = {action.dest: action for action in parser._actions}
        assert "filters" in actions
        assert actions["filters"].nargs == "+"

    @patch.object(CommandHelper, "get_table_list_data")
    @patch.object(CommandHelper, "check_results")
    @patch.object(Client, "list_work_pools")
    def test_take_action(self, mock_list, mock_check, mock_table):
        """Test ListWorkPools take_action method."""
        mock_list.return_value = iter([None, None, None, None])
        mock_check.return_value = {"work_pools": [_make_work_pool_info()]}
        mock_table.return_value = (("WORK_POOL_NAME",), (("dev|dummy",),))
        mock_client = Mock(spec=Namespace)
        mock_client.filters = None
        mock_client.page = None
        mock_client.page_size = None
        mock_client.sort = None
        mock_client.search = None

        result = list_work_pools.take_action(mock_client)

        assert result is not None
        mock_list.assert_called_once_with(
            filters=None,
            pagination=None,
            sort=None,
            search=None,
        )
        assert mock_table.call_args.args[0][0]["queue_names"] == [
            "dev|dummy_1"
        ]


class TestGetWorkPools:
    """Tests for GetWorkPools command."""

    def test_get_parser(self):
        """Test parser accepts a single work pool name."""
        parser = get_work_pools.get_parser("")
        actions = {action.dest: action for action in parser._actions}
        assert "work_pool_name" in actions
        assert actions["work_pool_name"].nargs is None

    @patch.object(CommandHelper, "get_table_data")
    @patch.object(CommandHelper, "check_results")
    @patch.object(Client, "get_work_pools")
    def test_take_action(self, mock_get, mock_check, mock_table):
        """Test GetWorkPools returns Field/Value data for one pool."""
        mock_get.return_value = iter([None, None, None, None])
        work_pool = _make_work_pool_info()
        mock_check.return_value = {"work_pools": [work_pool]}
        mock_table.return_value = (("WORK_POOL_NAME",), ("dev|dummy",))
        mock_client = Mock(spec=Namespace)
        mock_client.work_pool_name = "dev|dummy"

        result = get_work_pools.take_action(mock_client)

        assert result is not None
        mock_get.assert_called_once_with(work_pool_names=["dev|dummy"])
        mock_table.assert_called_once_with(work_pool)
        table_input = mock_table.call_args.args[0]
        assert table_input["concurrency_limit"] == 10
        assert table_input["queues"][0]["priority"] == 1
        assert table_input["queues"][0]["late_runs_count"] == 2


class TestRestartWorker:
    """Tests for RestartWorker command."""

    def test_get_parser(self):
        """Test parser creation for RestartWorker command."""
        parser = restart_worker.get_parser("")
        assert parser is not None

    @patch("builtins.print")
    @patch.object(CommandHelper, "check_results")
    @patch.object(Client, "restart_worker")
    def test_take_action(self, mock_restart, mock_check, mock_print):
        """Test RestartWorker take_action method."""
        mock_restart.return_value = iter([None, None, None, None])
        mock_check.return_value = {
            "success": True,
            "message": "restarted successfully",
            "worker_name": "proc|dev|dummy",
        }

        mock_client = Mock(spec=Namespace)
        mock_client.filters = None
        mock_client.page = None
        mock_client.page_size = None
        mock_client.sort = None
        mock_client.worker_name = "proc|dev|dummy"
        # take_action returns None for a Command
        assert restart_worker.take_action(mock_client) is None
        mock_restart.assert_called_once_with(worker_name="proc|dev|dummy")
