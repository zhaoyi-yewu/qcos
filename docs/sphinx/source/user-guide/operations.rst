运维指导
===========

本章节介绍QCOS运维相关指导。

.. contents:: 目录
   :local:
   :depth: 3

检查容器启动失败原因？
--------------------------------
- 检查 Docker 状态

.. code-block:: shell

    systemctl status docker

- 查看容器启动日志

.. code-block:: shell

    docker logs qcos
    或者
    docker logs qcos-dev

如何查看API日志？
--------------------------------
.. code-block:: shell

    tail -f /var/log/qcos/qcos-api.log
    或者
    cat /var/log/qcos/qcos-api.log | grep ERROR

如何查看引擎或者驱动执行报错问题？
------------------------------------
.. code-block:: shell

    tail -f /var/log/qcos/devices/{设备名}/dev-{设备名}.log
    或者
    cat /var/log/qcos/devices/{设备名}/dev-{设备名}.log | grep ERROR

数据库备份
--------------------------------------

QCOS 使用 PostgreSQL 作为主数据库，定期备份可防止数据丢失。备份通过 ``pg_dump`` 工具导出数据库为 SQL 脚本文件，恢复时可直接执行该脚本重建数据。

**方式一：Docker 环境下备份**

在 Docker 部署环境中，通过 ``docker exec`` 在 PostgreSQL 容器内执行 ``pg_dump``，将数据库导出到宿主机挂载的备份目录：

.. code-block:: shell

   # 在 postgres 容器内执行 pg_dump，导出 qcos 数据库
   docker exec postgres pg_dump \
       --host 127.0.0.1 \
       --username qcos \
       --dbname qcos \
       --file /var/qcos/backup/database/qcos-database.sql

**方式二：使用 export-database.py 脚本备份 (需自行安装匹配PGSQL server的pg_dump命令版本)**

QCOS 提供了 ``bin/export-database.py`` 脚本，
支持 sql / csv / json / toml 多种导出格式，
可通过参数指定数据库名称、连接地址、用户名和密码：

.. code-block:: shell

   # 默认导出 qcos 数据库为 sql 文件
   python3 bin/export-database.py

   # 指定数据库、连接地址和输出文件
   python3 bin/export-database.py \
       --db-name qcos \
       --db-url 127.0.0.1:5432 \
       --username qcos \
       --password <password> \
       --output /tmp/qcos-backup.sql

   # 导出为 json 格式
   python3 bin/export-database.py -t json -o /tmp/qcos-backup.json

.. note::

   - 建议通过定时任务（如 crontab）每日自动备份，并保留近 7 天的备份文件。
   - 备份文件应存储在与数据库服务器不同的介质上，避免单点故障导致备份丢失。
   - ``pg_dump`` 方式导出完整数据库（含结构和数据）；
     ``export-database.py`` 的 sql 模式同样使用 ``pg_dump``，
     csv/json/toml 模式则通过 SQLAlchemy 逐表导出数据。

现场环境备份与诊断
--------------------------------------

发生作业排队、服务异常或资源告警时，建议先保存现场，再进行诊断和处置。
两个脚本均要求 Python 3.11 或更高版本，默认从 ``/etc/qcos/qcos.toml`` 读取配置，
可通过 ``-c`` 或 ``--config-file`` 指定其他主配置文件。
建议使用 root 或具备相应读取权限的账号执行，
以免遗漏系统日志、其他用户进程或受保护的配置文件。

现场备份：qcos-backup.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``bin/qcos-backup.py`` 用于采集某一时刻的现网环境，并生成 ``.tar.gz`` 压缩包。
采集过程不会停止或重启 QCOS 服务。归档默认保存在当前目录，文件名包含主机名和时间：

.. code-block:: shell

   python3 ./bin/qcos-backup.py

   # 指定输出文件
   python3 ./bin/qcos-backup.py \
       --output /var/qcos/backup/qcos-site.tar.gz

   # 无法连接数据库时，先保存其他现场信息
   python3 ./bin/qcos-backup.py --skip-database

归档主要包括：

- ``system/``：操作系统版本、内核、运行时间、CPU 信息、``mpstat -P ALL`` 逐核采样、
  ``top`` 批处理快照、内存、``ps aux``、进程树、磁盘空间及 inode、块设备、网络接口、
  路由、监听端口、服务状态和容器状态等。
- ``config/``：主配置文件及完整 ``/etc/qcos`` 配置目录。
- ``logs/``：``/var/log/qcos`` 下的 QCOS、设备、PostgreSQL、Redis 等日志，
  以及相关 Docker 容器日志。单个日志超过 100 MiB 时仅保留尾部。
- ``database/``：根据配置备份 QCOS 和 Prefect 数据库。SQLite 使用一致性在线备份；
  PostgreSQL 优先调用 ``pg_dump``，不可用时尝试在 ``postgres`` 容器内执行。
- ``manifest.json``：采集时间、环境信息，以及每一项采集的成功、失败或跳过状态。

常用参数：

- ``-c/--config-file``、``--config-dir``、``--log-dir``：覆盖默认配置和日志路径。
- ``--max-log-file-size MB``：调整单日志完整复制上限，超出后仅保留尾部。
- ``--command-timeout SECONDS``：普通采集命令超时，默认 20 秒。
- ``--database-timeout SECONDS``：单个数据库备份超时，默认 300 秒。

PostgreSQL 备份需要安装与服务器兼容的 ``pg_dump``，或者可访问名为 ``postgres``
的 Docker 容器。连接地址和密码从 QCOS 配置及其引用的环境变量读取，不要在命令行
明文输入密码。某项采集失败不会中断其他采集，完成后必须检查 ``manifest.json``
中的 ``error`` 项，尤其要确认数据库是否真正备份成功。

.. warning::

   备份包中的配置文件、进程参数和日志可能包含密码、密钥、Token 或业务数据。
   归档文件权限会设置为仅所有者可读写，但传输前仍应加密，并限制保存范围和保留时间。

现场诊断：qcos-diagnose.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``bin/qcos-diagnose.py`` 对当前主机执行只读检查，不重启服务、不清理文件，
也不修改数据库。检查结果分为“正常”“信息”“警告”“严重”，并给出可能原因和处理建议：

.. code-block:: shell

   python3 ./bin/qcos-diagnose.py

   # 保存 JSON 报告，便于附加到问题单
   python3 ./bin/qcos-diagnose.py --output /tmp/qcos-diagnose.json

   # 隔离网络或仅需快速检查本机资源时
   python3 ./bin/qcos-diagnose.py --skip-network --skip-logs

默认检查以下项目：

- 主配置和设备 TOML 语法、设备配置文件是否齐全、端口冲突、权限及 SSL 文件、
  不安全的 CORS 配置，以及 QCOS API、Transpiler、Prefect 是否开启 DEBUG 或更低日志级别。
- CPU 核数及 1/5/15 分钟负载、可用内存、各挂载点磁盘空间和 inode、僵尸及 D 状态进程。
- QCOS 相关 Docker 容器和 systemd failed 单元。
- QCOS、Prefect 数据库的文件权限或 TCP 连通性，Redis TCP 连通性，
  QCOS API JSON-RPC ping 和 Prefect API health。
- 最近 24 小时更新的日志尾部样本，统计错误记录，提示 OOM、磁盘写满等问题；
  发现 DEBUG、TRACE 或 NOTSET 记录时会告警并指出对应组件。

``--disk-warning`` 和 ``--disk-critical`` 分别设置磁盘空间/inode 的警告和严重阈值，
默认为 85% 和 95%；``--log-hours`` 调整日志时间范围；``--skip-network`` 可跳过
TCP/HTTP 检查。TCP 连通只代表端口可建立连接，不代表数据库认证和查询一定正常。

退出码为 ``0`` 表示未发现警告或严重问题，``1`` 表示发现至少一个潜在问题，
``2`` 表示参数错误或 JSON 报告写入失败。JSON 报告不包含配置值和日志原文，
但仍包含主机名、操作系统和文件路径，应按内部运维资料管理。

建议将诊断报告与 ``qcos-backup.py`` 生成的归档一并提供给支持人员，避免只根据
最后一条报错判断根因。

作业一直在排队(QUEUE)状态
--------------------------------------

可以检查下列问题：

- 是否有正在 running 的作业正在使用该设备。
- 设备 work pool 是否健康。
- 设备 work pool 中的队列是否存在。
