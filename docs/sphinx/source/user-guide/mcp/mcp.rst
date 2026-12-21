MCP服务使用指导
==================

QCOS 通过 MCP（Model Context Protocol）服务将量子计算能力暴露给 AI 智能体。
用户可以通过自然语言与 AI 智能体交互，完成设备查询、作业提交、结果查看等操作，
无需直接调用 API 或使用命令行。

前提条件
--------------------

1. QCOS 服务已启动并正常运行
2. 已知 QCOS 服务地址（如 ``http://192.168.1.100:18400``）
3. 拥有 QCOS 账号（用户名和密码）
4. AI 智能体支持 MCP 协议（如 Claude Desktop、支持 MCP 的 IDE 插件等）

MCP 端点地址
--------------------

MCP 服务与 QCOS JSON-RPC API 共享同一端口，端点地址为：

.. code-block:: text

   http://<qcos-host>:<port>/v1/ai/mcp

例如：

.. code-block:: text

   http://192.168.1.100:18400/v1/ai/mcp

配置 AI 智能体
--------------------

Claude Desktop
~~~~~~~~~~~~~~~~~~~~

1. 打开 Claude Desktop 配置文件：

   - Windows: ``%APPDATA%\Claude\claude_desktop_config.json``
   - macOS: ``~/Library/Application Support/Claude/claude_desktop_config.json``
   - Linux: ``~/.config/Claude/claude_desktop_config.json``

2. 添加 MCP 服务器配置：

.. code-block:: json

   {
     "mcpServers": {
       "qcos": {
         "url": "http://192.168.1.100:18400/v1/ai/mcp",
         "transport": "streamable-http"
       }
     }
   }

3. 重启 Claude Desktop

Cherry Studio
~~~~~~~~~~~~~~~~~~~~

Cherry Studio 是一款支持 MCP 协议的国产 AI 客户端，界面友好，配置简单。

1. 打开 Cherry Studio，进入 **设置** → **MCP 服务器**

2. 点击 **添加服务器**，填写以下信息：

   - **名称**: ``qcos``
   - **类型**: 选择 ``Streamable HTTP``
   - **URL**: ``http://192.168.1.100:18400/v1/ai/mcp``

3. 保存并启用该服务器

OpenClaw（小龙虾）
~~~~~~~~~~~~~~~~~~~~

OpenClaw（中文社区常称"小龙虾"）是一款开源的桌面 AI 客户端，
原生支持 MCP 协议，可以便捷地接入各类 MCP 服务器。

1. 从 OpenClaw 官方仓库或发布页下载并安装客户端

2. 打开 OpenClaw，进入 **设置** 或 **MCP 服务器** 配置界面

3. 点击 **添加 MCP 服务器**，选择 ``HTTP`` 或 ``Streamable HTTP`` 类型

4. 填写服务器信息：

   - **名称**: ``qcos``
   - **URL**: ``http://192.168.1.100:18400/v1/ai/mcp``

5. 保存配置并启用，OpenClaw 会自动连接并加载可用的工具列表

Hermes Agent
~~~~~~~~~~~~~~~~~~~~

Hermes Agent 是另一款支持 MCP 协议的 AI 智能体客户端，
提供图形化的服务器管理界面。

1. 打开 Hermes Agent，进入 **设置** 或 **MCP 配置** 页面

2. 点击 **添加服务器** 或 **新建 MCP 连接**

3. 填写服务器配置：

   - **名称**: ``qcos``
   - **传输方式**: 选择 ``Streamable HTTP``
   - **服务器地址**: ``http://192.168.1.100:18400/v1/ai/mcp``

4. 保存并连接，Hermes Agent 会自动发现 QCOS 提供的所有 MCP 工具

Cursor
~~~~~~~~~~~~~~~~~~~~

Cursor 编辑器内置 AI 智能体，支持通过 MCP 协议接入外部工具。

1. 打开 Cursor 设置（``Ctrl + Shift + J`` 或 **File** → **Preferences** → **Cursor Settings**）

2. 进入 **MCP** 选项卡，点击 **Add new global MCP server**

3. 编辑生成的 ``mcp.json`` 配置文件：

   - Windows: ``%USERPROFILE%\.cursor\mcp.json``
   - macOS/Linux: ``~/.cursor/mcp.json``

4. 添加 QCOS 配置：

.. code-block:: json

   {
     "mcpServers": {
       "qcos": {
         "url": "http://192.168.1.100:18400/v1/ai/mcp",
         "transport": "streamable-http"
       }
     }
   }

5. 保存后返回 MCP 设置页，确认 ``qcos`` 服务已启用

Windsurf
~~~~~~~~~~~~~~~~~~~~

Windsurf 是 Codeium 推出的 AI 编辑器，同样支持 MCP 协议。

1. 打开 Windsurf 设置，进入 **Cascade** → **MCP Servers**

2. 点击 **Add Custom Server**，编辑 ``mcp_config.json``：

   - Windows: ``%USERPROFILE%\.codeium\windsurf\mcp_config.json``
   - macOS/Linux: ``~/.codeium/windsurf/mcp_config.json``

3. 添加 QCOS 配置：

.. code-block:: json

   {
     "mcpServers": {
       "qcos": {
         "url": "http://192.168.1.100:18400/v1/ai/mcp",
         "transport": "streamable-http"
       }
     }
   }

4. 保存后点击 **Refresh** 重新加载 MCP 服务器

Kilo Code（VSCode 插件）
~~~~~~~~~~~~~~~~~~~~~~~~

Kilo Code 是一款开源的 VSCode AI 编码助手插件，
原生支持 MCP 协议，通过 ``streamable-http`` 传输方式接入 MCP 服务器。

1. 在项目根目录创建（或编辑）``.kilo/mcp.json`` 配置文件

2. 添加 QCOS 服务器配置：

.. code-block:: json

   {
     "mcpServers": {
       "qcos": {
         "type": "streamable-http",
         "url": "http://192.168.1.100:18400/v1/ai/mcp",
         "timeout": 30000,
         "autoApprove": [
           "qcos_login",
           "qcos_get_version",
           "qcos_list_devices",
           "qcos_submit_job",
           "qcos_get_job_status",
           "qcos_get_job_result"
         ],
         "disabled": false
       }
     }
   }

3. 重新加载 VSCode 窗口（``Ctrl + Shift + P`` → **Developer: Reload Window**），
   使配置生效

.. note::

   - ``autoApprove`` 列表中的工具调用时不再弹窗确认，
     可根据安全需要自行裁剪
   - 配置文件路径：项目根目录下 ``.kilo/mcp.json``，
     也可使用全局配置 ``~/.kilo/mcp.json``
   - ``timeout`` 单位为毫秒，默认 30000
   - 若服务地址变更，仅需修改 ``url`` 字段并重新加载窗口

Zoo Code（PyCharm / VSCode 插件）
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Zoo Code 是 JetBrains PyCharm / VSCode 中的 AI 编码助手插件，
通过 ``streamable-http`` 传输方式接入 MCP 服务器。

1. 在项目根目录创建（或编辑）``.roo/mcp.json`` 配置文件

2. 添加 QCOS 服务器配置：

.. code-block:: json

   {
     "mcpServers": {
       "qcos": {
         "type": "streamable-http",
         "url": "http://192.168.1.100:18400/v1/ai/mcp",
         "timeout": 30,
         "alwaysAllow": [
           "qcos_login",
           "qcos_get_version",
           "qcos_list_devices",
           "qcos_submit_job",
           "qcos_get_job_status",
           "qcos_get_job_result"
         ],
         "disabled": false
       }
     }
   }

3. 重启 IDE 或重新加载插件窗口，使配置生效

.. note::

   - ``alwaysAllow`` 列表中的工具调用时不再弹窗确认，
     可根据安全需要自行裁剪
   - 配置文件路径：项目根目录下 ``.roo/mcp.json``
   - 若服务地址变更，仅需修改 ``url`` 字段并重启插件

其他支持 MCP 的客户端
~~~~~~~~~~~~~~~~~~~~~

对于其他支持 MCP 协议的 IDE 插件或自定义客户端，通常需要提供以下信息：

- **Server URL**: ``http://<qcos-host>:<port>/v1/ai/mcp``
- **Transport**: ``streamable-http``（推荐）或 ``sse``

认证登录
--------------------

在使用 MCP 工具前，需要先通过 ``qcos_login`` 工具进行认证：

.. code-block:: text

   请帮我登录 QCOS 系统，用户名是 admin，密码是 xxxxxxxx

AI 智能体会调用 ``qcos_login`` 工具，返回的 JWT Token 会自动存储在 MCP 会话中，
后续所有工具调用都会自动携带该 Token。

.. note::

   - Token 有效期由 QCOS 服务端配置决定（默认 24 小时）
   - 如果 Token 过期，需要重新调用 ``qcos_login``
   - 当 ``AUTH_MODE=no`` 时，无需登录即可使用

常用操作示例
--------------------

查看系统信息
~~~~~~~~~~~~~~~~~~~~

.. code-block:: text

   请查看 QCOS 系统版本和状态

AI 智能体会调用：
- ``qcos_get_version``: 获取系统版本
- ``qcos_get_system_health``: 获取健康状态
- ``qcos_system_info``: 获取系统信息

查看设备列表
~~~~~~~~~~~~~~~~~~~~

.. code-block:: text

   请列出所有可用的量子设备

AI 智能体会调用 ``qcos_list_devices``，返回设备名称、类型、比特数、状态等信息。

查看设备详情
~~~~~~~~~~~~~~~~~~~~

.. code-block:: text

   请查看 dummy 设备的详细信息

AI 智能体会调用 ``qcos_get_device_detail(name="dummy")``。

提交量子作业
~~~~~~~~~~~~~~~~~~~~

.. code-block:: text

   请帮我提交一个量子作业，使用 dummy 设备，QASM 代码如下：
   OPENQASM 2.0;
   include "qelib1.inc";
   qreg q[2];
   creg c[2];
   h q[0];
   cx q[0], q[1];
   measure q -> c;

AI 智能体会调用 ``qcos_submit_job``，参数包括：
- ``source_code``: 必须是 ``list[str]``；每个元素是一条完整 QASM，禁止裸字符串或拆分字符
- ``backend``: 设备名称（如 ``dummy``），与 ``flavor_id`` 互斥
- ``flavor_id``: 用于自动调度的资源规格 UUID，与 ``backend`` 互斥
- ``extra_specs``: 配合 ``flavor_id`` 使用的调度覆盖参数
- ``shots``: 测量次数（默认 1024）
- ``job_name``: 可选作业名称；MCP 会将非法字符规范化为下划线，限制为 64 字符
- ``description``: 可选作业描述
- ``transpiler``: 可选转译器
- ``dry_run``: 是否为 dry-run，默认 False；其结果不得冒充真实设备执行结果
- ``job_priority``: 优先级 1-10，默认 5

作业数据真实性约束
~~~~~~~~~~~~~~~~~~~~

QCOS MCP 服务级说明和作业工具描述均包含以下强制规则，WebUI AI 智能体即使配置了
自定义系统提示词，也会自动附加相同规则：

- 提交新作业前必须实际调用 ``qcos_submit_job``，不得用文字或 JSON 示例冒充工具调用。
- 只能使用该工具真实返回的非空 ``job_id``，禁止自行生成、猜测、补全或改写作业 ID。
- 调用失败、超时、空响应或缺少有效 ``job_id`` 时，只能报告提交失败或结果未确认，
  不得声称提交成功。缺少有效 ``job_id`` 的异常响应会由 MCP 工具直接报错。
- 作业状态必须来自 ``qcos_get_job_status``；只有真实状态为 ``COMPLETED`` 后才能通过
  ``qcos_get_job_result`` 获取结果。测量计数、概率、执行耗时等不得根据理论推演或
  本地模拟编造，空结果必须如实说明。

对于“解析量子线路图片为 QASM 2.0，提交到 ``qutip_sim``，``shots=1024`` 并分析结果”
这类请求，视觉 AI 智能体必须先完整转录图片，再以 ``code_type="qasm2"``、
``backend="qutip_sim"``、``shots=1024`` 实际调用提交工具。图片无法可靠辨认时不得
猜测线路并提交；生成 QASM 文本或理论预期结果也不能替代上述真实工具调用链。

执行类请求还会经过后端证据校验：模型未调用工具但输出了完整 QASM 2.0 时，后端会提取
线路并直接执行一次真实提交；无法提取时才进行一次强制工具调用重试。提交成功且用户要求
分析结果时，后端直接轮询真实状态并读取结果，最长等待 60 秒。最终作业 ID、状态、测量计数
和概率仅由真实工具响应生成，模型生成的相关文本会被丢弃。思考区域会展示真实思考增量或
执行进度说明。自定义浏览器直连模型不具备 QCOS MCP 工具，此类执行请求会被拒绝并提示切换
内置视觉模型。

WebUI AI 智能体工具范围
~~~~~~~~~~~~~~~~~~~~~~~~

WebUI AI 智能体通过当前登录用户的认证上下文调用 MCP 工具，并全量注册 MCP Server
当前暴露的 73 个工具；加上本地受限源码读取工具 ``qcos_read_file``，共 74 个工具。
覆盖范围包括：

- 设备、作业、版本、项目、Flavor、设备分组、驱动和转译器的查询与管理。
- 作业提交、取消、删除，以及名称、描述和优先级修改。
- 用户、角色、密码、认证配置和登录日志管理。
- 设备状态、校准和选项操作，Worker 重启及垃圾回收。
- 系统与主机资源统计、工作池和工作队列查询。
- Prometheus、Alertmanager、VictoriaLogs 查询及代理健康状态。

MCP 工具调用记录显示在回答下方，默认折叠；点击“MCP 工具调用”可查看每次调用的参数、
返回结果、状态和耗时。密码、Token 和密钥等敏感参数会脱敏显示。

所有接口仍由后端执行原有鉴权，非管理员调用管理员接口会收到权限错误。删除、清空、
重启、校准、权限或认证配置变更等操作必须基于用户明确要求和真实对象 ID，不得猜测
目标或扩大范围；密码和 Token 不得写入回答或日志。

查询作业状态
~~~~~~~~~~~~~~~~~~~~

.. code-block:: text

   请查看作业 job-12345 的状态

AI 智能体会调用 ``qcos_get_job_status(job_id="job-12345")``。

获取作业结果
~~~~~~~~~~~~~~~~~~~~

.. code-block:: text

   请获取作业 job-12345 的执行结果

AI 智能体会调用 ``qcos_get_job_result(job_id="job-12345")``，返回测量计数和概率分布。

列出我的作业
~~~~~~~~~~~~~~~~~~~~

.. code-block:: text

   请列出我提交的所有作业

AI 智能体会调用 ``qcos_list_jobs``，可以添加过滤条件：

.. code-block:: text

   请列出状态为 RUNNING 的作业

AI 智能体会调用 ``qcos_list_jobs(job_status="RUNNING")``。工具会将用户输入的
小写状态统一转为后端使用的大写状态。

管理资源规格（Flavor）
~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: text

   请列出所有资源规格

AI 智能体会调用 ``qcos_get_flavors``。

.. code-block:: text

   请创建一个名为 "high-fidelity" 的资源规格，要求最小 1 比特，最大 10 比特，
   单比特门保真度不低于 0.99

AI 智能体会调用 ``qcos_create_flavor``，并自动关联设备分组。

系统监控
~~~~~~~~~~~~~~~~~~~~

.. code-block:: text

   请查看系统 API 统计和作业统计

AI 智能体会调用：
- ``qcos_get_api_stats``: API 请求统计
- ``qcos_get_job_stats``: 作业统计（按状态分组）

工具分类速查
--------------------

设备管理
~~~~~~~~~~~~~~~~~~~~

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - 工具
     - 说明
   * - ``qcos_list_devices``
     - 列出所有设备
   * - ``qcos_get_device_detail``
     - 查看设备详情
   * - ``qcos_set_device``
     - 设置设备状态/启用/比特数
   * - ``qcos_calibrate_device``
     - 触发设备校准
   * - ``qcos_get_calibrate_results``
     - 查看校准结果
   * - ``qcos_set_device_options``
     - 设置设备选项
   * - ``qcos_get_device_options``
     - 查看设备选项

作业管理
~~~~~~~~~~~~~~~~~~~~

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - 工具
     - 说明
   * - ``qcos_submit_job``
     - 提交量子作业
   * - ``qcos_list_jobs``
     - 列出作业（支持过滤）
   * - ``qcos_get_job_status``
     - 查看作业状态
   * - ``qcos_get_job_result``
     - 获取作业结果
   * - ``qcos_cancel_jobs``
     - 取消作业
   * - ``qcos_delete_jobs``
     - 删除作业
   * - ``qcos_update_job``
     - 更新作业属性

资源规格与分组
~~~~~~~~~~~~~~~~~~~~

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - 工具
     - 说明
   * - ``qcos_create_flavor``
     - 创建 Flavor
   * - ``qcos_update_flavor``
     - 更新 Flavor
   * - ``qcos_get_flavor``
     - 查看 Flavor 详情
   * - ``qcos_get_flavors``
     - 列出 Flavor
   * - ``qcos_delete_flavors``
     - 删除 Flavor
   * - ``qcos_create_device_group``
     - 创建设备分组
   * - ``qcos_update_device_group``
     - 更新设备分组
   * - ``qcos_get_device_group``
     - 查看分组详情
   * - ``qcos_get_device_groups``
     - 列出设备分组
   * - ``qcos_delete_device_groups``
     - 删除设备分组

驱动与转译器
~~~~~~~~~~~~~~~~~~~~

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - 工具
     - 说明
   * - ``qcos_get_drivers``
     - 列出所有驱动
   * - ``qcos_get_driver``
     - 查看驱动详情
   * - ``qcos_get_transpilers``
     - 列出所有转译器
   * - ``qcos_get_transpiler``
     - 查看转译器详情

项目管理
~~~~~~~~~~~~~~~~~~~~

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - 工具
     - 说明
   * - ``qcos_create_project``
     - 创建项目
   * - ``qcos_get_project``
     - 查看项目详情
   * - ``qcos_get_projects``
     - 列出项目
   * - ``qcos_update_project``
     - 更新项目
   * - ``qcos_delete_project``
     - 删除项目

用户与权限（管理员）
~~~~~~~~~~~~~~~~~~~~

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - 工具
     - 说明
   * - ``qcos_login``
     - 用户登录
   * - ``qcos_get_current_user``
     - 查看当前用户
   * - ``qcos_create_user``
     - 创建用户
   * - ``qcos_get_user``
     - 查看用户详情
   * - ``qcos_get_users``
     - 列出用户
   * - ``qcos_update_user``
     - 更新用户
   * - ``qcos_delete_user``
     - 删除用户
   * - ``qcos_change_password``
     - 修改密码
   * - ``qcos_create_role``
     - 创建角色
   * - ``qcos_get_role``
     - 查看角色详情
   * - ``qcos_get_roles``
     - 列出角色
   * - ``qcos_update_role``
     - 更新角色
   * - ``qcos_delete_role``
     - 删除角色
   * - ``qcos_get_user_mgmt``
     - 查看用户管理配置
   * - ``qcos_set_user_mgmt``
     - 设置认证模式
   * - ``qcos_get_login_logs``
     - 查看登录日志
   * - ``qcos_clear_login_logs``
     - 清除登录日志

系统监控
~~~~~~~~~~~~~~~~~~~~

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - 工具
     - 说明
   * - ``qcos_get_system_health``
     - 系统健康状态
   * - ``qcos_get_api_stats``
     - API 请求统计
   * - ``qcos_get_job_stats``
     - 作业统计
   * - ``qcos_get_system_stats``
     - 进程和主机 CPU/内存/磁盘统计
   * - ``qcos_ping``
     - 连通性检查
   * - ``qcos_system_info``
     - 系统信息
   * - ``qcos_show_mem``
     - 内存使用情况
   * - ``qcos_gc_mem``
     - 触发垃圾回收
   * - ``qcos_list_workers``
     - 列出 Worker
   * - ``qcos_get_worker``
     - 查看单个 Worker
   * - ``qcos_list_work_pools``
     - 列出工作池及队列
   * - ``qcos_get_work_pools``
     - 查询指定工作池及队列
   * - ``qcos_get_proxy``
     - 查询单个代理上游健康状态
   * - ``qcos_restart_worker``
     - 重启 Worker

MCP 资源
--------------------

MCP 资源是只读的数据端点，AI 智能体可以直接读取：

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - 资源 URI
     - 内容
   * - ``qcos://version``
     - 系统版本信息
   * - ``qcos://devices``
     - 设备摘要信息

常见问题
--------------------

连接失败
~~~~~~~~~~~~~~~~~~~~

**问题**: AI 智能体无法连接到 MCP 端点

**排查步骤**:

1. 确认 QCOS 服务正在运行：

   .. code-block:: bash

      curl http://<qcos-host>:<port>/v1/version

2. 检查 MCP 端点是否可访问：

   .. code-block:: bash

      curl -X POST http://<qcos-host>:<port>/v1/ai/mcp \
        -H "Content-Type: application/json" \
        -d '{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}'

3. 检查防火墙设置，确保端口可达

Session not found（会话未找到）
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**问题**: 工具调用返回 ``-32600 Session not found`` 或
``Bad Request: Missing session ID`` 错误

**原因**:

MCP Streamable HTTP 协议要求客户端先调用 ``initialize``，
服务端在响应头中返回 ``mcp-session-id``，后续所有请求必须在
HTTP 头 ``Mcp-Session-Id`` 中携带该值。若客户端未正确缓存或
回传该 ID，即会出现此错误。

**排查步骤**:

1. 手动验证服务端是否能正确下发 Session ID：

   .. code-block:: bash

      curl -i -X POST http://<qcos-host>:<port>/v1/ai/mcp \
        -H "Content-Type: application/json" \
        -d '{"jsonrpc":"2.0","id":1,"method":"initialize",
             "params":{"protocolVersion":"2024-11-05",
             "capabilities":{},
             "clientInfo":{"name":"debug","version":"1.0"}}}'

   正常响应应包含响应头：

   .. code-block:: text

      mcp-session-id: 9fe3290f7e7e44308056ea0a297f5c35

2. 使用获取到的 Session ID 调用工具，验证服务端链路正常：

   .. code-block:: bash

      curl -X POST http://<qcos-host>:<port>/v1/ai/mcp \
        -H "Content-Type: application/json" \
        -H "Mcp-Session-Id: <上一步获取的id>" \
        -d '{"jsonrpc":"2.0","id":2,"method":"tools/call",
             "params":{"name":"qcos_get_version","arguments":{}}}'

3. 若上述两步均成功，但 AI 智能体仍报错，则问题在客户端实现：

   - 确认 IDE / 插件版本为最新
   - 重启 IDE 让客户端重新执行 ``initialize`` 握手
   - 检查客户端日志中是否正确发送了 ``Mcp-Session-Id`` 请求头
   - 联系客户端厂商反馈 Bug

.. note::

   该问题与 QCOS 服务端配置（如 ``mcp.json``、``qcos.toml``）无关，
   通常是 MCP 客户端对 Streamable HTTP 会话管理的实现缺陷。

认证失败
~~~~~~~~~~~~~~~~~~~~

**问题**: 工具调用返回 401 错误

**解决方案**:

1. 确认已调用 ``qcos_login`` 并成功获取 Token
2. 检查 Token 是否过期，重新登录
3. 确认 QCOS 的 ``AUTH_MODE`` 配置：
   - ``jwt``: 需要有效 Token
   - ``no``: 无需认证
   - ``virtual_instance``: 虚拟实例模式

工具调用超时
~~~~~~~~~~~~~~~~~~~~

**问题**: 某些工具调用（如 ``qcos_submit_job``）超时

**解决方案**:

1. 检查 QCOS 服务负载
2. 确认目标设备在线且可用
3. 增加客户端超时时间（如果支持）

版本兼容性
~~~~~~~~~~~~~~~~~~~~

**问题**: MCP 客户端与服务器版本不兼容

**解决方案**:

QCOS 同时支持 MCP 1.x 和 2.x 协议，客户端会自动协商版本。
如果遇到兼容性问题，请尝试更新 MCP 客户端到最新版本。
