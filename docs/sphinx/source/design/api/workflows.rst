Workflow 管理接口
=================

Workflow 接口用于查询 Prefect Worker、Work Pool 和 Work Queue，以及重启指定 Worker。
所有接口均需要管理员权限，统一使用 ``/v1/workflows`` 入口。

.. list-table:: Workflow 管理接口规范
   :widths: 20 20 30 30
   :header-rows: 1
   :align: left
   :class: longtable

   * - 用途
     - 方法
     - 请求参数
     - 返回值
   * - **列出所有 Worker**
     - **list_workers**

       URI: /v1/workflows/list_workers
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "method": "list_workers",
               "params": {
                 "body": {},
                 "query": {
                   "search": "worker",
                   "pagination": {"page": 1, "page_size": 50},
                   "sort": ["-worker_name"],
                   "filters": {}
                 }
               }
             }
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "result": {
                 "workers": [
                   {
                     "worker_name": "proc|dev|dummy",
                     "work_pool": "dev|dummy",
                     "device_name": "dummy",
                     "worker_status": "online",
                     "pid": 1234
                   }
                 ]
               }
             }

   * - **查询指定 Worker**
     - **get_worker**

       URI: /v1/workflows/get_worker
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "method": "get_worker",
               "params": {
                 "body": {
                   "worker_name": "proc|dev|dummy"
                 }
               }
             }
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "result": {
                 "worker_name": "proc|dev|dummy",
                 "work_pool": "dev|dummy",
                 "device_name": "dummy",
                 "worker_status": "online",
                 "pid": 1234
               }
             }

   * - **列出所有 Work Pool**
     - **list_work_pools**

       URI: /v1/workflows/list_work_pools
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "method": "list_work_pools",
               "params": {
                 "body": {},
                 "query": {
                   "pagination": {"page": 1, "page_size": 50},
                   "sort": ["work_pool_name"],
                   "filters": {"status": "ready"},
                   "search": "dummy"
                 }
               }
             }
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "result": {
                 "work_pools": [
                   {
                     "work_pool_name": "dev|dummy",
                     "work_pool_type": "dev",
                     "work_pool_infra_type": "process",
                     "concurrency_limit": 10,
                     "status": "ready",
                     "healthy": true,
                     "enable": true,
                     "queue_names": ["dev|dummy_1"],
                     "queues": [
                       {
                         "queue_name": "dev|dummy_1",
                         "concurrency_limit": 5,
                         "priority": 1,
                         "status": "ready",
                         "enable": true,
                         "healthy": true,
                         "late_runs_count": 2
                       }
                     ]
                   }
                 ]
               }
             }

   * - **查询指定 Work Pool**
     - **get_work_pools**

       URI: /v1/workflows/get_work_pools
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "method": "get_work_pools",
               "params": {
                 "body": {
                   "work_pool_names": ["dev|dummy", "mon|dummy"]
                 }
               }
             }
     - 返回结构同 ``list_work_pools``，仅包含指定的 Work Pool。任一名称不存在时返回 Not Found。

   * - **重启指定 Worker**
     - **restart_worker**

       URI: /v1/workflows/restart_worker
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "method": "restart_worker",
               "params": {
                 "body": {
                   "worker_name": "proc|dev|dummy"
                 }
               }
             }
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "result": {
                 "success": true,
                 "message": "worker proc|dev|dummy restarted successfully",
                 "worker_name": "proc|dev|dummy"
               }
             }

返回字段说明
------------

**list_workers / get_worker 返回字段：**

- ``worker_name``: Worker 名称。
- ``work_pool``: 所属 Work Pool 名称。
- ``device_name``: Worker 所属设备名称。
- ``worker_status``: Worker 状态（如 ``online``、``offline``、``no_workers``）。
- ``pid``: Worker 进程 PID，可能为 ``null``。

``list_workers`` 通过 ``workers`` 返回列表；``get_worker`` 直接返回单个 Worker。
Worker 不存在时，``get_worker`` 返回 Not Found。

**list_work_pools / get_work_pools 返回字段：**

- ``work_pools``: Work Pool 列表，每项包含：

  - ``work_pool_name``: Work Pool 名称。
  - ``work_pool_type``: QCOS Work Pool 类型，根据名称前缀解析为 ``dev``、``mon``、
    ``mgr`` 或 ``vdev``；无法识别时为 ``unknown``。
  - ``work_pool_infra_type``: 设施类型，即 Prefect 原生 Work Pool 类型，例如 ``process``。
  - ``concurrency_limit``: Pool 并发限制，``null`` 表示不限制。
  - ``status``: Prefect Pool 状态（如 ``ready``、``not_ready``、``paused``）。
  - ``healthy``: Pool 是否健康，由 ``status == ready`` 得出；状态未知时为 ``null``。
  - ``enable``: Pool 是否启用，由 Prefect ``is_paused`` 反向转换。
  - ``queue_names``: Pool 下所有队列名称，按队列优先级和名称排序。
  - ``queues``: 队列详情列表，每项包含：

    - ``queue_name``: 队列名称。
    - ``concurrency_limit``: 队列并发限制，``null`` 表示不限制。
    - ``priority``: 队列优先级，数值越小优先级越高。
    - ``status``: 队列状态。
    - ``enable``: 队列是否启用，由 Prefect ``is_paused`` 反向转换。
    - ``healthy``: Prefect 队列状态接口返回的健康标记。
    - ``late_runs_count``: 队列中延迟运行的 Flow Run 数量。

``healthy`` 和 ``late_runs_count`` 通过独立的 Prefect 队列状态接口获取；
单个队列状态查询失败时，这两个字段返回 ``null``，不影响其他队列信息。

**restart_worker 返回字段：**

- ``success``: 重启操作是否成功。
- ``message``: 操作详情信息。
- ``worker_name``: 被重启的 Worker 名称。
