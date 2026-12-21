Workflow 管理命令
-----------------

Workflow 管理命令用于查询 Prefect Worker、Work Pool 和 Work Queue，或重启指定 Worker。
这些命令属于 ``[Workflow]`` 分组，需要管理员权限。

列出所有 Worker
***************

.. code-block:: shell

   # 列出所有 Prefect Worker
   usage: qcos-cli list-workers [-h] [-f {json,shell,table,value,yaml}] [-c COLUMN]
                                [--noindent] [--prefix PREFIX] [--max-width <integer>]
                                [--fit-width] [--print-empty]

   List all prefect workers with name and status.

典型场景示例
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 列出所有 Prefect Worker 及其状态
   qcos-cli list-workers

查询指定 Worker
***************

根据 Worker 名称查询所属 Work Pool、设备、运行状态和进程 PID。Worker 不存在时返回错误。
结果以 ``Field``、``Value`` 两列显示。

.. code-block:: shell

   usage: qcos-cli get-worker [-h] worker_name

   # 查询指定 Worker
   qcos-cli get-worker "proc|dev|dummy"

列出所有 Work Pool
******************

查询所有 Prefect Work Pool 的并发限制、状态、健康标记、启用状态和队列名称列表。

.. code-block:: shell

   usage: qcos-cli list-work-pools [-h] [--page PAGE] [--page-size PAGE_SIZE]
                                   [--sort SORT] [--filter KEY=VALUE [KEY=VALUE ...]]
                                   [--search SEARCH]

   # 列出所有 Work Pool
   qcos-cli list-work-pools

   # 仅列出 ready 状态的 Work Pool
   qcos-cli list-work-pools --filter status=ready

   # 按名称排序并分页
   qcos-cli list-work-pools --sort work_pool_name --page 1 --page-size 20

输出字段包括 ``work_pool_name``、``work_pool_type``、``work_pool_infra_type``、
``concurrency_limit``、``status``、``healthy``、``enable`` 和 ``queue_names``。
其中 ``work_pool_type`` 为名称前缀对应的 ``dev``、``mon``、``mgr``、``vdev``
或 ``unknown``，``work_pool_infra_type`` 为设施类型（Prefect 原生类型，如 ``process``）。

查询指定 Work Pool 及队列详情
*****************************

查询一个 Work Pool，并以 ``Field``、``Value`` 两列显示 Pool 属性及所有队列详情。
Pool 名称可通过 ``list-work-pools`` 获取，名称不存在时返回错误。

.. code-block:: shell

   usage: qcos-cli get-work-pools [-h] WORK_POOL

   # 查询指定 Work Pool
   qcos-cli get-work-pools "dev|dummy"

输出的 ``queue_names`` 字段为队列名称列表，``queues`` 字段为队列详情列表，包含：

- Pool：名称、QCOS 工作池类型、设施类型、并发限制、状态、健康标记和启用状态。
- Queue：名称、并发限制、优先级、状态、启用状态、健康标记和
  ``late_runs_count`` （延迟运行的 Flow Run 数量）。

``concurrency_limit`` 为空表示不限制；``enable`` 由 Prefect 的
``is_paused`` 反向转换。单个队列健康状态查询失败时，其 ``healthy`` 和
``late_runs_count`` 显示为空，不影响其他队列信息。

重启指定 Worker
***************

根据 Worker 名称动态重启对应的 Prefect Worker 进程。Worker 名称可通过
``list-workers`` 命令获取。

.. code-block:: shell

   # 重启指定 Prefect Worker
   usage: qcos-cli restart-worker [-h] worker_name

   Restart a single prefect worker by worker name.

   positional arguments:
     worker_name    Name of the prefect worker to restart

典型场景示例
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 重启指定 Worker
   qcos-cli restart-worker "proc|dev|dummy"

.. note::

   重启操作会先终止目标进程再重新拉起，期间该 Worker 处理的作业会受影响，请谨慎操作。

分页、排序与过滤
****************

Worker 和 Work Pool 的 list 命令支持以下服务端参数：

.. code-block:: shell

    # 分页查询（第1页，每页20条）
    qcos-cli list-workers --page 1 --page-size 20

    # 获取全部记录（不分页）
    qcos-cli list-workers --page-size -1

    # 按字段排序（'-'前缀表示降序）
    qcos-cli list-workers --sort=-device_name

    # 多字段排序
    qcos-cli list-workers --sort=-device_name,worker_name

    # 服务端过滤（key=value）
    qcos-cli list-work-pools --filter status=ready

    # 多条件过滤
    qcos-cli list-workers --filter device_name=dummy --filter worker_status=online

WebUI 查看工作池与工作器
************************

管理员可在 WebUI 的设备管理下通过独立页面查看 Workflow 运行状态：

- “工作池列表”菜单位于“工作器列表”上方，支持分页、搜索、过滤和排序，并展示
  QCOS 工作池类型（``dev/mon/mgr/vdev``）、设施类型（Prefect 原生类型）、
  并发限制、状态、健康状态、启用状态及队列名称。
- 工作队列单元格按综合状态着色：任一队列的健康状态、启用状态或 ``status``
  不满足 ``healthy=true``、``enable=true``、``status=ready`` 时显示浅红色；
  所有队列均满足时显示浅绿色，空队列保持默认背景。
- 点击工作池名称或“查看详情”按钮可进入工作池详情页，查看 Pool 属性以及每个
  Queue 的并发限制、优先级、状态、启用状态、健康状态和延迟运行数；返回按钮和
  菜单高亮均指向工作池列表。
- 工作器记录中的工作池名称可直接链接到对应工作池详情页；点击工作器查看按钮
  可进入工作器详情页。
- 工作器列表及详情接口统一使用 ``/v1/workflows``，工作器详情通过 ``get_worker``
  精确查询，无需加载全部 Worker。
