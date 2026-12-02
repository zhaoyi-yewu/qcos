告警接口
================

告警接口通过 QCOS API 的 Alertmanager 反向代理提供告警查询能力。该接口是
Alertmanager HTTP API v2 的 REST 透传接口，不使用 JSON-RPC 2.0，也不会
在 QCOS 数据库中另外保存告警副本。

.. contents:: 目录
   :local:
   :depth: 3

接口配置与认证
--------------

服务端通过 ``[PROXY]`` 节的 ``ALERTMANAGER_BASE_URL`` 配置 Alertmanager
上游地址，例如 ``http://127.0.0.1:9093``。配置为空字符串时，代理端点不会
挂载，请求返回 HTTP 404。

接口遵循全局 ``AUTH_MODE``。``jwt`` 模式下必须携带以下请求头，否则返回
HTTP 401：

.. code-block:: text

   Authorization: Bearer <token>

查询告警
--------

.. list-table:: 告警查询接口规范
   :widths: 20 80
   :header-rows: 1
   :align: left

   * - 项目
     - 内容
   * - 方法
     - ``GET``
   * - URI
     - ``/v1/proxy/alertmanager/api/v2/alerts``
   * - 请求体
     - 无
   * - 成功响应
     - HTTP 200，响应体为 Alertmanager 告警对象组成的 JSON 数组

查询参数由反向代理原样传递给 Alertmanager。常用参数如下：

.. list-table::
   :widths: 18 15 67
   :header-rows: 1
   :align: left

   * - 参数
     - 类型
     - 说明
   * - ``active``
     - bool
     - 是否返回活跃告警，默认为 ``true``
   * - ``silenced``
     - bool
     - 是否返回被静默的告警，默认为 ``false``
   * - ``inhibited``
     - bool
     - 是否返回被抑制的告警，默认为 ``false``
   * - ``unprocessed``
     - bool
     - 是否返回尚未处理的告警，默认为 ``false``
   * - ``filter``
     - string
     - 标签匹配表达式，例如 ``alertname="HighCpu"``；可重复指定
   * - ``receiver``
     - string
     - 按接收者名称的正则表达式过滤

请求示例
~~~~~~~~

以下示例查询名为 ``HighCpu`` 的活跃告警，并排除被静默的告警：

.. code-block:: shell

   curl --get 'http://127.0.0.1:18400/v1/proxy/alertmanager/api/v2/alerts' \
     -H "Authorization: Bearer $QCOS_ACCESS_TOKEN" \
     --data-urlencode 'filter=alertname="HighCpu"' \
     --data-urlencode 'active=true' \
     --data-urlencode 'silenced=false'

响应示例
~~~~~~~~

.. code-block:: json

   [
     {
       "labels": {
         "alertname": "HighCpu",
         "instance": "127.0.0.1:18400",
         "severity": "critical"
       },
       "annotations": {
         "summary": "CPU usage is high"
       },
       "startsAt": "2026-11-26T08:00:00.000Z",
       "endsAt": "0001-01-01T00:00:00.000Z",
       "updatedAt": "2026-11-26T08:05:00.000Z",
       "generators": [
         "http://127.0.0.1:9090/graph?g0.expr=cpu_usage"
       ],
       "fingerprint": "abc123",
       "receivers": [
         {
           "name": "default"
         }
       ],
       "status": {
         "state": "active",
         "silencedBy": [],
         "inhibitedBy": []
       }
     }
   ]

告警字段
~~~~~~~~

.. list-table::
   :widths: 22 18 60
   :header-rows: 1
   :align: left

   * - 字段
     - 类型
     - 说明
   * - ``labels``
     - object
     - 告警标签；通常包含 ``alertname``、``severity`` 和 ``instance``
   * - ``annotations``
     - object
     - 告警注解；通常包含 ``summary`` 或 ``description``
   * - ``startsAt``
     - string
     - 告警开始时间，RFC3339 格式
   * - ``endsAt``
     - string
     - 告警结束时间，保留 Alertmanager 返回的原始值
   * - ``updatedAt``
     - string
     - 告警最近更新时间，RFC3339 格式
   * - ``generators``
     - array
     - 产生该告警的上游来源 URL 列表
   * - ``fingerprint``
     - string
     - 告警指纹，可用于客户端精确匹配告警
   * - ``receivers``
     - array
     - 接收该告警通知的 Alertmanager 接收者列表
   * - ``status.state``
     - string
     - 告警状态，例如 ``active``、``suppressed`` 或 ``unprocessed``
   * - ``status.silencedBy``
     - array
     - 使该告警静默的 silence ID 列表
   * - ``status.inhibitedBy``
     - array
     - 使该告警抑制的其他告警 fingerprint 列表

按 fingerprint 查询
-------------------

Alertmanager ``/api/v2/alerts`` 没有单独按 fingerprint 获取告警的 REST
端点。调用方应获取告警数组后，在客户端使用 ``fingerprint`` 字段精确匹配。
qcos-cli 的 ``show-alerts <fingerprint>`` 即采用此方式实现。

错误码
------

.. list-table::
   :widths: 20 80
   :header-rows: 1
   :align: left

   * - 状态码
     - 场景
   * - ``200``
     - 查询成功，包括返回空数组 ``[]`` 的情况
   * - ``400``
     - 查询参数或标签匹配表达式无效
   * - ``401``
     - JWT 认证模式下访问令牌缺失或无效
   * - ``404``
     - Alertmanager 代理未配置，或请求路径不存在
   * - ``502``
     - QCOS API 无法连接上游 Alertmanager
   * - ``503``
     - Alertmanager 或上游服务暂不可用
   * - ``504``
     - 上游 Alertmanager 读写超时

qcos-cli 在连接失败或收到 404、502、503、504 时，将显示
``alert manager is disabled``。

相关文档
--------

- 告警查询命令：:doc:`../../user-guide/cli/alerts`
- 反向代理接口：:doc:`proxy`
- 反向代理模块设计：:doc:`../module-design/reverse-proxy`
- 监控部署指南：:doc:`../../user-guide/deploy-guide/config-run-metrics`
