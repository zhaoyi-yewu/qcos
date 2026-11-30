告警查询命令
----------------------

告警查询命令通过 QCOS API 的 Alertmanager 反向代理获取告警，支持以表格
列出当前告警，以及按 fingerprint 查看单条告警的完整信息。命令位于
qcos-cli 帮助信息的 ``[Alerts]`` 分组下。

使用这些命令前，需要在服务端配置 ``[PROXY].ALERTMANAGER_BASE_URL``。
启用 JWT 认证时，还需要先通过 ``qcos-cli login`` 获取访问令牌。

告警列表
***************

列出 Alertmanager 返回的当前告警

命令行参数
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 获取当前告警列表
   usage: qcos-cli list-alerts [-h]

   List current alerts from Alertmanager.

典型场景示例
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 查询当前告警
   qcos-cli list-alerts

输出字段
~~~~~~~~~~~~~~~

.. list-table::
   :widths: 20 80
   :header-rows: 1
   :align: left

   * - 字段
     - 说明
   * - ``FINGERPRINT``
     - 告警指纹，可作为 ``show-alerts`` 的查询参数
   * - ``ALERTNAME``
     - 告警名称，取自 ``labels.alertname``
   * - ``SEVERITY``
     - 告警级别，取自 ``labels.severity``
   * - ``INSTANCE``
     - 告警实例，取自 ``labels.instance``
   * - ``STATUS``
     - Alertmanager 返回的告警状态，取自 ``status.state``
   * - ``STARTS_AT``
     - 告警开始时间，保留 Alertmanager 返回的 RFC3339 格式
   * - ``ENDS_AT``
     - 告警结束时间，保留 Alertmanager 返回的原始值
   * - ``SUMMARY``
     - 告警摘要，优先使用 ``annotations.summary``；未设置时使用
       ``annotations.description``

查询结果末尾显示 ``Total alerts: N``。告警列表为空时显示：

.. code-block:: text

   No alerts found

告警详情
***************

根据 fingerprint 查询并显示一条告警的完整信息

命令行参数
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 按 fingerprint 查询告警详情
   usage: qcos-cli show-alerts [-h] fingerprint

   Show details of an Alertmanager alert by fingerprint.

   positional arguments:
     fingerprint  Alert fingerprint shown by list-alerts

典型场景示例
~~~~~~~~~~~~~~~

先执行 ``qcos-cli list-alerts`` 获取 ``FINGERPRINT``，再查询详情：

.. code-block:: shell

   # 查看 fingerprint 为 abc123 的告警
   qcos-cli show-alerts abc123

该命令重新获取告警列表，并在客户端按 fingerprint 精确匹配。输出内容包括
标签、注解、接收者、状态、起止时间、更新时间和 generator URL 等
Alertmanager 原始字段。未找到匹配项时显示：

.. code-block:: text

   Alert with fingerprint 'abc123' not found

Alertmanager 不可用
*******************

以下情况表示 qcos-cli 无法通过 QCOS API 获取 Alertmanager 告警：

- ``ALERTMANAGER_BASE_URL`` 未配置，代理端点返回 HTTP 404。
- 连接 QCOS API 或上游 Alertmanager 失败。
- 代理返回 HTTP 502、503 或 504。

此时 ``list-alerts`` 和 ``show-alerts`` 均显示：

.. code-block:: text

   alert manager is disabled

可先执行 ``qcos-cli get-proxy alertmanager`` 检查该代理的配置和健康
状态，再检查 QCOS API 服务及 Alertmanager 服务是否正常运行。

相关文档
***************

- 代理健康检查命令：:doc:`proxy`
- 告警查询接口：:doc:`../../design/api/alerts`
- 监控部署指南：:doc:`../deploy-guide/config-run-metrics`
