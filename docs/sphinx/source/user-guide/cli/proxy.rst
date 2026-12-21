反向代理命令
----------------------

反向代理命令用于查询 Prometheus、Alertmanager、VictoriaLogs 等监控组件的
代理配置和健康状态。组件地址由服务端 ``[PROXY]`` 配置节管理，qcos-cli 不需要
直接访问各组件的独立端口。启用 JWT 认证时，``list-proxies`` 和
``get-proxy`` 需要管理员角色。

代理健康状态列表
****************

查询所有已注册代理目标的健康状态

命令行参数
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 获取反向代理上游健康状态
   usage: qcos-cli list-proxies [-h]

   List reverse-proxy upstream health status.

典型场景示例
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 查询 Prometheus、Alertmanager、VictoriaLogs 等组件的健康状态
   qcos-cli list-proxies

输出字段
~~~~~~~~~~~~~~~

.. list-table::
   :widths: 20 80
   :header-rows: 1
   :align: left

   * - 字段
     - 说明
   * - ``NAME``
     - 代理目标名称，例如 ``prometheus``、``alertmanager``
   * - ``STATUS``
     - 健康状态：``online``、``offline`` 或 ``disabled``
   * - ``ENABLED``
     - 是否已配置并启用该代理目标
   * - ``HEALTHY``
     - 上游健康探测是否通过
   * - ``LATENCY_MS``
     - 健康探测耗时，单位为毫秒；未成功探测时显示 ``-``
   * - ``BASE_URL``
     - 服务端配置的上游组件地址；未配置时为空
   * - ``PATH``
     - QCOS API 中的代理挂载路径
   * - ``DETAIL``
     - 探测失败或未配置的详细原因

单个代理健康状态
****************

按名称查询一个代理目标，只探测该目标，不访问其他上游服务。

命令行参数
~~~~~~~~~~~~~~~

.. code-block:: shell

   usage: qcos-cli get-proxy [-h] PROXY_NAME

   Get one reverse-proxy upstream by name.

``PROXY_NAME`` 为 ``list-proxies`` 输出中的 ``NAME``，例如
``prometheus``、``alertmanager`` 或 ``victorialogs``。

典型场景示例
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 只查询 Prometheus 代理的配置和健康状态
   qcos-cli get-proxy prometheus

输出使用 ``Field`` / ``Value`` 两列展示，字段与 ``list-proxies`` 相同；
``latency_ms`` 为 ``null`` 时也会保留该字段。代理名未注册时，命令通过
JSON-RPC ``-404`` 错误提示 ``Proxy: '<name>' is not found``。

配置说明
~~~~~~~~~~~~~~~

代理目标通过服务端配置文件中的以下配置项设置：

- ``[PROXY].PROMETHEUS_BASE_URL``：Prometheus 地址。
- ``[PROXY].ALERTMANAGER_BASE_URL``：Alertmanager 地址。
- ``[PROXY].VICTORIALOGS_BASE_URL``：VictoriaLogs 地址。

配置项为空字符串时，对应代理端点不会挂载，健康状态显示为 ``disabled``。
修改配置后需要重启 QCOS API 服务，再重新执行健康检查。

相关文档
~~~~~~~~~~~~~~~

- 告警查询命令：:doc:`alerts`
- 反向代理接口：:doc:`../../design/api/proxy`
- 监控部署指南：:doc:`../deploy-guide/config-run-metrics`
