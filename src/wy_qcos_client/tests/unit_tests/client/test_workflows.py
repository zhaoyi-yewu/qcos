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

"""Tests for wy_qcos_client.Client Workflow methods."""

from unittest.mock import patch

from wy_qcos_client.client import Client

client = Client()


class TestWorkflowMethods:
    """Cover worker and work pool client methods."""

    @patch.object(Client, "call_json_rpc")
    def test_list_workers_no_filters(self, mock_call):
        """Test listing workers without filters."""
        mock_call.return_value = (200, "OK", "text", [])
        ret = client.list_workers()
        assert ret[0] == 200
        mock_call.assert_called_once_with(
            client.workflows_url,
            "list_workers",
            body_data=None,
            filters=None,
            pagination=None,
            sort=None,
            search=None,
        )

    @patch.object(Client, "call_json_rpc")
    def test_list_workers_with_filters(self, mock_call):
        """Test listing workers with filters and query options."""
        mock_call.return_value = (200, "OK", "text", [])
        ret = client.list_workers(
            filters={"worker_status": "running"},
            pagination={"page": 1, "page_size": 10},
            sort=["-worker_name"],
            search="dummy",
        )
        assert ret[0] == 200
        assert mock_call.call_args.args[0] == client.workflows_url
        kwargs = mock_call.call_args.kwargs
        assert kwargs["filters"] == {"worker_status": "running"}
        assert kwargs["pagination"] == {"page": 1, "page_size": 10}
        assert kwargs["sort"] == ["-worker_name"]
        assert kwargs["search"] == "dummy"

    @patch.object(Client, "call_json_rpc")
    def test_get_worker(self, mock_call):
        """Test getting a worker by name."""
        mock_call.return_value = (200, "OK", "text", {"worker_name": "w1"})
        ret = client.get_worker(worker_name="w1")
        assert ret[0] == 200
        mock_call.assert_called_once_with(
            client.workflows_url,
            "get_worker",
            {"worker_name": "w1"},
        )

    @patch.object(Client, "call_json_rpc")
    def test_list_work_pools(self, mock_call):
        """Test listing work pools with query options."""
        mock_call.return_value = (200, "OK", "text", {"work_pools": []})
        ret = client.list_work_pools(
            filters={"status": "ready"},
            pagination={"page": 1, "page_size": 10},
            sort=["work_pool_name"],
            search="dummy",
        )
        assert ret[0] == 200
        mock_call.assert_called_once_with(
            client.workflows_url,
            "list_work_pools",
            body_data=None,
            filters={"status": "ready"},
            pagination={"page": 1, "page_size": 10},
            sort=["work_pool_name"],
            search="dummy",
        )

    @patch.object(Client, "call_json_rpc")
    def test_get_work_pools(self, mock_call):
        """Test getting one or more work pools by name."""
        mock_call.return_value = (200, "OK", "text", {"work_pools": []})
        ret = client.get_work_pools(work_pool_names=["dev|one", "dev|two"])
        assert ret[0] == 200
        mock_call.assert_called_once_with(
            client.workflows_url,
            "get_work_pools",
            {"work_pool_names": ["dev|one", "dev|two"]},
        )

    @patch.object(Client, "call_json_rpc")
    def test_restart_worker(self, mock_call):
        """Test restarting a worker."""
        mock_call.return_value = (200, "OK", "text", "restarted")
        ret = client.restart_worker(worker_name="worker1")
        assert ret[0] == 200
        mock_call.assert_called_once_with(
            client.workflows_url,
            "restart_worker",
            {"worker_name": "worker1"},
        )
