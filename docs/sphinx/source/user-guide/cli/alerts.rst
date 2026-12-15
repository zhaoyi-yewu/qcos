告警命令
----------------------

告警命令位于 qcos-cli 帮助信息的 ``[Alerts]`` 分组下，涵盖三部分：
当前告警查询（``list-alerts``/``show-alerts``）、告警规则管理
（增删改查）和告警目标管理（通知渠道配置与测试）。

告警查询
----------------------

告警查询命令通过 QCOS API 的 Alertmanager 反向代理获取告警，支持以表格
列出当前告警，以及按 fingerprint 查看单条告警的完整信息。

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

告警规则管理命令
----------------------

告警规则管理命令通过 JSON-RPC ``/v1/alerts`` group 管理存储在 QCOS
数据库中的告警规则。规则分为两类：

- **默认规则**：从 ``etc/prometheus/rules/qcos-default-alerts.yml``
  导入，只读，仅支持启用/禁用，不能删除。
- **用户规则**：通过 ``create-alert-rule`` 创建，支持完整的增删改查。

启用状态的规则会被物化为 Prometheus 规则文件并通过 ``/-/reload``
生效，规则的增删改会自动触发同步。这些命令需要管理员角色权限。

告警规则创建
***************

创建用户告警规则并同步到 Prometheus

命令行参数
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 创建告警规则
   usage: qcos-cli create-alert-rule [-h] --group-name GROUP_NAME --expr EXPR
                                     [--for-duration FOR_DURATION]
                                     [--severity {critical,warning,info}]
                                     [--label KEY=VALUE [KEY=VALUE ...]]
                                     [--annotation KEY=VALUE [KEY=VALUE ...]]
                                     [--disabled]
                                     alert_name

   Create a user alert rule and sync it to Prometheus.

   positional arguments:
     alert_name            Alert name ([a-zA-Z_][a-zA-Z0-9_]*)

   options:
     -h, --help            show this help message and exit
     --group-name GROUP_NAME
                           Prometheus rule group name
     --expr EXPR           PromQL expression, e.g. 'up == 0'
     --for-duration FOR_DURATION
                           For duration '<number>[smhdwy]', e.g. 5m; empty means
                           0 (default: empty)
     --severity {critical,warning,info}
                           Alert severity stored as labels.severity
     --label KEY=VALUE [KEY=VALUE ...]
                           Rule label (can be specified multiple times), e.g.
                           --label severity=critical team=quantum
     --annotation KEY=VALUE [KEY=VALUE ...]
                           Rule annotation (can be specified multiple times),
                           e.g. --annotation summary='Device offline'
     --disabled            Create the rule in disabled state (default: enabled)

典型场景示例
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 创建一条设备离线告警规则（默认启用）
   qcos-cli create-alert-rule MyDeviceOffline \
       --group-name qcos-user-alerts \
       --expr 'up{job="qcos"} == 0' \
       --for-duration 5m \
       --severity critical \
       --annotation summary='设备离线' \
       --annotation description='设备超过 5 分钟未上报指标'

   # 创建一条暂不启用的规则
   qcos-cli create-alert-rule MyJobFailures \
       --group-name qcos-user-alerts \
       --expr 'increase(qcos_job_failures_total[1h]) > 10' \
       --severity warning \
       --disabled

说明：

- ``alert_name`` 必须匹配 ``[a-zA-Z_][a-zA-Z0-9_]*``；
  ``group_name`` 仅允许字母、数字、``_``、``-``、``.``。
- ``--for-duration`` 格式为 ``<number>[smhdwy]``（如 ``5m``），
  缺省为空表示立即触发。
- ``--severity`` 是 ``labels.severity`` 的快捷方式，取值为
  ``critical``、``warning``、``info``；与 ``--label`` 同时使用时
  会合并到 labels 中。

告警规则更新
***************

按规则 ID 或 ``group_name/alert_name`` 更新告警规则

命令行参数
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 更新告警规则
   usage: qcos-cli update-alert-rule [-h] [--group-name GROUP_NAME]
                                     [--alert-name ALERT_NAME] [--expr EXPR]
                                     [--for-duration FOR_DURATION]
                                     [--severity {critical,warning,info}]
                                     [--label KEY=VALUE [KEY=VALUE ...]]
                                     [--annotation KEY=VALUE [KEY=VALUE ...]]
                                     [--enable | --disable]
                                     rule_id

   Update an alert rule by ID or group_name/alert_name.

   positional arguments:
     rule_id               Alert rule ID (UUID) or 'group_name/alert_name'

   options:
     -h, --help            show this help message and exit
     --group-name GROUP_NAME
                           Prometheus rule group name
     --alert-name ALERT_NAME
                           Alert name
     --expr EXPR           PromQL expression
     --for-duration FOR_DURATION
                           For duration '<number>[smhdwy]', e.g. 5m; pass '' to
                           clear
     --severity {critical,warning,info}
                           Alert severity stored as labels.severity
     --label KEY=VALUE [KEY=VALUE ...]
                           Rule label (can be specified multiple times, replaces
                           all existing labels), e.g. --label severity=warning
     --annotation KEY=VALUE [KEY=VALUE ...]
                           Rule annotation (can be specified multiple times,
                           replaces all existing annotations), e.g. --annotation
                           summary='Device offline'
     --enable              Enable the rule
     --disable             Disable the rule

``rule_id`` 支持 UUID 或 ``group_name/alert_name`` 两种形式；至少需要
指定一个待更新字段。默认规则只读，仅支持 ``--enable``/``--disable``
启停；``--label``/``--annotation`` 会整体替换现有 labels/annotations。

典型场景示例
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 禁用一条默认规则（默认规则仅支持启停）
   qcos-cli update-alert-rule qcos-alerts/QcosDeviceOffline --disable

   # 更新用户规则的表达式和持续时间
   qcos-cli update-alert-rule qcos-user-alerts/MyDeviceOffline \
       --expr 'up{job="qcos"} == 0' --for-duration 10m

   # 清空持续时间
   qcos-cli update-alert-rule qcos-user-alerts/MyDeviceOffline --for-duration ''

   # 整体替换 labels
   qcos-cli update-alert-rule qcos-user-alerts/MyDeviceOffline \
       --label severity=warning team=quantum

告警规则详情查询
*****************

查询单条告警规则详情的操作命令

命令行参数
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 查询告警规则详情
   usage: qcos-cli get-alert-rule [-h] [-f {json,shell,table,value,yaml}]
                                  [-c COLUMN] [--noindent] [--prefix PREFIX]
                                  [--max-width <integer>] [--fit-width]
                                  [--print-empty]
                                  rule_id

   Get alert rule by ID or group_name/alert_name.

   positional arguments:
     rule_id               Alert rule ID (UUID) or 'group_name/alert_name'

典型场景示例
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 查询告警规则详情（UUID 或 group_name/alert_name）
   qcos-cli get-alert-rule qcos-user-alerts/MyDeviceOffline

告警规则列表查询
*****************

查询告警规则列表（默认规则 + 用户规则）的操作命令

命令行参数
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 查询告警规则列表
   usage: qcos-cli list-alert-rules [-h] [-f {csv,json,table,value,yaml}]
                                    [-c COLUMN]
                                    [--quote {all,minimal,none,nonnumeric}]
                                    [--noindent] [--max-width <integer>]
                                    [--fit-width] [--print-empty]
                                    [--sort-column SORT_COLUMN]
                                    [--sort-ascending | --sort-descending]
                                    [--group-name GROUP_NAME]
                                    [--alert-name ALERT_NAME]
                                    [--severity {critical,warning,info}]
                                    [--page PAGE] [--page-size PAGE_SIZE]
                                    [--sort SORT] [--filter KEY=VALUE]
                                    [--search SEARCH]

   Get alert rule list (default rules and user rules).

   options:
     -h, --help            show this help message and exit
     --group-name GROUP_NAME
                           Filter by rule group name (exact match)
     --alert-name ALERT_NAME
                           Filter by alert name (exact match)
     --severity {critical,warning,info}
                           Filter by severity (labels.severity)
     --page PAGE           Server-side pagination: page number (1-based)
     --page-size PAGE_SIZE
                           Server-side pagination: items per page (use -1 for
                           unlimited)
     --sort SORT           Server-side sort fields (comma separated), prefix '-'
                           for descending. e.g. --sort=-created_at,alert_name
     --filter KEY=VALUE    Server-side filter (repeatable), e.g. --filter
                           enabled=true --filter is_default=false
     --search SEARCH       Global search keyword with SQL LIKE wildcards. Use %
                           for multi-char, _ for single-char. e.g. --search
                           '%cpu%'. Searches: alert_name, group_name, expr

典型场景示例
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 查询全部规则
   qcos-cli list-alert-rules

   # 按分组和级别过滤
   qcos-cli list-alert-rules --group-name qcos-alerts --severity critical

   # 仅查询用户自定义规则
   qcos-cli list-alert-rules --filter is_default=false

   # 分页与排序
   qcos-cli list-alert-rules --page 1 --page-size 20 --sort=-created_at

输出字段包括 ``ID``、``GROUP_NAME``、``ALERT_NAME``、``SEVERITY``
（取自 ``labels.severity``）、``ENABLED``、``IS_DEFAULT``、
``FOR_DURATION``、``EXPR``。

告警规则批量删除
****************

批量删除用户告警规则的操作命令。默认规则不可删除，对应项会返回错误
说明

命令行参数
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 删除告警规则（批量）
   usage: qcos-cli delete-alert-rules [-h] [-y] rule_ids

   Delete user alert rules by IDs or group_name/alert_name (batch).

   positional arguments:
     rule_ids    Alert rule IDs or 'group_name/alert_name' to delete. Use
                 comma-separated values for multiple, or 'all' to delete all
                 alert rules

   options:
     -h, --help  show this help message and exit
     -y, --yes   Answer yes for all questions

典型场景示例
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 删除单个规则（可使用 UUID 或 group_name/alert_name）
   qcos-cli delete-alert-rules qcos-user-alerts/MyDeviceOffline -y

   # 批量删除多个规则
   qcos-cli delete-alert-rules "<uuid1>,qcos-user-alerts/MyAlert2" -y

   # 删除全部规则（默认规则会逐条报错）
   qcos-cli delete-alert-rules all -y

删除前会询问确认，``-y/--yes`` 跳过确认。

告警目标管理命令
----------------------

告警目标（通知渠道）管理命令通过 JSON-RPC ``/v1/alerts`` group 配置
告警通知的投递目标。Alertmanager 默认将告警通过 webhook 推送到本机
QCOS（``http://127.0.0.1:18400/v1/alerts/webhook``），由 QCOS 向所有
启用状态的目标分发通知。这些命令需要管理员角色权限。

支持的目标类型及各类型 ``config`` 字段：

.. list-table::
   :widths: 15 85
   :header-rows: 1
   :align: left

   * - 类型
     - config 字段（加粗为必填）
   * - ``email``
     - **smtp_host**、**smtp_from**、**receivers** （列表或逗号分隔
       字符串）；可选：smtp_port、smtp_username、smtp_password、
       use_tls、use_ssl
   * - ``dingtalk``
     - **webhook_url**；可选：secret（加签）、at_mobiles、at_all、
       rate_limit_per_minute
   * - ``webhook``
     - **url**；可选：method（默认 POST）、headers

敏感配置字段（名称包含 password、secret、token、authorization、
webhook_url）在服务端加密存储，查询时显示为掩码 ``********``。

告警目标创建
***************

创建告警通知目标的操作命令

命令行参数
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 创建告警目标
   usage: qcos-cli create-alert-target [-h] --type {email,dingtalk,webhook}
                                       --config CONFIG [--enable]
                                       [--template TEMPLATE]
                                       [--subject-template SUBJECT_TEMPLATE]
                                       name

   Create an alert notification target.

   positional arguments:
     name                  Target name (unique)

   options:
     -h, --help            show this help message and exit
     --type {email,dingtalk,webhook}
                           Target type
     --config CONFIG       Target configuration as a JSON object string, e.g.
                           '{"webhook_url":
                           "https://oapi.dingtalk.com/robot/..."}'
     --enable              Enable the target on creation (default: disabled)
     --template TEMPLATE   Notification content template ($var syntax); empty
                           uses the default template
     --subject-template SUBJECT_TEMPLATE
                           Email subject template ($var syntax)

典型场景示例
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 创建钉钉机器人目标并立即启用
   qcos-cli create-alert-target ops-dingtalk \
       --type dingtalk \
       --config '{"webhook_url": "https://oapi.dingtalk.com/robot/send?access_token=xxx", "secret": "SECxxx"}' \
       --enable

   # 创建邮箱目标（默认创建后为禁用状态）
   qcos-cli create-alert-target ops-email \
       --type email \
       --config '{"smtp_host": "smtp.example.com", "smtp_port": 465, "smtp_from": "qcos@example.com", "smtp_username": "qcos@example.com", "smtp_password": "xxx", "use_ssl": true, "receivers": ["ops@example.com"]}'

   # 创建通用 webhook 目标并自定义通知模板
   qcos-cli create-alert-target ops-webhook \
       --type webhook \
       --config '{"url": "https://example.com/alert-hook", "headers": {"Authorization": "Bearer xxx"}}' \
       --template '【QCOS告警】[$status] $alertname 级别:$severity'

告警目标更新
***************

按目标 ID 或名称更新告警通知目标的操作命令

命令行参数
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 更新告警目标
   usage: qcos-cli update-alert-target [-h] [--name NAME]
                                       [--type {email,dingtalk,webhook}]
                                       [--config CONFIG] [--enable | --disable]
                                       [--template TEMPLATE | --unset-template]
                                       [--subject-template SUBJECT_TEMPLATE | --unset-subject-template]
                                       target_id

   Update an alert notification target by ID or name.

   positional arguments:
     target_id             Alert target ID (UUID) or target name

   options:
     -h, --help            show this help message and exit
     --name NAME           Target name
     --type {email,dingtalk,webhook}
                           Target type
     --config CONFIG       Target configuration as a JSON object string
                           (replaces existing config)
     --enable              Enable the target
     --disable             Disable the target
     --template TEMPLATE   Notification content template ($var syntax)
     --unset-template      Unset the content template (fall back to the default
                           template)
     --subject-template SUBJECT_TEMPLATE
                           Email subject template ($var syntax)
     --unset-subject-template
                           Unset the email subject template

至少需要指定一个待更新字段。``--config`` 会整体替换配置；敏感字段提交
掩码 ``********`` 表示保留已存储的原值。对于可空模板字段，
``--{key}`` 用于更新字段值，``--unset-{key}`` 用于清空字段，两者互斥
不能同时使用。

典型场景示例
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 启用/禁用目标（target_id 支持 UUID 或目标名称）
   qcos-cli update-alert-target ops-dingtalk --enable
   qcos-cli update-alert-target ops-dingtalk --disable

   # 整体替换 config；掩码值 '********' 表示保留已存储的敏感值
   qcos-cli update-alert-target ops-dingtalk \
       --config '{"webhook_url": "********", "at_all": true}'

   # 清除自定义模板，恢复默认模板
   qcos-cli update-alert-target ops-email --unset-template

告警目标详情查询
*****************

查询单个告警通知目标详情的操作命令。敏感配置值以掩码返回

命令行参数
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 查询告警目标详情
   usage: qcos-cli get-alert-target [-h] [-f {json,shell,table,value,yaml}]
                                    [-c COLUMN] [--noindent] [--prefix PREFIX]
                                    [--max-width <integer>] [--fit-width]
                                    [--print-empty]
                                    target_id

   Get alert notification target by ID or name.

   positional arguments:
     target_id             Alert target ID (UUID) or target name

典型场景示例
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 查询告警目标详情（UUID 或名称）
   qcos-cli get-alert-target ops-dingtalk

告警目标列表查询
*****************

查询告警通知目标列表的操作命令。敏感配置值以掩码返回

命令行参数
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 查询告警目标列表
   usage: qcos-cli list-alert-targets [-h] [-f {csv,json,table,value,yaml}]
                                      [-c COLUMN]
                                      [--quote {all,minimal,none,nonnumeric}]
                                      [--noindent] [--max-width <integer>]
                                      [--fit-width] [--print-empty]
                                      [--sort-column SORT_COLUMN]
                                      [--sort-ascending | --sort-descending]
                                      [--name NAME]
                                      [--type {email,dingtalk,webhook}]
                                      [--page PAGE] [--page-size PAGE_SIZE]
                                      [--sort SORT] [--filter KEY=VALUE]
                                      [--search SEARCH]

   Get alert notification target list (secrets masked).

   options:
     -h, --help            show this help message and exit
     --name NAME           Filter by target name (exact match)
     --type {email,dingtalk,webhook}
                           Filter by target type
     --page PAGE           Server-side pagination: page number (1-based)
     --page-size PAGE_SIZE
                           Server-side pagination: items per page (use -1 for
                           unlimited)
     --sort SORT           Server-side sort fields (comma separated), prefix '-'
                           for descending. e.g. --sort=-created_at,name
     --filter KEY=VALUE    Server-side filter (repeatable), e.g. --filter
                           enabled=true
     --search SEARCH       Global search keyword with SQL LIKE wildcards. Use %
                           for multi-char, _ for single-char. e.g. --search
                           '%ops%'. Searches: name, target_type

典型场景示例
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 查询全部目标
   qcos-cli list-alert-targets

   # 按类型与启用状态过滤
   qcos-cli list-alert-targets --type dingtalk --filter enabled=true

告警目标批量删除
****************

批量删除告警通知目标的操作命令

命令行参数
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 删除告警目标（批量）
   usage: qcos-cli delete-alert-targets [-h] [-y] target_ids

   Delete alert notification targets by IDs or names (batch).

   positional arguments:
     target_ids  Alert target IDs or names to delete. Use comma-separated
                 values for multiple, or 'all' to delete all alert targets

   options:
     -h, --help  show this help message and exit
     -y, --yes   Answer yes for all questions

典型场景示例
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 删除单个目标（可使用 UUID 或名称）
   qcos-cli delete-alert-targets ops-dingtalk -y

   # 批量删除多个目标
   qcos-cli delete-alert-targets "ops-dingtalk,<uuid2>" -y

   # 删除全部目标
   qcos-cli delete-alert-targets all -y

删除前会询问确认，``-y/--yes`` 跳过确认。

告警目标测试
***************

向已保存的目标发送一条测试通知，验证配置是否正确

命令行参数
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 测试告警目标
   usage: qcos-cli test-alert-target [-h] target_id

   Send a test notification to a stored alert target.

   positional arguments:
     target_id   Alert target ID (UUID) or target name

典型场景示例
~~~~~~~~~~~~~~~

.. code-block:: shell

   # 发送测试通知
   qcos-cli test-alert-target ops-dingtalk

成功时显示 ``Test notification sent to target ...``，失败时显示具体
错误信息（如 SMTP 连接失败、webhook 返回非 200 等）。

分页、排序与过滤
****************

列表命令 ``list-alert-rules`` 和 ``list-alert-targets`` 均支持以下
服务端参数：

.. code-block:: shell

    # 分页查询（第1页，每页20条）
    qcos-cli list-alert-rules --page 1 --page-size 20

    # 获取全部记录（不分页）
    qcos-cli list-alert-rules --page-size -1

    # 按字段排序（'-'前缀表示降序）
    qcos-cli list-alert-rules --sort=-created_at

    # 多字段排序
    qcos-cli list-alert-targets --sort=-created_at,name

    # 服务端过滤（key=value，可重复）
    qcos-cli list-alert-rules --filter enabled=true

    # 多条件过滤
    qcos-cli list-alert-rules --filter enabled=true --filter is_default=false

    # 模糊搜索（% 匹配多个字符，_ 匹配单个字符）
    qcos-cli list-alert-rules --search '%cpu%'

相关文档
***************

- 代理健康检查命令：:doc:`proxy`
- 告警接口（规则/目标管理、告警查询）：:doc:`../../design/api/alerts`
- 告警模块设计：:doc:`../../design/module-design/alerts`
- 监控部署指南：:doc:`../deploy-guide/config-run-metrics`
