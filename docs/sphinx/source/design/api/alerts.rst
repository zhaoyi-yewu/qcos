告警接口
================

告警实例查询通过 QCOS API 的 Alertmanager 反向代理提供。该接口是
Alertmanager HTTP API v2 的 REST 透传接口，不使用 JSON-RPC 2.0，也不会
在 QCOS 数据库中另外保存告警副本。

除实例外，QCOS 还在 JSON-RPC ``/v1/alerts`` group 中提供告警规则管理、
告警目标（邮箱 / 钉钉 / webhook）配置，以及供 Alertmanager 推送告警的
webhook 接收端点，详见下文。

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

告警规则管理（JSON-RPC）
------------------------

告警规则管理接口位于 JSON-RPC ``/v1/alerts`` group，使用 JSON-RPC 2.0
协议，仅 ``admin`` 角色可调用，支持通过 API、WebUI「告警配置」页面和
CLI（``create-alert-rule`` 等命令）管理。用户通过该 group 创建的规则
保存在 QCOS SQL 数据库 ``alert_rules`` 表中；每次变更后，服务端将所有
启用规则（默认规则 + 用户规则）覆盖写入 Prometheus 规则文件（默认
``/etc/qcos/prometheus/rules/qcos-managed-alerts.yml``），并调用
Prometheus ``POST /-/reload`` 热加载。Prometheus 不提供规则写入 API，
因此采用「写文件 + reload」的方式生效；``prometheus.yml`` 的
``rule_files`` 也只加载这一个 managed 文件。

启动时的行为：数据库中一条规则都没有时，先从 ``qcos-default-alerts.yml`` 导入
内置默认规则再同步；数据库已有规则时跳过导入，直接按数据库内容覆盖
managed 文件并 reload。原始 ``qcos-default-alerts.yml`` 不会被修改或重命名。

.. list-table:: 告警规则接口规范
   :widths: 20 20 30 30
   :header-rows: 1
   :align: left
   :class: longtable

   * - 用途
     - 方法
     - 请求参数
     - 返回值

   * - **创建告警规则**
     - **create_alert_rule**

       URI: /v1/alerts/create_alert_rule
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "method": "create_alert_rule",
               "params": {
                 "body": {
                   "group_name": "qcos-user",
                   "alert_name": "QcosJobBacklog",
                   "expr": "total{status=\"queued\"} > 100",
                   "for_duration": "5m",
                   "labels": {"severity": "warning"},
                   "annotations": {"summary": "排队任务超过100个"},
                   "enabled": true
                 }
               }
             }
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "result": {
                 "id": "4d12c756-7e2d-468e-b689-178fc660bd7b",
                 "group_name": "qcos-user",
                 "alert_name": "QcosJobBacklog",
                 "expr": "total{status=\"queued\"} > 100",
                 "for_duration": "5m",
                 "labels": {"severity": "warning"},
                 "annotations": {"summary": "排队任务超过100个"},
                 "enabled": true,
                 "is_default": false,
                 "created_at": "2026-12-10T10:00:00",
                 "updated_at": "2026-12-10T10:00:00"
               },
               "error": null,
               "id": 1
             }

   * - **更新告警规则**
     - **update_alert_rule**

       URI: /v1/alerts/update_alert_rule
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "method": "update_alert_rule",
               "params": {
                 "body": {
                   "rule_id": "4d12c756-7e2d-468e-b689-178fc660bd7b",
                   "expr": "total{status=\"queued\"} > 200",
                   "enabled": true
                 }
               }
             }
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "result": {
                 "id": "4d12c756-7e2d-468e-b689-178fc660bd7b",
                 "group_name": "qcos-user",
                 "alert_name": "QcosJobBacklog",
                 "expr": "total{status=\"queued\"} > 200",
                 "for_duration": "5m",
                 "enabled": true,
                 "is_default": false,
                 "updated_at": "2026-12-10T10:30:00"
               },
               "error": null,
               "id": 1
             }

   * - **查询告警规则详情**
     - **get_alert_rule**

       URI: /v1/alerts/get_alert_rule
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "method": "get_alert_rule",
               "params": {
                 "body": {
                   "rule_id": "4d12c756-7e2d-468e-b689-178fc660bd7b"
                 }
               }
             }
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "result": {
                 "id": "4d12c756-7e2d-468e-b689-178fc660bd7b",
                 "group_name": "qcos-user",
                 "alert_name": "QcosJobBacklog",
                 "expr": "total{status=\"queued\"} > 200",
                 "for_duration": "5m",
                 "labels": {"severity": "warning"},
                 "annotations": {"summary": "排队任务超过100个"},
                 "enabled": true,
                 "is_default": false,
                 "created_at": "2026-12-10T10:00:00",
                 "updated_at": "2026-12-10T10:30:00"
               },
               "error": null,
               "id": 1
             }

   * - **查询告警规则列表**
     - **get_alert_rules**

       URI: /v1/alerts/get_alert_rules
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "method": "get_alert_rules",
               "params": {
                 // [可选] 过滤、分页、排序参数，与 body 并列在 params 顶层
                 "query": {
                   // [可选] 过滤条件，支持 group_name、alert_name、
                   // enabled、is_default、severity（匹配 labels.severity）
                   "filters": {
                     "group_name": "qcos-user",
                     "enabled": true
                   },
                   // [可选] 全局搜索关键字，对 alert_name、group_name、
                   // expr 做 OR 模糊匹配
                   "search": "backlog",
                   // [可选] 分页，不传返回全部
                   "pagination": {"page": 1, "page_size": 50},
                   // [可选] 排序，'-'前缀降序
                   "sort": ["-created_at"]
                 }
               }
             }
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "result": [
                 {
                   "id": "4d12c756-7e2d-468e-b689-178fc660bd7b",
                   "group_name": "qcos-user",
                   "alert_name": "QcosJobBacklog",
                   "expr": "total{status=\"queued\"} > 200",
                   "for_duration": "5m",
                   "labels": {"severity": "warning"},
                   "enabled": true,
                   "is_default": false
                 }
               ],
               "error": null,
               "id": 1
             }

   * - **批量删除告警规则**
     - **delete_alert_rules**

       URI: /v1/alerts/delete_alert_rules
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "method": "delete_alert_rules",
               "params": {
                 "body": {
                   "rule_ids": [
                     "4d12c756-7e2d-468e-b689-178fc660bd7b",
                     "5e4337a0-42d1-410b-827f-761ebd6df470"
                   ]
                 }
               }
             }
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "result": {
                 "results": [
                   {
                     "rule_id": "4d12c756-7e2d-468e-b689-178fc660bd7b",
                     "success": true,
                     "error": null
                   },
                   {
                     "rule_id": "5e4337a0-42d1-410b-827f-761ebd6df470",
                     "success": false,
                     "error": "Default alert rules cannot be deleted"
                   }
                 ]
               },
               "error": null,
               "id": 1
             }

   * - **导入默认告警规则**
     - **import_default_alert_rules**

       URI: /v1/alerts/import_default_alert_rules
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "method": "import_default_alert_rules",
               "params": {}
             }
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "result": {
                 "imported": 3,
                 "skipped": 27,
                 "sync_success": true,
                 "sync_error": null
               },
               "error": null,
               "id": 1
             }

   * - **同步告警规则到 Prometheus**
     - **sync_alert_rules**

       URI: /v1/alerts/sync_alert_rules
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "method": "sync_alert_rules",
               "params": {}
             }
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "result": {
                 "success": true,
                 "error": null
               },
               "error": null,
               "id": 1
             }

   * - **查询 Prometheus 已加载规则**
     - **get_prometheus_alert_rules**

       URI: /v1/alerts/get_prometheus_alert_rules
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "method": "get_prometheus_alert_rules",
               "params": {}
             }
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "result": {
                 "groups": [
                   {
                     "name": "qcos-alerts",
                     "file": "/etc/prometheus/rules/qcos-managed-alerts.yml",
                     "rules": [
                       {
                         "name": "QcosDeviceOffline",
                         "query": "qcos_device_online == 0",
                         "duration": 300,
                         "state": "inactive"
                       }
                     ]
                   }
                 ],
                 "error": null
               },
               "error": null,
               "id": 1
             }

规则由 ``group_name + alert_name`` 唯一标识（默认规则文件中存在跨分组
同名规则，例如 ``HostCpuUsageHigh``）。CLI 命令中规则可以使用 UUID 或
``group_name/alert_name`` 形式定位，详见
:doc:`../../user-guide/cli/alerts`。

数据库变更成功但 Prometheus 同步失败时，规则仍然保存；可通过
``sync_alert_rules`` 重试，或调用 ``get_prometheus_alert_rules`` 核对
Prometheus 实际加载的规则。

告警目标管理（JSON-RPC）
------------------------

告警目标（通知渠道）同样位于 ``/v1/alerts`` group，保存在
``alert_targets`` 表中，仅 ``admin`` 角色可调用，支持通过 API、
WebUI「告警配置」页面和 CLI（``create-alert-target`` 等命令）管理。

.. list-table:: 告警目标接口规范
   :widths: 20 20 30 30
   :header-rows: 1
   :align: left
   :class: longtable

   * - 用途
     - 方法
     - 请求参数
     - 返回值

   * - **创建告警目标**
     - **create_alert_target**

       URI: /v1/alerts/create_alert_target
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "method": "create_alert_target",
               "params": {
                 "body": {
                   "name": "ops-dingtalk",
                   "target_type": "dingtalk",
                   "enabled": true,
                   "config": {
                     "webhook_url": "https://oapi.dingtalk.com/robot/send?access_token=xxx",
                     "secret": "SECxxx",
                     "at_all": false
                   },
                   "template": null,
                   "subject_template": null
                 }
               }
             }
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "result": {
                 "id": "5e4337a0-42d1-410b-827f-761ebd6df470",
                 "name": "ops-dingtalk",
                 "target_type": "dingtalk",
                 "enabled": true,
                 "config": {
                   "webhook_url": "********",
                   "secret": "********",
                   "at_all": false
                 },
                 "template": null,
                 "subject_template": null,
                 "created_at": "2026-12-10T10:00:00",
                 "updated_at": "2026-12-10T10:00:00"
               },
               "error": null,
               "id": 1
             }

   * - **更新告警目标**
     - **update_alert_target**

       URI: /v1/alerts/update_alert_target
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "method": "update_alert_target",
               "params": {
                 "body": {
                   "target_id": "5e4337a0-42d1-410b-827f-761ebd6df470",
                   "enabled": false,
                   "config": {
                     "webhook_url": "********",
                     "at_all": true
                   }
                 }
               }
             }
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "result": {
                 "id": "5e4337a0-42d1-410b-827f-761ebd6df470",
                 "name": "ops-dingtalk",
                 "target_type": "dingtalk",
                 "enabled": false,
                 "config": {
                   "webhook_url": "********",
                   "at_all": true
                 },
                 "updated_at": "2026-12-10T10:30:00"
               },
               "error": null,
               "id": 1
             }

   * - **查询告警目标详情**
     - **get_alert_target**

       URI: /v1/alerts/get_alert_target
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "method": "get_alert_target",
               "params": {
                 "body": {
                   "target_id": "5e4337a0-42d1-410b-827f-761ebd6df470"
                 }
               }
             }
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "result": {
                 "id": "5e4337a0-42d1-410b-827f-761ebd6df470",
                 "name": "ops-dingtalk",
                 "target_type": "dingtalk",
                 "enabled": true,
                 "config": {
                   "webhook_url": "********",
                   "secret": "********",
                   "at_all": false
                 },
                 "template": null,
                 "subject_template": null,
                 "created_at": "2026-12-10T10:00:00",
                 "updated_at": "2026-12-10T10:00:00"
               },
               "error": null,
               "id": 1
             }

   * - **查询告警目标列表**
     - **get_alert_targets**

       URI: /v1/alerts/get_alert_targets
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "method": "get_alert_targets",
               "params": {
                 // [可选] 过滤、分页、排序参数，与 body 并列在 params 顶层
                 "query": {
                   // [可选] 过滤条件，支持 name、target_type、enabled
                   "filters": {
                     "target_type": "dingtalk",
                     "enabled": true
                   },
                   // [可选] 全局搜索关键字，对 name、target_type
                   // 做 OR 模糊匹配
                   "search": "ops",
                   // [可选] 分页，不传返回全部
                   "pagination": {"page": 1, "page_size": 50},
                   // [可选] 排序，'-'前缀降序
                   "sort": ["-created_at"]
                 }
               }
             }
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "result": [
                 {
                   "id": "5e4337a0-42d1-410b-827f-761ebd6df470",
                   "name": "ops-dingtalk",
                   "target_type": "dingtalk",
                   "enabled": true,
                   "config": {
                     "webhook_url": "********",
                     "at_all": false
                   }
                 }
               ],
               "error": null,
               "id": 1
             }

   * - **批量删除告警目标**
     - **delete_alert_targets**

       URI: /v1/alerts/delete_alert_targets
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "method": "delete_alert_targets",
               "params": {
                 "body": {
                   "target_ids": [
                     "5e4337a0-42d1-410b-827f-761ebd6df470",
                     "00000000-0000-0000-0000-000000000002"
                   ]
                 }
               }
             }
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "result": {
                 "results": [
                   {
                     "target_id": "5e4337a0-42d1-410b-827f-761ebd6df470",
                     "success": true,
                     "error": null
                   },
                   {
                     "target_id": "00000000-0000-0000-0000-000000000002",
                     "success": false,
                     "error": "Alert target not found"
                   }
                 ]
               },
               "error": null,
               "id": 1
             }

   * - **测试告警目标**
     - **test_alert_target**

       URI: /v1/alerts/test_alert_target
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "method": "test_alert_target",
               "params": {
                 "body": {
                   "target_id": "5e4337a0-42d1-410b-827f-761ebd6df470"
                 }
               }
             }
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "result": {
                 "success": true,
                 "error": null
               },
               "error": null,
               "id": 1
             }

   * - **接收 Alertmanager webhook**
     - **receive_alertmanager_webhook**

       URI: /v1/alerts/receive_alertmanager_webhook
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "id": 1,
               "method": "receive_alertmanager_webhook",
               "params": {
                 "body": {
                   "payload": {
                     "status": "firing",
                     "alerts": []
                   }
                 }
               }
             }
     - .. container:: table-code-small-font

          .. code-block:: json

             {
               "jsonrpc": "2.0",
               "result": {
                 "delivered": 2,
                 "failed": 0,
                 "results": [
                   {
                     "target_id": "5e4337a0-42d1-410b-827f-761ebd6df470",
                     "target_name": "ops-dingtalk",
                     "target_type": "dingtalk",
                     "alertname": "QcosDeviceOffline",
                     "success": true,
                     "error": null
                   }
                 ]
               },
               "error": null,
               "id": 1
             }

各类目标的 ``config`` 字段：

.. list-table::
   :widths: 15 85
   :header-rows: 1
   :align: left

   * - 类型
     - 配置字段
   * - ``email``
     - ``smtp_host``、``smtp_port``、``smtp_from``、``smtp_username``、
       ``smtp_password``、``use_ssl``、``use_tls``、``receivers``
       （邮箱地址列表）
   * - ``dingtalk``
     - ``webhook_url`` （机器人地址，含 access_token）、``secret``
       （可选，加签密钥）、``at_mobiles``、``at_all``
   * - ``webhook``
     - ``url``、``method`` （默认 POST）、``headers`` （JSON 对象）

密码、secret、token、钉钉 ``webhook_url`` 等敏感值在数据库中使用 Fernet
加密存储，接口响应中以掩码返回。

``template`` 为消息内容模板，使用 ``string.Template`` 语法
（``$status``、``$alertname``、``$severity``、``$instance``、
``$summary``、``$description``、``$startsAt``、``$endsAt`` 等），留空
使用内置默认模板；``subject_template`` 仅用于邮件主题。

``test_alert_target`` 仅传 ``target_id`` 时测试已保存目标；传
``target_type`` + ``config`` 时按当前提交的配置（如编辑表单中尚未保存
的内容）测试，此时同时传 ``target_id`` 可将掩码敏感字段还原为已保存值。

``receive_alertmanager_webhook`` 供受信任的内部调用；Alertmanager 实际
调用的是下方的 REST 端点 ``POST /v1/alerts/webhook``。

CLI 命令中目标可以使用 UUID 或名称定位，详见
:doc:`../../user-guide/cli/alerts`。

更新字段语义说明
----------------

update_alert_rule 和 update_alert_target 接口支持以下字段更新语义：

- **不更新字段**：请求中不传该字段，保持原值不变

- **取消设置字段（unset）**：将字段值显式设为 ``null``，取消设置该字段。
  适用于 update_alert_target 的 ``template``、``subject_template``

- **整体替换**：update_alert_rule 的 ``labels``、``annotations`` 和
  update_alert_target 的 ``config`` 传入即整体替换原值；
  ``config`` 中的敏感字段提交掩码 ``********`` 表示保留已存储的原值

- **默认规则只读**：update_alert_rule 作用于默认规则时仅允许修改
  ``enabled`` 字段

权限说明
--------

- **create_alert_rule** / **update_alert_rule** / **delete_alert_rules**：
  需要 admin 角色
- **get_alert_rule** / **get_alert_rules**：需要 admin 角色
- **import_default_alert_rules** / **sync_alert_rules** /
  **get_prometheus_alert_rules**：需要 admin 角色
- **create_alert_target** / **update_alert_target** /
  **delete_alert_targets** / **test_alert_target**：需要 admin 角色
- **get_alert_target** / **get_alert_targets**：需要 admin 角色
- **receive_alertmanager_webhook**：需要 admin 角色；Alertmanager
  实际使用的 REST 端点 ``POST /v1/alerts/webhook`` 按 webhook
  安全约束校验

Alertmanager Webhook 接收（REST）
---------------------------------

Alertmanager 发送的是原生 webhook JSON（非 JSON-RPC 封装），因此 QCOS
提供普通 REST 端点接收：

.. list-table::
   :widths: 20 80
   :header-rows: 1
   :align: left

   * - 项目
     - 内容
   * - 方法
     - ``POST``
   * - URI
     - ``/v1/alerts/webhook``
   * - 请求体
     - Alertmanager webhook JSON（含 ``status``、``alerts`` 等）
   * - 成功响应
     - HTTP 200，``{"status": "success", "delivered": N, "failed": M}``

安全约束：

- 默认仅接受 loopback 来源（``[ALERTS].WEBHOOK_LOCAL_ONLY = true``）；
- 配置 ``[ALERTS].WEBHOOK_TOKEN`` 后，请求必须携带
  ``X-Qcos-Alert-Token`` 请求头，或
  ``Authorization: <type> <token>`` 形式的凭证；
- 请求体上限 5 MiB。

默认 ``alertmanager.yml`` 已将所有告警（firing 和 resolved）转发到
``http://127.0.0.1:18400/v1/alerts/webhook``，QCOS 收到后向所有启用
的目标分发通知；单个目标发送失败不影响其他目标。

相关文档
--------

- 告警查询命令：:doc:`../../user-guide/cli/alerts`
- 告警模块设计：:doc:`../module-design/alerts`
- 反向代理接口：:doc:`proxy`
- 反向代理模块设计：:doc:`../module-design/reverse-proxy`
- 监控部署指南：:doc:`../../user-guide/deploy-guide/config-run-metrics`
