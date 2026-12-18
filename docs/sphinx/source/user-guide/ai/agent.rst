.. _ai-agent:

AI 智能体
===========

QCOS WebUI 内置 AI 智能体，支持自然语言对话、知识库检索（RAG）、
MCP 工具调用和图片理解。

功能特性
--------

- **对话能力**：询问 QCOS 使用方法、排查问题、生成 QASM 代码片段
- **多模型选择**：可在配置的多个模型间切换，同一会话允许混合模型
- **用户自定义模型**：账户设置支持 OpenAI Compatible、OpenAI、Anthropic 连接
- **知识库检索**：基于 QCOS Sphinx 文档仓的语义检索，回答引用具体文档段落
- **工具调用**：AI 可主动调用 MCP server 查询设备状态、作业进度等；
  关键阶段进展显示在可折叠的“思考过程”面板中，不混入正式回答
- **多用户隔离**：每个用户的对话上下文独立存储，互不干扰
- **双形态显示**：右侧 Drawer 与浮动 Dialog 可随时切换
- **问题编辑重试**：修改历史问题后，从该问题开始重新生成回答
- **图片理解**：支持粘贴/拖拽上传量子电路图、代码截图等（需当前模型支持视觉）

快速开始
--------

1. 点击导航栏右侧的 AI 机器人图标（或按 ``Ctrl+/``）打开 AI 智能体
2. 在输入框中输入问题，按 ``Ctrl+Enter`` 或点击"发送"
3. 如需上传图片，点击输入框工具栏的图片图标，或直接粘贴/拖拽图片

选择模型
--------

输入框下方工具栏（Token 圆环左侧）提供模型下拉菜单：

- 菜单项展示模型显示名，自定义模型追加 ``(自定义)`` 来源标识并优先显示；
  内置模型仅显示模型显示名
- **切换只影响后续消息**，已发出和排队中的消息仍使用各自发送时的模型
- 排队消息后切换模型，不会改写队列中消息的快照
- 编辑历史问题重试、重新生成回答时，使用执行操作时当前选中的模型
- 会话会保存最近使用的模型：刷新页面或重新打开会话时自动恢复；
  新建会话重置为配置中的默认模型（``[[AI.AGENT.MODELS]]`` 第一项）
- 若会话保存的模型已从配置中删除，自动回退到默认模型
- 旧版本服务端没有模型清单接口时，菜单禁用并显示"默认模型"，
  普通对话不受任何影响

**视觉限制**：当前模型 ``VISION_ENABLED=false`` 时图片按钮禁用；
若已附加图片后切换到无视觉模型，发送会被阻止并提示，附件不会
被静默丢弃，可切回支持视觉的模型后再发送。

推理强度动态覆盖
----------------

模型选择旁的“推理”下拉菜单支持“默认 / 低 / 中 / 高”。默认表示跟随当前模型的
服务端配置或自定义配置；其余选项按当前模型保存为本次页面会话中的动态覆盖，
仅影响后续消息，不修改 ``qcos.toml`` 或自定义模型的默认配置，也无需重启服务。
排队消息保存各自的推理强度快照。内置模型通过 ``POST /v1/ai/chat/agui`` 的
``reasoning_effort`` 字段传递，自定义模型则更新当次浏览器直连请求。

编辑历史问题
------------

1. 点击用户问题下方的编辑按钮，在弹窗中修改问题内容
2. 点击“重新生成”，系统会删除该问题及其后续回答，再以新问题生成回答
3. 原问题中的图片附件会自动保留；点击“取消”不会修改会话历史

配置
----

用户可在“账户设置 -> AI智能体设置”新增、编辑或删除自定义模型，填写配置名称、
API 提供商、基础 URL、API 密钥、上游模型名、推理强度、上下文窗口及图片分析能力。
配置按当前 QCOS 用户和服务端实例隔离，保存在当前浏览器的 localStorage 中；API 密钥为明文存储，
请勿在公共设备上保存敏感密钥。刷新页面后配置仍保留，清除浏览器站点数据会删除配置。

自定义模型由浏览器直接请求用户配置的服务，对话内容、图片附件和 API 密钥均不经过
Node.js/QCOS，也不调用 ``/v1/ai/chat``。此模式不使用 QCOS 知识库检索或 MCP 工具，
直连消息仅保留在当前页面内存中，不写入 QCOS 会话，刷新页面后不会恢复这些消息。
模型服务必须允许浏览器跨域访问（CORS）；通过 HTTPS 打开的 WebUI 还受浏览器混合内容
安全策略限制，可能无法直连 HTTP 服务。

服务端内置 AI 智能体的配置位于 ``etc/qcos/qcos.toml`` 的 ``[AI]`` 节，详见 :ref:`ai-configuration` ：

.. code-block:: toml

   [AI]
   ENABLED = true

   [AI.AGENT]
   EMBEDDING_MODEL = "bge-large-zh-v1.5"
   SESSION_TTL_SECONDS = 604800

   # 第一项为默认模型
   [[AI.AGENT.MODELS]]
   ID = "qwen-main"
   PROVIDER = "openai_compatible"
   BASE_URL = "http://vllm:8000/v1"
   MODEL = "Qwen/Qwen2.5-72B-Instruct"
   VISION_ENABLED = false

支持的 LLM Provider
~~~~~~~~~~~~~~~~~~~

- ``openai_compatible``：任何兼容 OpenAI ``/v1/chat/completions`` 协议的端点
  （vLLM、Ollama、DeepSeek、Moonshot、Qwen、LiteLLM 等）
- ``openai``：官方 OpenAI API
- ``anthropic``：Claude（通过 pydantic-ai 的 AnthropicModel）

AI 智能体的完整配置项说明（多模型 / 视觉 / Embedding / 会话 / 图片限制等）
请参考 :doc:`configuration`。

.. _ai-custom-model-proxy:

自定义模型本地代理
------------------

``bin/qcos-ai-proxy.py`` 是面向浏览器自定义模型的透明 HTTP 代理，用于给
本地模型服务或本地网关补充 CORS 和私有网络访问（PNA）响应头，并透传
SSE 流式响应。它仅使用 Python 3 标准库，不需要安装额外依赖。

典型链路如下：

.. code-block:: text

   QCOS WebUI 自定义模型
           |
           | http://127.0.0.1:18721/v1
           v
   qcos-ai-proxy（处理 CORS/PNA）
           |
           | http://127.0.0.1:15721
           v
   CC Switch 本地路由（可选，切换供应商/协议转换/注入密钥）
           |
           v
   当前模型供应商或本地模型服务

.. important::

   ``qcos-ai-proxy`` **只转发 HTTP 请求，不做 OpenAI 与 Anthropic 协议转换，
   也不负责供应商切换**。需要协议转换、供应商热切换或密钥注入时，应使用
   CC Switch 本地路由；不需要这些能力时，可把 ``--target-base`` 直接指向
   vLLM、Ollama 等模型服务。

启动代理
~~~~~~~~

在 QCOS 源码根目录、且在 **运行浏览器的同一台机器** 上执行：

.. code-block:: console

   python bin/qcos-ai-proxy.py --target-base http://127.0.0.1:15721 --allowed-origin "http://localhost:8080"

参数说明：

- ``--target-base``：实际上游地址。上面的 ``15721`` 是 CC Switch 本地路由
  默认端口；不使用 CC Switch 时，改成模型服务地址，例如 Ollama 的
  ``http://127.0.0.1:11434``。
- ``--allowed-origin``：WebUI 的完整 Origin（协议、主机和端口），不包含
  路径。默认值 ``*`` 允许所有来源，仅建议在受信任的开发环境使用。
- ``--listen-host`` / ``--listen-port``：代理监听地址和端口，默认分别为
  ``127.0.0.1`` / ``18721``。
- ``--timeout``：上游连接和读取超时，默认 600 秒。

代理需要在使用期间保持运行。单请求异常、上游连接失败或服务循环异常不会
使进程退出；按 ``Ctrl+C`` 停止代理。完整参数可通过
``python bin/qcos-ai-proxy.py --help`` 查看。

.. note::

   推荐让 ``--target-base`` 指向上游根地址，并在 QCOS 的 OpenAI Compatible
   基础 URL 中保留 ``/v1``。如果 ``--target-base`` 已包含 ``/v1``，QCOS
   基础 URL 应改为 ``http://127.0.0.1:18721``，避免请求变成
   ``/v1/v1/chat/completions``。

在账户设置中添加自定义模型
~~~~~~~~~~~~~~~~~~~~~~~~~~

1. 登录 QCOS WebUI，进入“账户设置 -> AI智能体设置”。
2. 点击“新增配置”，按下表填写：

   .. list-table::
      :header-rows: 1
      :widths: 20 80

      * - 字段
        - 填写方法
      * - 配置名称
        - 任意便于识别的名称，例如 ``本地 Qwen``。
      * - API 提供商
        - OpenAI 兼容服务选择 ``OpenAI Compatible``；Anthropic Messages
          服务选择 ``Anthropic``。
      * - 基础 URL
        - OpenAI Compatible 默认填 ``http://127.0.0.1:18721/v1``；
          Anthropic 默认填 ``http://127.0.0.1:18721``。
      * - API 密钥
        - 直连模型服务时按上游认证要求填写，无认证可留空。经 CC Switch
          本地路由时，可使用其路由配置采用的 ``PROXY_MANAGED`` 占位符，
          真实密钥由 CC Switch 注入，避免在浏览器重复保存真实密钥。
      * - 模型
        - 上游实际模型 ID，或 CC Switch 当前供应商模型映射所接受的名称；
          代理不会改写模型名。
      * - 推理强度
        - 默认不发送推理参数；低 / 中 / 高分别对应 ``low`` / ``medium`` /
          ``high``。OpenAI 及兼容服务使用 ``reasoning_effort``，Anthropic
          映射为扩展思考预算；需上游模型实际支持。
      * - 上下文窗口
        - 填写模型真实支持的最大 Token 数，例如 ``131072``；留空时聊天
          工具栏显示“未知”，不会使用默认猜测值。
      * - 支持图片分析
        - 仅在当前上游及协议转换链路均支持图片输入时开启。

3. 保存配置，点击导航栏右侧 AI 机器人图标。
4. 在输入框下方的模型下拉菜单中选择刚添加的 ``配置名称 (自定义)``，
   再发送消息。

自定义模型仍遵循浏览器直连模式的限制：不调用 QCOS 后端对话接口，不使用
QCOS 知识库或 MCP 工具，直连消息不写入 QCOS 会话。需要真实设备或作业
操作时，应切换回服务端内置模型。

与 CC Switch 配合使用
~~~~~~~~~~~~~~~~~~~~~

CC Switch 用于管理 Claude Code、Codex 等客户端的供应商配置，其本地路由
还提供协议转换、供应商切换、故障转移和密钥注入。QCOS 可以把该本地路由
当作自定义模型的上游。CC Switch 安装和不同版本的界面操作以其
`官方用户手册 <https://github.com/farion1231/cc-switch/blob/main/docs/user-manual/zh/README.md>`_
为准：

1. 在 CC Switch 中添加或选择供应商，填写该供应商的**真实上游地址、密钥和
   模型信息**。这里不要填写 ``qcos-ai-proxy`` 地址，以免形成转发环路。
2. 打开“设置 -> 本地路由 -> 服务”，确认监听地址为 ``127.0.0.1``、端口为
   ``15721``，并启动服务。从应用的“路由”页进入路由模式也会自动启动服务。
3. 启动 ``qcos-ai-proxy``，让 ``--target-base`` 指向该本地路由。
4. 按上一节在 QCOS 中添加并选择自定义模型。
5. 在 CC Switch 中切换本地路由目标后，后续经该路由的 QCOS 请求也会使用
   新供应商。若新供应商要求不同的模型 ID，还需在“AI智能体设置”中编辑模型
   名或新增配置，并在聊天界面重新选择。

Claude Code、Codex 等由 CC Switch 管理的客户端继续使用其“直连”或“路由”
模式即可，**不需要再配置 ``qcos-ai-proxy``**。后者主要解决 QCOS 浏览器
直连时的跨域问题。CC Switch 的供应商配置与 QCOS 浏览器中的自定义模型
配置互不自动同步。

故障排查与安全
~~~~~~~~~~~~~~

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - 现象
     - 检查项
   * - 返回 ``502``
     - 上游或 CC Switch 本地路由未启动、``--target-base`` 端口错误；
       查看代理终端中的 ``Upstream request failed`` 日志。
   * - 浏览器提示 CORS/PNA 错误
     - ``--allowed-origin`` 必须与 WebUI Origin 完全一致；修改参数后重启
       代理并刷新页面。
   * - 返回 ``401`` / ``403``
     - 检查 API 密钥或 ``PROXY_MANAGED`` 占位方式，以及 CC Switch 当前
       供应商的密钥配置。
   * - 返回 ``404`` 或模型不存在
     - 检查是否重复拼接 ``/v1``、上游是否支持对应 API 路径，以及 QCOS
       模型名是否与当前供应商或模型映射一致。
   * - 连接被拒绝
     - 确认代理正在运行。``127.0.0.1`` 始终指浏览器所在机器，不是远程
       QCOS 服务器。

代理默认仅监听本机回环地址，且不实现 QCOS 用户鉴权。不要把
``--listen-host`` 改为 ``0.0.0.0`` 后暴露到不受信任的网络；
``--allowed-origin`` 只是浏览器跨域限制，不是访问认证。代理处理 CORS/PNA
不代表可以绕过 HTTPS 页面的全部混合内容限制，正式部署仍应使用符合浏览器
安全策略的 HTTPS 入口。自定义模型的真实 API 密钥若以明文保存在浏览器
localStorage 中，仍应遵循公共设备禁用和定期轮换原则。

知识库索引
----------

AI 智能体的知识库来源于 QCOS 的 Sphinx 文档，部署后需要手动构建 RAG
索引才能启用知识库检索。索引构建的详细步骤请参考 :doc:`rag-index`。

快捷键
------

- ``Ctrl+/``：显示 / 隐藏 AI 智能体
- ``Ctrl+Shift+/``：在 Drawer 与 Floating 模式之间切换
- ``Ctrl+Enter``：发送消息

相关章节
--------

- :ref:`ai-configuration` — 完整配置项说明
- :ref:`ai-embedding` — Embedding 服务部署
- :ref:`ai-rag-index` — RAG 知识库索引构建
