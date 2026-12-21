告警模块
================

告警模块在 QCOS API 中提供完整的告警配置与通知能力：

1. **告警规则管理**：JSON-RPC ``/v1/alerts`` group 中的规则增删改查，
   默认规则从 ``qcos-default-alerts.yml`` 导入，用户规则保存在 SQL 数据库；
2. **告警目标管理**：邮箱（SMTP）、钉钉机器人、通用 webhook 目标的
   配置、启停和消息模板；
3. **告警通知分发**：接收 Alertmanager webhook 推送，向所有启用目标
   发送通知。

.. contents:: 目录
   :local:
   :depth: 3

总体架构
--------

.. code-block:: text

   WebUI（告警配置页）          qcos-cli / MCP
          │                          │
          ▼                          ▼
   JSON-RPC /v1/alerts ──► AlertRuleManager / NotificationManager
          │                          │
          │ 规则物化 + reload         │ 模板渲染 + 发送
          ▼                          ▼
   Prometheus ──告警──► Alertmanager ──webhook──► POST /v1/alerts/webhook
                                                          │
                                                          ▼
                                              邮箱 / 钉钉 / 自定义 webhook

数据模型
--------

``alert_rules`` 表（模型 ``AlertRule``）：

- ``group_name`` + ``alert_name`` 唯一约束（默认规则文件中存在跨分组
  同名规则）；
- ``expr``、``for_duration``、``labels``、``annotations`` 对应
  Prometheus 规则字段；
- ``enabled``：是否启用，仅启用规则会被物化到 Prometheus；
- ``is_default``：是否为默认规则。默认规则只读，仅允许启停，不可删除。

``alert_targets`` 表（模型 ``AlertTarget``）：

- ``name`` 唯一，``target_type`` 为 ``email`` / ``dingtalk`` /
  ``webhook``；
- ``config`` （JSON）：类型相关配置。密码、secret、token、钉钉
  ``webhook_url`` 等敏感值使用 Fernet 加密存储（``++`` 前缀），API
  响应中以掩码返回；更新时提交掩码表示保留原值；
- ``template`` / ``subject_template``：消息内容与邮件主题模板，
  使用 ``string.Template`` 语法，留空使用内置默认模板。

默认规则导入与 Prometheus 同步
------------------------------

Prometheus 没有规则写入 HTTP API，因此采用「数据库 + 单规则文件物化 +
热加载」方案。``prometheus.yml`` 的 ``rule_files`` 只加载
``/etc/prometheus/rules/qcos-managed-alerts.yml`` （仓库中带
``groups: []`` 占位文件），``qcos-default-alerts.yml`` 仅作为默认规则的导入
来源，不会被 QCOS 修改或重命名。

1. **启动且数据库为空**：从 ``[ALERTS].DEFAULT_RULES_FILE`` 读取内置
   默认规则存入数据库，然后覆盖写入 managed 文件并调用
   ``POST /-/reload``；
2. **启动且数据库已有规则**：不导入默认规则，直接按数据库现有内容覆盖
   managed 文件并 reload，保证重启后 Prometheus 加载的规则与数据库一致；
3. **WebUI / API 变更规则，或手动触发 ``sync_alert_rules``**：同样按
   数据库当前启用规则覆盖 managed 文件并 reload（compose 已启用
   ``--web.enable-lifecycle``）；
4. 同步失败不回滚数据库变更，错误记录在 ``last_sync_error`` 并输出
   日志，可通过 ``sync_alert_rules`` 重试，或用
   ``get_prometheus_alert_rules`` 核对 Prometheus 实际加载的规则。

默认规则导入在启动时仅在「数据库一条规则都没有」时发生；运行中可通过
``import_default_alert_rules`` 手动补充导入，已存在的规则（按
``group_name + alert_name`` 匹配）保持不变。

通知分发
--------

默认 ``alertmanager.yml`` 将所有告警（含 resolved）推送到
``http://127.0.0.1:18400/v1/alerts/webhook``。QCOS 收到后：

1. 校验来源（默认仅 loopback）与可选共享令牌
   （``[ALERTS].WEBHOOK_TOKEN``）；
2. 对 payload 中每条告警构建模板上下文；
3. 逐个向启用目标渲染模板并发送；单目标失败不影响其他目标，结果计入
   ``delivered`` / ``failed`` 并输出日志。

配置项（``[ALERTS]``）
----------------------

.. list-table::
   :widths: 32 68
   :header-rows: 1
   :align: left

   * - 配置项
     - 说明
   * - ``DEFAULT_RULES_FILE``
     - 默认规则文件，默认
       ``/etc/qcos/prometheus/rules/qcos-default-alerts.yml``；不存在时回退到
       源码树 ``etc/prometheus/rules/qcos-default-alerts.yml``
   * - ``RULES_OUTPUT_FILE``
     - 物化规则文件路径，默认
       ``/etc/qcos/prometheus/rules/qcos-managed-alerts.yml``
   * - ``PROMETHEUS_SYNC_ENABLED``
     - 是否在规则变更后写文件并调用 Prometheus reload，默认 ``true``
   * - ``WEBHOOK_LOCAL_ONLY``
     - webhook 是否仅接受 loopback 来源，默认 ``true``
   * - ``WEBHOOK_TOKEN``
     - 可选共享令牌，非空时校验 ``X-Qcos-Alert-Token`` 请求头或
       ``Authorization`` 凭证

WebUI
-----

「系统监控 → 告警配置」页面包含两个标签页：

- **告警规则**：规则列表（名称 / 分组 / 级别 / 表达式 / 来源 / 启用），
  支持新增、编辑、删除自定义规则，默认规则启停，导入默认规则，手动同步
  以及查看 Prometheus 已加载规则；
- **告警目标**：邮箱 / 钉钉 / webhook 目标的新增、编辑、删除、启停与
  测试发送，支持自定义消息模板与邮件主题模板。

CLI命令
-------------------------

.. code-block:: shell

   # 创建用户告警规则（规则以 group_name/alert_name 定位，也支持 UUID）
   qcos-cli create-alert-rule MyDeviceOffline --group-name qcos-user-alerts \
       --expr 'up{job="qcos"} == 0' --for-duration 5m --severity critical

   # 启停规则（默认规则仅支持启停）
   qcos-cli update-alert-rule qcos-alerts/QcosDeviceOffline --disable

   # 查询规则列表与详情
   qcos-cli list-alert-rules --severity critical
   qcos-cli get-alert-rule qcos-user-alerts/MyDeviceOffline

   # 删除用户规则
   qcos-cli delete-alert-rules qcos-user-alerts/MyDeviceOffline -y

   # 创建钉钉告警目标并启用（敏感配置加密存储，响应中以掩码返回）
   qcos-cli create-alert-target ops-dingtalk --type dingtalk \
       --config '{"webhook_url": "https://oapi.dingtalk.com/robot/send?access_token=xxx"}' \
       --enable

   # 更新目标配置（掩码值 '********' 表示保留已存储的敏感值）
   qcos-cli update-alert-target ops-dingtalk \
       --config '{"webhook_url": "********", "at_all": true}'

   # 发送测试通知验证配置
   qcos-cli test-alert-target ops-dingtalk

   # 查询与删除目标
   qcos-cli list-alert-targets --type dingtalk
   qcos-cli delete-alert-targets ops-dingtalk -y

相关文档
--------

- 告警 API：:doc:`../api/alerts`
- 告警 CLI 命令：:doc:`../../user-guide/cli/alerts`
- 监控部署指南：:doc:`../../user-guide/deploy-guide/config-run-metrics`
