生产环境部署指导
============================

本章节介绍在生产环境下完成QCOS的容器化部署方式和注意点。

.. contents:: 目录
   :local:
   :depth: 3

基础环境部署和配置
------------------

openEuler 环境配置（推荐）
~~~~~~~~~~~~~~~~~~~~~~~~~~

QCOS 官方已适配 openEuler 24.03 (LTS)，生产环境推荐直接在 openEuler
系统上完成基础环境部署和配置。按以下步骤完成系统优化与工具安装。

系统优化与工具安装
^^^^^^^^^^^^^^^^^^

**步骤 1：安装部署配套工具**

.. code-block:: shell

   sudo dnf install -y git python3 python3-pip vim wget curl dnf-utils dnf-plugins-core
   sudo dnf install -y device-mapper-persistent-data lvm2 rsync

**步骤 2：安装和配置 Docker**

.. code-block:: shell

   # Docker 网络配置
   sudo tee /etc/sysctl.d/docker.conf << EOF
   net.ipv4.ip_forward = 1
   net.bridge.bridge-nf-call-iptables = 1
   EOF

   # 加载 bridge 内核模块，开机自启
   sudo modprobe br_netfilter
   sudo tee /etc/modules-load.d/br_netfilter.conf <<EOF
   br_netfilter
   EOF

   # 配置生效
   sudo sysctl --system

   # 安装 Docker
   sudo dnf install -y docker-ce docker-ce-cli containerd.io

   # 启动 Docker 服务并设置开机自启
   sudo systemctl start docker
   sudo systemctl enable docker

   # 验证 Docker 服务状态
   sudo systemctl status docker

   # 重新登录生效后验证安装
   docker --version
   docker-compose --version
   docker ps

Ubuntu 环境配置
~~~~~~~~~~~~~~~

配置基础环境
^^^^^^^^^^^^

系统优化与工具安装
""""""""""""""""""

**步骤 1：安装基础工具**

.. code-block:: shell

   sudo apt install -y git python3 python3-pip vim wget curl apt-utils apt-transport-https thin-provisioning-tools lvm2 rsync telnet

**步骤 2：安装和配置 Docker**

.. code-block:: shell

   # Docker 网络配置
   sudo tee /etc/sysctl.d/docker.conf << EOF
   net.ipv4.ip_forward = 1
   net.bridge.bridge-nf-call-iptables = 1
   EOF

   # 加载 bridge 内核模块，开机自启
   sudo modprobe br_netfilter
   sudo tee /etc/modules-load.d/br_netfilter.conf <<EOF
   br_netfilter
   EOF

   # 配置生效
   sudo sysctl --system

   # 安装 Docker
   sudo apt install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin

   # 启动 Docker 服务并设置开机自启
   sudo systemctl start docker
   sudo systemctl enable docker

   # 验证 Docker 服务状态
   sudo systemctl status docker

   # 验证安装
   docker --version
   docker-compose --version
   docker ps

Windows 环境配置（基于 WSL 环境）
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

安装 WSL2 环境
^^^^^^^^^^^^^^

前提条件
""""""""

Windows 机器需要支持虚拟化，并且需要在 BIOS 中开启虚拟化技术，因为 WSL2 基于 Hyper-V。在 cmd 命令行中输入 ``systeminfo``，看到如下信息表示支持 Hyper-V：

.. code-block:: text

   Hyper-V 要求:     虚拟机监视器模式扩展: 是
                     固件中已启用虚拟化: 是
                     二级地址转换: 是
                     数据执行保护可用: 是

目前 Win10 和 Win11 基本都支持虚拟化，建议升级到最新版本。

开启 WSL（Windows Subsystem for Linux）及其核心依赖组件，然后重启电脑：

.. code-block:: shell

   # 启用 Linux 子系统功能
   dism.exe /online /enable-feature /featurename:Microsoft-Windows-Subsystem-Linux /all /norestart

   # 启用虚拟机平台功能
   dism.exe /online /enable-feature /featurename:VirtualMachinePlatform /all /norestart

安装步骤
""""""""

以管理员身份打开 PowerShell（右键开始菜单 → Windows PowerShell(管理员)），运行：

.. code-block:: shell

   wsl --install

自动启用 WSL 和虚拟机平台功能，默认安装 Ubuntu（最新 LTS 版），自动设置 WSL2 为默认版本（若系统支持）。安装需要 5-10 分钟，完成后需重启电脑。

重启之后设置 WSL2 版本：

.. code-block:: shell

   wsl --set-default-version 2

查看当前 WSL 版本情况，并更新到最新版本：

.. code-block:: shell

   # 查看版本
   wsl --version

   # 更新
   wsl --update

openEuler 系统安装
^^^^^^^^^^^^^^^^^^

微软应用商店安装（推荐）
""""""""""""""""""""""""

在 `微软应用商店 <https://apps.microsoft.com>`_ 中搜索 ``openEuler``，选择 openEuler 24.03 版本，点击安装。

命令行安装
""""""""""

若不能访问微软应用商店，则使用命令行安装。访问 `openEuler 官方 WSL 安装页面 <https://www.openEuler.openatom.cn/zh/wiki/install/wsl/>`_，
下载最新版镜像包（本次使用 ``openEuler-WSL-24.03.zip``，大小约 225MB）解压。

.. code-block:: shell

   # 创建安装目录
   mkdir D:\openEuler-WSL
   cd D:\openEuler-WSL

   # 解压下载的 ZIP 文件
   Expand-Archive -Path .\openEuler-WSL-24.03.zip -DestinationPath .\extracted -Force

   # 安装证书（双击解压后的 DistroLauncher-Appx_2403.0.1.0_x64_ARM64.cer）
   # 依次选择：安装证书 → 本地计算机 → 将所有的证书都放入下列存储 → 受信任的人

安装 openEuler：

.. code-block:: shell

   # 以管理员身份运行 PowerShell
   Set-ExecutionPolicy Bypass -Scope Process -Force
   cd .\extracted
   .\Install.ps1

进入 openEuler 系统
"""""""""""""""""""

安装完成后首先配置 WSL 配置。在 ``C:\Users\<用户名>\`` 目录下创建 ``.wslconfig`` 文件，内容如下：

.. code-block:: text

   [wsl2]
   memory=6GB
   processors=4
   swap=20GB
   swapFile=D:\WSL\swap.vhdx
   autoMemoryReclaim=true
   localhostForwarding=true
   guiApplications=true
   gpu=true
   dns=8.8.8.8
   networkingMode=mirrored
   firewall=false
   autoProxy=true
   nestedVirtualization=true

有两种方式进入系统：

1. Windows 应用中直接进入
2. 命令行中输入以下命令：

.. code-block:: shell

   wsl --list --verbose

查看已经安装的系统，然后输入命令进入：

.. code-block:: shell

   wsl -d openEuler-24.03

.. note::

   首次进入系统会提示创建用户账户。

WSL 系统和 Windows 系统文件互访
""""""""""""""""""""""""""""""""

- Windows 系统目录在 WSL 中自动映射到 ``/mnt`` 目录，如 C 盘映射到 ``/mnt/c``，D 盘映射到 ``/mnt/d``，可以在 WSL 中直接访问。
- WSL 文件系统目录在 Windows 中的位置：``\\wsl.localhost\openEuler-24.03``。

WSL 设置默认用户
""""""""""""""""

1. 启动 WSL 并进入 Linux 环境。
2. 编辑 ``/etc/wsl.conf`` 文件（如果不存在请创建）：

.. code-block:: shell

   sudo vim /etc/wsl.conf

3. 添加以下内容，将 ``xxx`` 替换为目标用户名：

.. code-block:: text

   [user]
   default = xxx

4. 保存并退出编辑器。
5. 关闭所有 WSL 实例并运行以下命令重启：

.. code-block:: shell

   wsl --shutdown

其他 WSL 管理命令：

.. code-block:: shell

   # root 账号进入
   wsl --user root

   # 停止运行 WSL
   wsl --shutdown openEuler

配置基础环境
^^^^^^^^^^^^

系统优化与工具安装
""""""""""""""""""

**步骤 1：安装部署配套工具**

.. code-block:: shell

   sudo dnf install -y git python3 python3-pip vim wget curl dnf-utils dnf-plugins-core
   sudo dnf install -y device-mapper-persistent-data lvm2 rsync

**步骤 2：安装和配置 Docker**

.. code-block:: shell

   # Docker 网络配置
   sudo tee /etc/sysctl.d/docker.conf << EOF
   net.ipv4.ip_forward = 1
   net.bridge.bridge-nf-call-iptables = 1
   EOF

   # 配置生效
   sudo sysctl --system

   # 安装 Docker
   sudo dnf install -y docker-ce docker-ce-cli containerd.io

   # 启动 Docker 服务并设置开机自启
   sudo systemctl start docker
   sudo systemctl enable docker

   # 验证 Docker 服务状态
   sudo systemctl status docker

   # 验证安装
   docker-compose --version

Q&A（WSL 相关）
"""""""""""""""

**1. wsl --install 出现 HCS_E_HYPERV_NOT_INSTALLED 错误**

在管理员窗口中执行以下命令，然后重启：

.. code-block:: shell

   bcdedit /set hypervisorlaunchtype auto

**2. wsl --install 出现 InstallDistro/WININET_E_TIMEOUT 错误**

网络问题，使用 GitHub 代理或检查网络连接。

**3. 安装 OpenEuler 时出现证书错误**

确保证书安装到了"受信任的人"存储中，或重新安装证书。

QCOS 部署
---------

部署前检查
~~~~~~~~~~

正式部署 QCOS 之前，先完成硬件服务器检查与网络访问白名单开放，
避免部署后因资源不足或网络不通返工。

硬件服务器检查
^^^^^^^^^^^^^^

- **CPU 与负载**：确认 CPU 核数满足部署规模（``lscpu``）
- **内存**：确认可用内存充足（``free -h``）
- **磁盘**：确认可用磁盘空间充足（``df -h``）。包括：/根分区、/apps、/etc/、/var等目录分区
- **网络**：确认部署机可访问 DockerHub（或离线镜像仓库）、
  上层调用方与部署机之间网络互通。

网络访问白名单
^^^^^^^^^^^^^^^^^

QCOS 各服务的监听端口与用途详见 :doc:`network-ports`。环境部署前，
应根据该端口矩阵和上层调用方的 IP 地址，在防火墙中按白名单方式
开放访问，仅放行必要的来源与端口：

- **对外开放**：QCOS API（默认 ``18400``）与 WebUI（默认 ``18401``）
  仅对上层调用方的 IP 地址开放。
- **仅本机/内网**：Prefect（``4200``）、Redis（``6379``）、
  PostgreSQL（``5432``）为内部组件，不对公网开放；
  监控组件（Prometheus ``9090``、Alertmanager ``9093``、
  Grafana ``3000``、Node Exporter ``9100``、Process Exporter
  ``9256``、VictoriaLogs ``9428``）仅在内网开放。

防火墙白名单最好在硬件网关侧配置
如无条件，也可在操作系统侧配置，以 firewalld 为例，仅允许上层调用方 IP（如 ``10.0.0.0/24``）
访问 API 与 WebUI 端口：

.. code-block:: shell

   # 仅允许指定网段访问 QCOS API 与 WebUI
   sudo firewall-cmd --permanent --new-zone=qcos
   sudo firewall-cmd --permanent --zone=qcos --add-source=10.0.0.0/24
   sudo firewall-cmd --permanent --zone=qcos --add-port=18400/tcp
   sudo firewall-cmd --permanent --zone=qcos --add-port=18401/tcp
   sudo firewall-cmd --reload

   # 核查生效规则
   sudo firewall-cmd --zone=qcos --list-all

未列入白名单的来源访问上述端口将被拒绝；内部组件端口无需在
防火墙中对外开放（容器默认 host 网络模式，监听地址按
:doc:`network-ports` 中的配置项限定）。

准备 QCOS 相关镜像
~~~~~~~~~~~~~~~~~~

1. 准备下列容器镜像文件，并放入目录 ``/apps/images``：

**QCOS 镜像（必须）**

.. code-block:: text

   qcos-amd64-2.0.0.tar.xz
   qcos-cli-amd64-2.0.0.tar.xz
   qcos-webui-amd64-2.0.0.tar.xz

**QCOS 中间件（必须）**

.. code-block:: text

   pgsql-pgvector-amd64-pg18-trixie.tar.xz
   prefect-amd64-3.8.3-python3.13.tar.xz
   redis-amd64-7.2.7.tar.xz

**监控告警相关（可选）**

.. code-block:: text

   prometheus-amd64-v2.51.0.tar.xz
   alertmanager-amd64-v0.27.0.tar.xz
   fluent-bit-amd64-5.1.tar.xz
   victoria-logs-amd64-v1.53.0.tar.xz
   node-exporter-amd64-v1.12.1.tar.xz
   process-exporter-amd64-v0.8.7.tar.xz

**AI相关（可选）**
.. code-block:: text

   text-embeddings-inference-amd64-cpu-1.9.tar.xz

2. 加载容器镜像：

.. code-block:: shell

   docker load -i /apps/images/qcos-amd64-2.0.0.tar.xz
   docker load -i /apps/images/qcos-cli-amd64-2.0.0.tar.xz
   docker load -i /apps/images/qcos-webui-amd64-2.0.0.tar.xz

   docker load -i /apps/images/pgsql-pgvector-amd64-pg18-trixie.tar.xz
   docker load -i /apps/images/prefect-amd64-3.8.3-python3.13.tar.xz
   docker load -i /apps/images/redis-amd64-7.2.7.tar.xz

   docker load -i /apps/images/prometheus-amd64-v2.51.0.tar.xz
   docker load -i /apps/images/alertmanager-amd64-v0.27.0.tar.xz
   docker load -i /apps/images/fluent-bit-amd64-5.1.tar.xz
   docker load -i /apps/images/victoria-logs-amd64-v1.53.0.tar.xz
   docker load -i /apps/images/node-exporter-amd64-v1.12.1.tar.xz
   docker load -i /apps/images/process-exporter-amd64-v0.8.7.tar.xz
   docker load -i /apps/images/grafana-amd64-10.4.0.tar.xz

3. 下列镜像也可以从网络上下载（可选）：

.. code-block:: shell

   docker pull qcos/qcos:2.0.0  或者最新版开发版:  docker pull qcos/qcos:latest
   docker pull qcos/qcos-cli:2.0.0  或者最新版开发版:  docker pull qcos/qcos-cli:latest
   docker pull qcos/qcos-webui:2.0.0  或者最新版开发版:  docker pull qcos/qcos-webui:latest

   docker pull pgvector/pgvector:pg18-trixie
   docker pull prefecthq/prefect:3.8.3-python3.13
   docker pull redis:7.2.7

   docker pull prom/prometheus:v2.51.0
   docker pull quay.io/prometheus/alertmanager:v0.27.0
   docker pull fluent/fluent-bit:5.1
   docker pull victoriametrics/victoria-logs:v1.53.0
   docker pull prom/node-exporter:v1.12.1
   docker pull ncabatoff/process-exporter:v0.8.7
   docker pull grafana/grafana:10.4.0

   如果下载不了, 可以尝试代理, 比如:
   docker pull m.daocloud.io/docker.io/redis:7.2.7
   docker tag m.daocloud.io/docker.io/redis:7.2.7 docker.io/redis:7.2.7

   docker pull m.daocloud.io/docker.io/prom/prometheus:v2.51.0
   docker tag m.daocloud.io/docker.io/prom/prometheus:v2.51.0 prom/prometheus:v2.51.0

准备部署工具
~~~~~~~~~~~~

以下两种方式，开发模式或者生产模式，选一种：

- **生产模式**：qcos/qcos-cli/qcos-webui 中的 QCOS 代码已经集成在容器镜像内部，如果要线上改代码，需要重新制作镜像和替换
- **开发模式**：qcos-dev/qcos-dev-cli/qcos-webui-dev 中的 QCOS 代码，会挂载使用宿主机上的代码，能够在线修改测试代码，及时修复问题

开发模式 (DEV)
^^^^^^^^^^^^^^

.. note::

   需使用 qcos-dev、qcos-dev-cli、qcos-webui-dev 镜像。

1. 把源代码整个目录打包压缩：

.. code-block:: shell

   tar czvf qcos-2.0.0.tar.gz ./WuYueOs

2. 把文件 ``qcos-2.0.0.tar.gz`` 复制到目标宿主机 ``/root/projects`` 下并解压：

.. code-block:: shell

   mkdir -p /root/projects
   cd /root/projects
   tar xzvf ./qcos-2.0.0.tar.gz

.. warning::

   都在 Linux 下操作，如果在 Windows 操作，文件属性会被修改。

生产模式 (PRODUCTION)
^^^^^^^^^^^^^^^^^^^^^

.. note::

   需使用 qcos、qcos-cli、qcos-webui 镜像。

1. 把部署工具目录打包压缩：

.. code-block:: shell

   tar czvf qcos-2.0.0.tar.gz ./WuYueOs/build-scripts

2. 把文件 ``qcos-2.0.0.tar.gz`` 复制到目标宿主机 ``/root/projects`` 下并解压：

.. code-block:: shell

   mkdir -p /root/projects
   cd /root/projects
   tar xzvf ./qcos-2.0.0.tar.gz

.. warning::

   都在 Linux 下操作，如果在 Windows 操作，文件属性会被修改。

配置 QCOS
~~~~~~~~~

配置 .env 文件
^^^^^^^^^^^^^^

进入 ``/root/projects/WuYueOs/build-scripts/`` 下，复制并配置 env：

.. code-block:: shell

   cd /root/projects/WuYueOs/build-scripts/
   cp ./env.template .env
   vim .env

``.env`` 文件关键配置项说明：

.. code-block:: text

   # copy env.template to .env, and configure .env

   # QCOS configures
   DEBUG=False

   # Local CICD mode
   LOCAL_CICD=False

   # Production mode: DEV=False. Development mode: DEV=True.
   DEV=False

   # Build wheel in sandbox: True, False
   BUILD_WHEEL_IN_SANDBOX=True

   # QCOS Linux system user in docker
   DOCKER_USER_QCOS=root

   # [Optional] Offline mode. OpenEuler yum mirror
   # examples:
   # YUM_MIRROR=http://mirrors.cmecloud.cn/openeuler
   # YUM_MIRROR=http://mirrors.bclinux.org/openeuler  (cmss internal use only)
   YUM_MIRROR=

   # [Optional] Offline mode. Python pip mirror
   # examples:
   # PIP_MIRROR=https://mirrors.aliyun.com/pypi/simple
   # PIP_MIRROR=http://mirrors.bclinux.org/bigcloud/bc-uns/bc-uns/pip/2.7/simple  (cmss internal use only)
   PIP_MIRROR=

   # [Optional] Offline mode. NPM mirror
   # examples:
   # NPM_MIRROR=https://registry.npmmirror.com
   # NPM_MIRROR=http://mirrors.bclinux.org:28081/repository/qcos/   (cmss internal use only)
   NPM_MIRROR=

   # [Optional] Python source code mirror
   # examples:
   # PYTHON_SRC_MIRROR=https://www.python.org/ftp/python/3.11.6/Python-3.11.6.tgz
   # PYTHON_SRC_MIRROR=http://mirrors.bclinux.org/bigcloud/bc-uns/bc-uns/extra_pkgs/pkgs/python/python-src/3.11.6/Python-3.11.6.tgz  (cmss internal use only)
   PYTHON_SRC_MIRROR=

   # [Optional] PYPY3 binary mirror
   # examples:
   # PYPY3_BIN_MIRROR=https://downloads.python.org/pypy/pypy3.11-v7.3.20-linux64.tar.bz2
   # PYPY3_BIN_MIRROR=http://mirrors.bclinux.org/bigcloud/bc-uns/bc-uns/extra_pkgs/pkgs/python/pypy/pypy3.11-v7.3.20-linux64.tar.bz2  (cmss internal use only)
   PYPY3_BIN_MIRROR=

   # [Optional] docker-compose binary mirror
   # examples:
   # DOCKER_COMPOSE_BIN_MIRROR=https://github.com/docker/compose/releases/download/v5.2.0/docker-compose-linux-x86_64
   # DOCKER_COMPOSE_BIN_MIRROR=http://mirrors.bclinux.org/bigcloud/bc-uns/bc-uns/extra_pkgs/pkgs/docker/docker-compose/docker-compose-linux-x86_64-v5.2.0  (cmss internal use only)
   DOCKER_COMPOSE_BIN_MIRROR=

QCOS 服务端配置：

.. code-block:: text

   # QCOS server configures
   API_SERVER_LISTEN_IP=
   API_SERVER_LISTEN_PORT=18400
   PREFECT_API_URL=http://{外部能访问的本地IP地址}:4200/api
   QCOS_VERSION=${QCOS_VERSION:-1.0.0}

   # REDIS server configures
   REDIS_SERVER_LISTEN_IP=127.0.0.1
   REDIS_SERVER_IP=127.0.0.1
   REDIS_SERVER_PORT=6379

   # QCOS client configures
   QCOS_SERVER_IP=127.0.0.1
   QCOS_SERVER_PORT=18400
   QCOS_CLI_DIST=.oe1
   QCOS_CLI_VERSION=${QCOS_CLI_VERSION:-1.0.0}

数据库配置：

.. code-block:: text

   # Postgres configures
   # DB_BACKEND: sqlite, postgres
   DB_BACKEND=postgres
   POSTGRES_ADMIN_PASSWORD={PG数据库管理员强密码}

   # QCOS database configs
   # pg: postgresql+pg8000://qcos:${QCOS_DATABASE_PASSWORD}@127.0.0.1:5432/qcos
   # sqlite: sqlite:////var/qcos/db/qcos.db?timeout=30&journal_mode=WAL
   # recommended: uppercase and lowercase letters, numbers, and special characters
   QCOS_DATABASE_PASSWORD={QCOS数据库强密码}
   QCOS_DATABASE_CONNECTION_URL=postgresql+pg8000://qcos:${QCOS_DATABASE_PASSWORD}@127.0.0.1:5432/qcos

用户认证配置：

.. code-block:: text

   # User configures
   # authentication mode: "no" (default), "jwt", "virtual_instance"
   QCOS_AUTH_MODE=no
   QCOS_VIRTUAL_INSTANCE_ID=1234

Prefect 配置：

.. code-block:: text

   # Prefect configures
   # The IP address that prefect-server listen on
   PREFECT_SERVER_API_HOST=0.0.0.0
   PREFECT_SERVER_PORT=4200
   PREFECT_LOCAL_STORAGE_PATH=/var/qcos/storage

   # Prefect database config
   # sqlite mode: sqlite+aiosqlite:////var/qcos/db/prefect.db?timeout=30&journal_mode=WAL
   # postgresql mode: postgresql+asyncpg://prefect:${PREFECT_DATABASE_PASSWORD}@127.0.0.1:5432/prefect
   PREFECT_DATABASE_PASSWORD={PREFECT数据库强密码}
   PREFECT_SERVER_DATABASE_CONNECTION_URL=postgresql+asyncpg://prefect:${PREFECT_DATABASE_PASSWORD}@127.0.0.1:5432/prefect

监控配置（可选）：

.. code-block:: text

   # monitoring configures
   ENABLE_METRICS=False
   METRICS_SERVER_LISTEN_IP=
   METRICS_SERVER_LISTEN_PORT=19400

   # prometheus
   PROMETHEUS_PORT=9090

   # grafana config
   GF_SERVER_ROOT_URL=http://localhost:3000
   GRAFANA_ADMIN_PASSWORD={GRAFANA管理员强密码}

   # alertmanager config
   ALERTMANAGER_PORT=9093

容器镜像名称和版本：

.. code-block:: text

   # container image name and version
   QCOS_CONTAINER_NAME=qcos
   QCOS_IMAGE_NAME=qcos
   QCOS_IMAGE_VERSION={QCOS容器镜像的版本号, 如1.7.0}
   PREFECT_IMAGE_NAME=prefecthq/prefect
   PREFECT_IMAGE_VERSION=3.7.8-python3.13
   REDIS_IMAGE_NAME=redis
   REDIS_IMAGE_VERSION=7.2.7
   POSTGRES_IMAGE_NAME=postgres
   POSTGRES_IMAGE_VERSION=18
   PROMETHEUS_IMAGE_NAME=prom/prometheus
   PROMETHEUS_IMAGE_VERSION=v2.51.0
   GRAFANA_IMAGE_NAME=grafana/grafana
   GRAFANA_IMAGE_VERSION=10.4.0
   ALERTMANAGER_IMAGE_NAME=quay.io/prometheus/alertmanager
   ALERTMANAGER_IMAGE_VERSION=v0.27.0
   CONTAINER_BASE_IMAGE=openeuler/openeuler:24.03-lts
   OUTPUT_IMAGE_DIR=./images
   QCOS_REGISTRY=
   REGISTRY=

配置全局配置文件 (qcos.toml)
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

参照代码库中 ``etc/qcos/qcos.toml``，创建和修改全局配置文件 ``/etc/qcos/qcos.toml``，
修改或添加 ``DEVICE_LIST`` 中的设备列表。

.. note::

   如果不创建该文件，容器模式下会自动创建。

完整配置文件内容如下（直接引用并展示代码库中的 ``etc/qcos/qcos.toml``，
与代码库保持同步）：

.. literalinclude:: ../../../../../etc/qcos/qcos.toml
   :language: toml

配置 admin 密码
^^^^^^^^^^^^^^^^^

QCOS 启动时会按 ``[USERS]`` 段的 ``DEFAULT_ADMIN_PASSWORD`` 初始化
内置 ``admin`` 用户。容器部署模式下，该值由 ``.env`` 中的
``DEFAULT_ADMIN_PASSWORD`` 注入，
因此生产环境**必须**在 ``.env`` 中配置强密码：

.. code-block:: shell

   # .env
   DEFAULT_ADMIN_PASSWORD={admin强密码}

同时建议复核 ``qcos.toml`` 的 ``[USERS]`` 段相关安全策略：

- ``PASSWORD_EXPIRY_DAYS``：密码到期天数（默认 ``90``，
  ``0`` 表示永不过期）。
- ``MAX_LOGIN_ATTEMPTS`` 与 ``LOCKOUT_DURATION_MINUTES``：
  连续登录失败锁定阈值与锁定时长（默认 5 次锁定 30 分钟）。

认证模式为 ``jwt`` 时，使用用户名 ``admin`` 与该密码登录；
免认证模式（``QCOS_AUTH_MODE=no``）下 ``anonymous`` 用户同样按
该密码初始化。首次登录后建议立即通过命令行或者 WebUI「账户设置 →
用户信息」或「用户管理」修改 admin 密码，并按需为其他使用者
创建普通用户（角色 ``user``）及其密码，避免共享 admin 账号。

配置设备配置文件
^^^^^^^^^^^^^^^^

设备配置文件必须位于 ``/etc/qcos/conf.d/`` 下，文件名需要和 ``qcos.toml`` 中 ``DEVICE_LIST`` 列出的设备名一致。
文件中 section 必须对应相关设备名。

以 ``lq_mq02`` 设备为例，创建 ``/etc/qcos/conf.d/lq_mq02.toml``：

.. code-block:: shell

   mkdir -p /etc/qcos/conf.d/
   vim /etc/qcos/conf.d/lq_mq02.toml

设备配置文件内容如下（直接引用并展示代码库中的
``etc/qcos/conf.d/lq_mq02.toml``，与代码库保持同步）：

.. literalinclude:: ../../../../../etc/qcos/conf.d/lq_mq02.toml
   :language: toml

部署时需要根据实际环境修改以下配置项：

.. list-table::
   :header-rows: 1
   :widths: 26 60 14

   * - 配置项
     - 说明
     - 是否必改
   * - ``token``
     - 设备后端的访问凭据，代码库中默认为空，**必须填入**。
       禁止明文填写：先执行 ``./bin/encrypt-password.py -e <明文token>``
       生成密文，再把密文填入该字段（见下文「配置文件中的加密方法」）
     - 必改
   * - ``url``
     - 设备后端 API 地址，默认 ``https://cloud.logicalqubit.com``；
       若实际接入地址不同，按真实地址修改
     - 按需
   * - ``chip_name``
     - 设备芯片名称，需与后端实际提供的芯片一致
     - 按需
   * - ``[lq_mq02]`` section 名
     - 必须与 ``qcos.toml`` 中 ``DEVICE_LIST`` 列出的设备名一致，
       且与配置文件名相同；更换设备名时需同步修改文件名与所有
       ``[lq_mq02.*]`` 子 section 名
     - 按需
   * - ``alias_name`` / ``description``
     - 设备别名与描述，在 WebUI 中展示，可按需修改
     - 可选
   * - ``enable_device_monitor`` / ``polling_interval``
     - 设备监控开关与轮询间隔（秒），默认开启、60 秒
     - 可选
   * - ``[lq_mq02.transpiler.qpu_configs]``
     - 量子比特数（``qubits``）、耦合器映射（``coupler_map.*``）、
       读出错误率（``readout_error.*``）与耦合器错误率
       （``coupler_error.*``），属于设备校准参数，应与设备最新
       校准数据保持一致，一般无需修改
     - 可选

.. note::

   配置文件创建后，还需在 ``/etc/qcos/qcos.toml`` 的 ``DEVICE_LIST``
   中加入 ``lq_mq02``，QCOS 才会加载该设备。

配置文件中的加密方法
^^^^^^^^^^^^^^^^^^^^

.. code-block:: shell

   # 进入 qcos 容器的 bin 目录
   cd /root/projects/WuYueOs/bin
   ./encrypt-password.py -e {需要加密的密码}

输出示例：

.. code-block:: text

   Original text : {需要加密的密码}
   Encrypted text: {加密后的密码}

SSL 证书生成和配置
^^^^^^^^^^^^^^^^^^

前提条件：在 ``qcos.toml`` 中开启 SSL 并生效。

**生成 SSL 证书**

.. code-block:: shell

   # 进入 bin 目录
   cd /root/projects/WuYueOs/bin

   # 运行证书生成脚本
   ./make-ssl-cert.py -i 127.0.0.1 {公网IP} -n localhost {公网域名, 可选} -d 36500

参数说明：

.. list-table::
   :header-rows: 1
   :widths: 20 80

   * - 参数
     - 说明
   * - ``-i`` / ``--ip-list``
     - IP 地址列表（支持多个）
   * - ``-n`` / ``--dns-list``
     - DNS 域名列表（支持多个）
   * - ``-d`` / ``--cert-days``
     - 证书有效期（天），默认 36500 天（约 100 年）

**复制证书到正确位置**

.. code-block:: shell

   # 如果是 docker，则保证 qcos/qcos-cli 容器内 mount 了 /etc/qcos 目录
   # 如果是 k8s 环境，则保证通过 secret 挂载了这几个文件到 qcos/qcos-cli 容器内
   sudo mkdir -p /etc/qcos/ssl
   sudo cp /tmp/qcos/ssl.crt /etc/qcos/ssl/
   sudo cp /tmp/qcos/ssl.key /etc/qcos/ssl/
   sudo cp /tmp/qcos/cacert.pem /etc/qcos/ssl/
   sudo chmod 400 /etc/qcos/ssl/*.key
   sudo chmod 644 /etc/qcos/ssl/*.crt /etc/qcos/ssl/*.pem

把这 3 个 SSL 证书文件（``ssl.crt``、``ssl.key``、``cacert.pem``）都发一份给客户端（云平台组）。

**通过命令行参数配置 SSL**

.. code-block:: shell

   qcos-cli --use-ssl --ssl-cafile /etc/qcos/ssl/cacert.pem version

**方式一：在 QCOS 容器中添加环境变量**

进入启动的 QCOS 容器：

.. code-block:: shell

   vim ~/.bashrc

添加环境变量：

.. code-block:: text

   SSL_CAFILE=/etc/qcos/ssl/cacert.pem
   SSL_KEYFILE=/etc/qcos/ssl/ssl.key
   SSL_CERTFILE=/etc/qcos/ssl/ssl.crt
   USE_SSL=true

使环境变量生效：

.. code-block:: shell

   source ~/.bashrc

.. note::

   该方法有个缺点：每次 ``./run-docker.sh`` 重新创建容器都需要重新添加环境变量。

**方式二：在创建 QCOS 容器时添加环境变量（推荐）**

进入 ``build-scripts`` 目录下：

.. code-block:: shell

   cd build-scripts

修改 ``docker-compose-dev.yaml``（如果容器后缀不带 dev，就修改 ``docker-compose.yaml``）：

.. code-block:: shell

   vim docker-compose-dev.yaml

找到 ``qcos-dev`` → ``environment`` 项，添加如下环境变量字段：

.. code-block:: yaml

   environment:
     USE_SSL: "true"
     SSL_CERTFILE: /etc/qcos/ssl/ssl.crt
     SSL_KEYFILE: /etc/qcos/ssl/ssl.key
     SSL_CAFILE: /etc/qcos/ssl/cacert.pem

重新创建容器，即可生效：

.. code-block:: shell

   ./run-docker.sh

部署 QCOS
~~~~~~~~~

基于 Docker 容器运行：

.. code-block:: shell

   # 进入脚本目录
   cd /root/projects/WuYueOs/build-scripts

   # 运行 qcos 容器
   ./run-docker.sh

   # 运行 cli 容器
   ./run-docker-cli.sh

   # 运行 webui 容器
   ./run-docker-webui.sh

测试验证
~~~~~~~~

.. code-block:: shell

   # 进入 QCOS 容器
   # docker exec -it qcos bash

   # 验证命令行是否可用
   qcos-cli list-drivers

   # 验证设备列表
   qcos-cli list-devices

   # 验证 Job 是否可正常提交和完成（lq_mq02 设备）
   qcos-cli submit-job --code-type qasm2 --transpiler high_performance_cmss --shots 10 --backend lq_mq02 --transpiler-options '{"target_bits": []}' -f ./samples/qasm/2.0/simple-qasm.qasm

   # 查看 Job 完成的状态
   qcos-cli list-jobs

   # 验证 Job 是否可正常提交和完成（lq_qz01_surface 设备）
   qcos-cli submit-job --code-type qasm2 --transpiler high_performance_cmss --shots 10 --backend lq_qz01_surface -f ./samples/qasm/2.0/simple-qasm.qasm

   # 查看 Job 完成的状态
   qcos-cli list-jobs

   # 查看 Job 结果
   qcos-cli get-job-results d17f4eb3-ce9f-4e9b-aa64-584e10733ab5

**部署完成后环境检查：qcos-diagnose.py**

功能验证通过后，使用 ``bin/qcos-diagnose.py`` 对部署环境执行一次
全面的只读健康检查（不重启服务、不清理文件、不修改数据库）：

.. code-block:: shell

   cd /root/projects/WuYueOs

   # 全量检查：配置、CPU/内存/磁盘、容器、数据库与 Redis 连通性、
   # API 健康、最近 24 小时日志错误统计
   python3 ./bin/qcos-diagnose.py

   # 保存 JSON 报告归档
   python3 ./bin/qcos-diagnose.py --output /var/log/qcos/qcos-diagnose.json

检查结果按“正常 / 信息 / 警告 / 严重”分级并给出处理建议。
退出码为 ``0`` 表示未发现警告或严重问题，``1`` 表示发现至少一个
潜在问题，``2`` 表示参数错误或报告写入失败。存在告警项时应按
建议逐项处置后再投入生产。

**定时巡检**

建议通过 crontab 配置每日定时巡检，巡检报告按日期归档，
便于跟踪环境健康趋势：

.. code-block:: shell

   # 创建巡检报告归档目录
   mkdir -p /var/log/qcos/diagnose

   # 编辑 root 的 crontab
   crontab -e

   # 每日 06:00 执行巡检并归档 JSON 报告（脚本退出码非 0 时写入巡检日志）
   0 6 * * * cd /root/projects/WuYueOs && python3 ./bin/qcos-diagnose.py \
       --output /var/log/qcos/diagnose/$(date +\%Y\%m\%d).json \
       >> /var/log/qcos/diagnose/cron.log 2>&1

巡检报告 JSON 不包含配置值与日志原文，但仍包含主机名、操作系统和
文件路径，应按内部运维资料管理并控制保留时间。

常见问题
~~~~~~~~

排查环境问题前，**先保存现场再处置**：执行
``bin/qcos-backup.py`` 采集当前现网环境（操作系统、配置目录、
服务与容器状态、QCOS/数据库日志、数据库备份等）并生成
``.tar.gz`` 归档，采集过程不会停止或重启 QCOS 服务：

.. code-block:: shell

   cd /root/projects/WuYueOs
   python3 ./bin/qcos-backup.py --output /var/qcos/backup/qcos-site.tar.gz

完成备份后，再结合 ``qcos-diagnose.py`` 的诊断结果定位问题；
提交支持请求时将备份归档与诊断报告一并提供给支持人员，
避免只根据最后一条报错判断根因。两个脚本的详细用法见
:doc:`/user-guide/operations` 的「现场环境备份与诊断」一节。

**1. Docker 重启后 QCOS 服务器连接失败**

确保 IP 地址都能 ping 通。

**2. qcos-cli 命令访问连接失败**

配置正确的 Server IP 地址和 SSL 证书（若开启 SSL 验证）。

上线安全检查清单
------------------

投入生产使用前，按以下清单逐项检查确认：

.. list-table::
   :header-rows: 1
   :widths: 18 52 30

   * - 检查项
     - 检查内容
     - 参考章节
   * - 网络访问白名单
     - QCOS API（``18400``）与 WebUI（``18401``）仅对上层调用方
       IP 地址开放；Prefect（``4200``）、Redis（``6379``）、
       PostgreSQL（``5432``）及监控组件端口未对公网开放
     - 部署前检查、:doc:`network-ports`
   * - 强密码配置
     - ``.env`` 中各类密码均为强密码：
       ``POSTGRES_ADMIN_PASSWORD``、``QCOS_DATABASE_PASSWORD``、
       ``PREFECT_DATABASE_PASSWORD``、``REDIS_PASSWORD``、
       ``GRAFANA_ADMIN_PASSWORD``、``JWT_AUTH_SECRET_KEY``、
       ``PASSWORD_SALT``
     - 配置 .env 文件
   * - 配置 admin 密码
     - ``DEFAULT_ADMIN_PASSWORD`` 已改为强密码；首次登录后已通过 命令行或者/WebUI 修改 admin 密码，
       并为使用者创建普通用户账号
     - 配置 admin 密码
   * - 明文密码加密
     - 设备配置等配置文件中的 token、密码等敏感字段均使用
       ``bin/encrypt-password.py`` 加密存储，无明文残留
     - 配置文件中的加密方法
   * - SSL 证书
     - API 服务已按需启用 HTTPS，证书文件齐全且在有效期内，
       私钥文件权限受控
     - SSL 证书生成和配置、:doc:`security`

相关文档
--------

- :doc:`index` - QCOS 部署手册
- :doc:`build-run-docker` - 编译、安装和运行（推荐，基于 Docker 容器）
- :doc:`build-run-k8s` - 编译、安装和运行（基于 k8s）
- :doc:`build-run-wheel` - 编译、安装和运行（基于 wheel）
- :doc:`config-run-webui` - QCOS WebUI 配置与启动
- :doc:`config-run-metrics` - QCOS 监控配置与启动
- :doc:`security` - 安全说明
- :doc:`network-ports` - 网络端口说明
