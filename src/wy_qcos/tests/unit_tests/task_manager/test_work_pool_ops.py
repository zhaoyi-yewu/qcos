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

"""Unit tests for worker and work pool query operations."""

import asyncio
import concurrent.futures
from unittest import mock

import pytest
from prefect.client.schemas.objects import WorkPoolStatus, WorkQueueStatus

from wy_qcos.task_manager.task_manager import TaskFlowManager


@pytest.fixture
def task_manager():
    """Provide a TaskFlowManager instance with a mocked async client."""
    manager = TaskFlowManager()
    manager._client = mock.AsyncMock()
    manager.loop = asyncio.new_event_loop()
    yield manager
    manager.loop.close()


def _make_pool(name="dev|dummy", status=WorkPoolStatus.READY):
    """Build a mock work pool object."""
    pool = mock.Mock()
    pool.name = name
    pool.type = "process"
    pool.concurrency_limit = 10
    pool.status = status
    pool.is_paused = False
    return pool


def _make_queue(
    queue_id,
    name,
    priority,
    status=WorkQueueStatus.READY,
    is_paused=False,
):
    """Build a mock work queue object."""
    queue = mock.Mock()
    queue.id = queue_id
    queue.name = name
    queue.priority = priority
    queue.concurrency_limit = 5
    queue.status = status
    queue.is_paused = is_paused
    return queue


def _make_queue_status(healthy=True, late_runs_count=0):
    """Build a mock work queue status object."""
    queue_status = mock.Mock()
    queue_status.healthy = healthy
    queue_status.late_runs_count = late_runs_count
    return queue_status


class TestGetWorker:
    """Tests for TaskFlowManager.get_worker."""

    def test_get_worker(self, task_manager):
        """Return the worker whose name matches exactly."""
        workers = [
            {"worker_name": "proc|dev|one", "work_pool": "dev|one"},
            {"worker_name": "proc|dev|two", "work_pool": "dev|two"},
        ]
        with mock.patch.object(
            TaskFlowManager, "list_workers", return_value=workers
        ):
            assert task_manager.get_worker("proc|dev|two") == workers[1]
            assert task_manager.get_worker("missing") is None


class TestWorkPoolQueries:
    """Tests for work pool list and detail queries."""

    def test_work_pool_type_from_name(self):
        """Parse QCOS pool types and mark unknown prefixes explicitly."""
        for pool_type in ("dev", "mon", "mgr", "vdev"):
            pool_name = f"{pool_type}|dummy"
            assert TaskFlowManager._get_work_pool_type(pool_name) == pool_type
        assert TaskFlowManager._get_work_pool_type("other|dummy") == "unknown"

    def test_no_client(self, task_manager):
        """Return empty results when the Prefect client is unavailable."""
        task_manager._client = None
        assert task_manager.list_work_pools() == []
        assert task_manager.get_work_pools(["dev|dummy"]) == []
        assert task_manager.get_work_pools([]) == []

    def test_list_work_pools_with_queue_details(self, task_manager):
        """Return pool concurrency, health, and sorted queue details."""
        pool = _make_pool()
        low_priority_queue = _make_queue("queue-2", "dev|dummy_2", 2)
        high_priority_queue = _make_queue(
            "queue-1",
            "dev|dummy_1",
            1,
            status=WorkQueueStatus.PAUSED,
            is_paused=True,
        )
        task_manager._client.read_work_pools.return_value = [pool]
        task_manager._client.read_work_queues.return_value = [
            low_priority_queue,
            high_priority_queue,
        ]
        task_manager._client.read_work_queue_status.side_effect = [
            _make_queue_status(healthy=True, late_runs_count=2),
            _make_queue_status(healthy=False, late_runs_count=3),
        ]

        result = task_manager.list_work_pools()

        assert len(result) == 1
        pool_info = result[0]
        assert pool_info["work_pool_name"] == "dev|dummy"
        assert pool_info["work_pool_type"] == "dev"
        assert pool_info["work_pool_infra_type"] == "process"
        assert pool_info["concurrency_limit"] == 10
        assert pool_info["status"] == "ready"
        assert pool_info["healthy"] is True
        assert pool_info["enable"] is True
        assert pool_info["queue_names"] == [
            "dev|dummy_1",
            "dev|dummy_2",
        ]
        first_queue = pool_info["queues"][0]
        assert first_queue["queue_name"] == "dev|dummy_1"
        assert first_queue["concurrency_limit"] == 5
        assert first_queue["priority"] == 1
        assert first_queue["status"] == "paused"
        assert first_queue["enable"] is False
        assert first_queue["healthy"] is False
        assert first_queue["late_runs_count"] == 3
        assert pool_info["queues"][1]["late_runs_count"] == 2
        task_manager._client.read_work_queues.assert_awaited_once_with(
            limit=200,
            offset=0,
            work_pool_name="dev|dummy",
        )

    def test_queue_status_failure_degrades_to_none(self, task_manager):
        """Keep queue details when its separate health query fails."""
        pool = _make_pool(status=WorkPoolStatus.NOT_READY)
        queue = _make_queue("queue-1", "dev|dummy_1", 1)
        task_manager._client.read_work_pools.return_value = [pool]
        task_manager._client.read_work_queues.return_value = [queue]
        task_manager._client.read_work_queue_status.side_effect = RuntimeError(
            "status unavailable"
        )

        result = task_manager.list_work_pools()

        assert result[0]["healthy"] is False
        assert result[0]["queues"][0]["healthy"] is None
        assert result[0]["queues"][0]["late_runs_count"] is None

    def test_queue_status_queries_are_bounded(self, task_manager):
        """Limit concurrent queue health requests to the configured cap."""
        pool = _make_pool()
        queues = [
            _make_queue(f"queue-{index}", f"dev|dummy_{index}", index)
            for index in range(1, 7)
        ]
        task_manager._client.read_work_pools.return_value = [pool]
        task_manager._client.read_work_queues.return_value = queues
        active = 0
        max_active = 0

        async def read_status(queue_id):
            nonlocal active, max_active
            active += 1
            max_active = max(max_active, active)
            await asyncio.sleep(0.01)
            active -= 1
            return _make_queue_status()

        task_manager._client.read_work_queue_status.side_effect = read_status
        with mock.patch.object(
            TaskFlowManager, "_WORK_POOL_QUERY_CONCURRENCY", 2
        ):
            result = task_manager.list_work_pools()

        assert len(result[0]["queues"]) == 6
        assert max_active == 2

    def test_work_pool_query_timeout(self, task_manager):
        """Stop waiting when a work pool query exceeds its deadline."""
        with mock.patch.object(
            TaskFlowManager, "_WORK_POOL_QUERY_TIMEOUT", 0.01
        ):
            with pytest.raises(asyncio.TimeoutError):
                task_manager._run_work_pool_query(asyncio.sleep(1))

    def test_work_pool_query_on_persistent_loop(self, task_manager):
        """Complete queued queries without stopping the shared loop."""
        task_manager._start_loop_thread()
        try:
            with concurrent.futures.ThreadPoolExecutor(
                max_workers=2
            ) as executor:
                futures = [
                    executor.submit(
                        task_manager._run_work_pool_query,
                        asyncio.sleep(0.01, result=index),
                    )
                    for index in range(2)
                ]
                assert [future.result(timeout=2) for future in futures] == [
                    0,
                    1,
                ]
        finally:
            task_manager.loop.call_soon_threadsafe(task_manager.loop.stop)
            task_manager._loop_thread.join(timeout=2)
        assert not task_manager._loop_thread.is_alive()

    def test_get_selected_work_pools(self, task_manager):
        """Read each requested pool and preserve the request order."""
        pool_one = _make_pool("dev|one")
        pool_two = _make_pool("dev|two")
        task_manager._client.read_work_pool.side_effect = [
            pool_two,
            pool_one,
        ]
        task_manager._client.read_work_queues.return_value = []

        result = task_manager.get_work_pools(["dev|two", "dev|one"])

        assert [item["work_pool_name"] for item in result] == [
            "dev|two",
            "dev|one",
        ]
        assert task_manager._client.read_work_pool.await_args_list == [
            mock.call("dev|two"),
            mock.call("dev|one"),
        ]
