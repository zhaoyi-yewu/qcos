部署手册
============================

本章节介绍在 Windows 环境下通过 WSL2 安装操作系统、配置基础环境，并完成 QCOS 的容器化部署。

.. contents:: 目录
   :local:
   :depth: 3

Windows 环境配置（基于 WSL 环境）
---------------------------------

安装 WSL2 环境
~~~~~~~~~~~~~~

前提条件
^^^^^^^^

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
^^^^^^^^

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
~~~~~~~~~~~~~~~~~~

微软应用商店安装（推荐）
^^^^^^^^^^^^^^^^^^^^^^^^

在微软商店中搜索 ``openEuler``，选择 openEuler 24.03 版本，点击安装。

命令行安装
^^^^^^^^^^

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
^^^^^^^^^^^^^^^^^^^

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
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

- Windows 系统目录在 WSL 中自动映射到 ``/mnt`` 目录，如 C 盘映射到 ``/mnt/c``，D 盘映射到 ``/mnt/d``，可以在 WSL 中直接访问。
- WSL 文件系统目录在 Windows 中的位置：``\\wsl.localhost\openEuler-24.03``。

WSL 设置默认用户
^^^^^^^^^^^^^^^^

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
~~~~~~~~~~~~

系统优化与工具安装
^^^^^^^^^^^^^^^^^^

**步骤 1：更新系统软件包**

.. code-block:: shell

   sudo dnf update -y
   sudo dnf upgrade -y

**步骤 2：配置中国镜像源加速**

.. code-block:: shell

   # 备份原有源配置
   sudo cp /etc/yum.repos.d/openEuler.repo /etc/yum.repos.d/openEuler.repo.bak

   # 配置清华镜像源
   sudo sed -i \
       -e 's|^metalink=|#metalink=|g' \
       -e 's|^#baseurl=http://mirror.openEuler.org|baseurl=https://mirrors.bfsu.edu.cn/openEuler|g' \
       /etc/yum.repos.d/openEuler.repo

   # 更新缓存
   sudo dnf makecache

**步骤 3：安装部署配套工具**

.. code-block:: shell

   sudo dnf install -y git python3 python3-pip vim wget curl dnf-utils dnf-plugins-core
   sudo dnf install -y device-mapper-persistent-data lvm2 rsync

**步骤 4：安装和配置 Docker**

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

   # 将当前用户加入 docker 组（避免每次 sudo）
   sudo usermod -aG docker $USER

   # 重新登录生效后验证 Docker 版本
   docker --version

   # 下载 Docker Compose 二进制文件
   sudo curl -L "https://github.com/docker/compose/releases/download/v2.40.3/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose

   # 赋予执行权限
   sudo chmod +x /usr/local/bin/docker-compose

   # 创建符号链接
   sudo ln -s /usr/local/bin/docker-compose /usr/bin/docker-compose

   # 验证安装
   docker-compose --version

   # 避免频繁使用 sudo
   sudo groupadd docker
   sudo usermod -aG docker $USER

   # 重新登录生效
   newgrp docker

   # 验证非特权用户操作
   docker ps

Q&A（WSL 相关）
^^^^^^^^^^^^^^^

**1. wsl --install 出现 HCS_E_HYPERV_NOT_INSTALLED 错误**

在管理员窗口中执行以下命令，然后重启：

.. code-block:: shell

   bcdedit /set hypervisorlaunchtype auto

**2. wsl --install 出现 InstallDistro/WININET_E_TIMEOUT 错误**

网络问题，使用 GitHub 代理或检查网络连接。

**3. 安装 OpenEuler 时出现证书错误**

确保证书安装到了"受信任的人"存储中，或重新安装证书。

Ubuntu 环境配置
---------------

配置基础环境
~~~~~~~~~~~~

系统优化与工具安装
^^^^^^^^^^^^^^^^^^

**步骤 1：配置 Docker 软件源**

.. code-block:: shell

   sudo apt install -y ca-certificates curl gnupg lsb-release

   # 导入 Docker GPG 密钥
   sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg

   # 写入 Docker APT 源
   echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

**步骤 2：安装基础工具**

.. code-block:: shell

   sudo apt install -y git python3 python3-pip vim wget curl apt-utils apt-transport-https thin-provisioning-tools lvm2 rsync telnet

**步骤 3：安装和配置 Docker**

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

   # 将当前用户加入 docker 组
   sudo groupadd -f docker
   sudo usermod -aG docker $USER

   # 下载 Docker Compose 二进制文件
   sudo curl -L "https://github.com/docker/compose/releases/download/v2.40.3/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose

   # 赋予执行权限
   sudo chmod +x /usr/local/bin/docker-compose

   # 创建符号链接
   sudo ln -sf /usr/local/bin/docker-compose /usr/bin/docker-compose

   # 验证安装
   docker --version
   docker-compose --version
   docker ps

QCOS 部署
---------

准备 QCOS 相关镜像
~~~~~~~~~~~~~~~~~~

1. 准备下列容器镜像文件，并放入目录 ``/apps/images``：

**QCOS 镜像（必须）**

.. code-block:: text

   qcos-amd64-1.7.0.tar.xz
   qcos-cli-amd64-1.7.0.tar.xz

**QCOS 中间件（必须）**

.. code-block:: text

   postgres-amd64-18.tar.xz
   redis-amd64-7.2.7.tar.xz
   prefect-amd64-3.7.8-python3.13.tar.xz

**监控告警相关（可选）**

.. code-block:: text

   prometheus-amd64-v2.51.0.tar.xz
   alertmanager-amd64-v0.27.0.tar.xz
   grafana-amd64-10.4.0.tar.xz

2. 加载容器镜像：

.. code-block:: shell

   docker load -i /apps/images/postgres-amd64-18.tar.xz
   docker load -i /apps/images/redis-amd64-7.2.7.tar.xz
   docker load -i /apps/images/prefect-amd64-3.7.8-python3.13.tar.xz
   docker load -i /apps/images/qcos-amd64-1.7.0.tar.xz
   docker load -i /apps/images/qcos-cli-amd64-1.7.0.tar.xz

3. 下列镜像可以从网络上下载（可选）：

.. code-block:: shell

   docker pull swr.cn-north-4.myhuaweicloud.com/ddn-k8s/docker.io/prefecthq/prefect:3.7.8-python3.13
   docker tag swr.cn-north-4.myhuaweicloud.com/ddn-k8s/docker.io/prefecthq/prefect:3.7.8-python3.13 prefecthq/prefect:3.7.8-python3.13

   docker pull m.daocloud.io/docker.io/redis:7.2.7
   docker tag m.daocloud.io/docker.io/redis:7.2.7 docker.io/redis:7.2.7

准备部署工具
~~~~~~~~~~~~

以下两种方式，开发模式或者生产模式，选一种：

- **开发模式**：qcos-dev/qcos-dev-cli 中的 QCOS 代码，会使用宿主机上复制的代码，能够在线修改代码，及时修复问题
- **生产模式**：qcos/qcos-cli 中的 QCOS 代码已经集成在容器镜像内部，如果要线上改代码，需要重新制作镜像和替换

开发模式 (DEV)
^^^^^^^^^^^^^^

.. note::

   需使用 qcos-dev、qcos-dev-cli 镜像。

1. 把源代码整个目录打包压缩：

.. code-block:: shell

   tar czvf qcos-1.7.0.tar.gz ./WuYueOs

2. 把文件 ``qcos-1.7.0.tar.gz`` 复制到目标宿主机 ``/root/projects`` 下并解压：

.. code-block:: shell

   mkdir -p /root/projects
   cd /root/projects
   tar xzvf ./qcos-1.7.0.tar.gz

.. warning::

   都在 Linux 下操作，如果在 Windows 操作，文件属性会被修改。

生产模式 (PRODUCTION)
^^^^^^^^^^^^^^^^^^^^^

.. note::

   需使用 qcos、qcos-cli 镜像。

1. 把部署工具目录打包压缩：

.. code-block:: shell

   tar czvf qcos-1.7.0.tar.gz ./WuYueOs/build-scripts

2. 把文件 ``qcos-1.7.0.tar.gz`` 复制到目标宿主机 ``/root/projects`` 下并解压：

.. code-block:: shell

   mkdir -p /root/projects
   cd /root/projects
   tar xzvf ./qcos-1.7.0.tar.gz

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

完整配置示例：

.. code-block:: toml

   # QCOS configures
   [DEFAULT]
   # Global debug switch; when enabled, lowers global log level to DEBUG
   DEBUG = false

   # [GLOBAL CONFIG] authentication mode: "no" (default), "jwt", "virtual_instance"
   AUTH_MODE = "no"

   # [GLOBAL CONFIG] max jobs (all status), -1: unlimited
   MAX_JOBS = -1

   # [GLOBAL CONFIG] max queued+running jobs, -1: unlimited
   MAX_QUEUED_JOBS = -1

   # [JOB SCAN] job scan interval in minutes (default: 60)
   JOB_SCAN_INTERVAL = 60

   # job expiration days, jobs older than this will be auto-deleted, -1: never expire
   JOB_EXPIRE_DAYS = -1

   # completed flow-run expiration days, -1: never expire
   FLOW_EXPIRE_DAYS = 1

   # periodic garbage collection interval in days, -1: disabled
   GC_INTERVAL = 1

   [TRANSPILER]
   # Transpiler debug switch; enables PERF level logs when enabled
   DEBUG = false

   [API_SERVER]
   # API workers
   API_WORKERS = 8

   # API server listen ip.
   # listen on all IPv4+IPv6 address (Default): API_SERVER_LISTEN_IP = ""
   # listen on all IPV4 address: API_SERVER_LISTEN_IP = "0.0.0.0"
   # listen on all IPv6 address: API_SERVER_LISTEN_IP = "::"
   API_SERVER_LISTEN_IP = ""

   # API server listen port
   API_SERVER_LISTEN_PORT = 18400

   [SCHEDULER]
   # enable auto scheduling
   ENABLE_AUTO_SCHEDULE = true

   # enabled filter class names; empty list uses all DEFAULT_FILTERS
   ENABLED_FILTERS = [
       "CodeTypeFilter",
       "DeviceStatusFilter",
       "TechTypeFilter",
       "QubitCountFilter",
       "QueueLimitFilter",
       "GateFidelityFilter",
   ]

   # enabled weigher class names; empty list uses all DEFAULT_WEIGHERS
   ENABLED_WEIGHERS = [
       "DeviceLoadWeigher",
       "AvgExecTimeWeigher",
   ]

   [USERS]
   # max jobs (per user, all status), -1: unlimited
   MAX_JOBS = -1

   # password expiry days, 0: never expired
   PASSWORD_EXPIRY_DAYS = 90

   # max login attempts before lockout
   MAX_LOGIN_ATTEMPTS = 5

   # max login logs per user
   MAX_LOGIN_LOGS = 10000

   # lockout duration in minutes after reaching max login attempts
   LOCKOUT_DURATION_MINUTES = 30

   # access control model file
   ACCESS_CONTROL_MODEL_FILE = "/etc/qcos/roles/casbin_model.conf"

   # access control policy file
   ACCESS_CONTROL_POLICY_FILE = "/etc/qcos/roles/policy.conf"

   # default admin user password (hashed with PASSWORD_SALT)
   DEFAULT_ADMIN_PASSWORD = "{改为管理员默认密码}"

   # jwt secret key for authentication
   JWT_AUTH_SECRET_KEY = "{改为JWT认证密钥}"

   # jwt auth algorithm
   JWT_AUTH_ALGORITHM = "HS256"

   # jwt access token expire minutes
   ACCESS_TOKEN_EXPIRE_MINUTES = 30

   # jwt refresh token expire days
   REFRESH_TOKEN_EXPIRE_DAYS = 7

   [VIRT]
   # salt for password/encryption
   PASSWORD_SALT = "{改为VIRT密码盐}"

   [DATABASE]
   # QCOS database connection URL (sqlite or postgresql)
   # postgresql: "postgresql+pg8000://qcos:${password}@127.0.0.1:5432/qcos"
   # sqlite: "sqlite:////var/qcos/db/qcos.db?timeout=30&journal_mode=WAL"
   QCOS_DATABASE_CONNECTION_URL = "postgresql+pg8000://qcos:{QCOS数据库强密码}@127.0.0.1:5432/qcos"

   [REDIS]
   # redis server ip
   REDIS_SERVER_IP = "127.0.0.1"

   # redis server port
   REDIS_SERVER_PORT = 6379

   [PREFECT]
   PREFECT_API_URL = "http://{外部能访问的本地IP地址}:4200/api"

   # pgsql: "postgresql+asyncpg://prefect:${password}@127.0.0.1:5432/qcos"
   # sqlite: "sqlite+aiosqlite:////var/qcos/db/prefect.db?timeout=30&journal_mode=WAL"
   PREFECT_SERVER_DATABASE_CONNECTION_URL = "postgresql+asyncpg://prefect:{PREFECT数据库强密码}@127.0.0.1:5432/prefect"

   PREFECT_WORKER_QUERY_SECONDS = 2
   PREFECT_WORKER_PREFETCH_SECONDS = 2
   PREFECT_WORKER_HEARTBEAT_SECONDS = 30
   PREFECT_LOCAL_STORAGE_PATH = "/var/qcos/storage"
   PREFECT_LOGGING_LEVEL = "INFO"

   [METRICS_SERVER]
   # metrics server listen ip.
   # listen on all IPv4+IPv6 address (Default): METRICS_SERVER_LISTEN_IP = ""
   # listen on all IPV4 address: METRICS_SERVER_LISTEN_IP = "0.0.0.0"
   # listen on all IPv6 address: METRICS_SERVER_LISTEN_IP = "::"
   METRICS_SERVER_LISTEN_IP = ""

   # API server listen port
   METRICS_SERVER_LISTEN_PORT = 19400

   [LOG]
   # api log file
   API_LOG_FILE = "/var/log/qcos/qcos-api.log"

   # log format
   LOG_FORMAT = "%(asctime)s | %(levelname)s | %(module)s:%(lineno)s %(message)s"

   # log rotate, max_size (MB). default: 10MB
   LOG_ROTATE_MAX_SIZE_MB = 10

   # log rotate, backup count. default: 10
   LOG_ROTATE_BACKUP_COUNT = 10

   # log rotate, compression. default: true
   LOG_ROTATE_COMPRESSION = true

   [SSL]
   # Enable HTTPS for API server
   USE_SSL = true

   # SSL CERT_FILE, e.g. CERT_FILE = "/etc/qcos/ssl/ssl.crt"
   CERT_FILE = "/etc/qcos/ssl/ssl.crt"

   # SSL KEY_FILE, e.g. KEY_FILE = "/etc/qcos/ssl/ssl.key"
   KEY_FILE = "/etc/qcos/ssl/ssl.key"

   [DEVICES]
   # DEVICE_LIST example:
   # DEVICE_LIST = ["dummy", "hanyuan1", "wy_hanyuan1", "wy_hanyuan1_sim",
   #   "tiangong100", "tiangong550_v2", "tiangong1000_v2", "spinq_rpc",
   #   "spinq_gemini", "spinq_triangulum", "uqc_matrix2", "qiskit_aer_sim",
   #   "qiskit_qasm_sim", "qutip_sim", "ciqtek_ion_1", "quafu",
   #   "hanyuan1_pulse", "lq_qz01_surface", "lq_mq02"]
   DEVICE_LIST = ["dummy", "qutip_sim", "lq_mq02", "lq_qz01_surface"]

配置设备配置文件
^^^^^^^^^^^^^^^^

设备配置文件必须位于 ``/etc/qcos/conf.d/`` 下，文件名需要和 ``qcos.toml`` 中 ``DEVICE_LIST`` 列出的设备名一致。
文件中 section 必须对应相关设备名。

以 ``lq_mq02`` 设备为例，创建 ``/etc/qcos/conf.d/lq_mq02.toml``：

.. code-block:: shell

   mkdir -p /etc/qcos/conf.d/
   vim /etc/qcos/conf.d/lq_mq02.toml

.. code-block:: toml

   [lq_mq02]
   alias_name = "逻辑比特 MQ02 超导驱动"
   driver = "DriverLqMQ02"
   description = "逻辑比特 MQ02 超导驱动"

   # [Optional] enable or disable the device
   # enable = true

   # [Optional] debug
   debug = false

   # [Optional] device log file path
   device_log_file = "/var/log/qcos/device_lq_mq02.log"

   # [Optional] device manager log file path
   # mgr_log_file = "/var/log/qcos/device_mgr_lq_mq02.log"

   # [Optional] log format string
   # log_format = "%(asctime)s | %(levelname)s | %(module)s:%(lineno)s %(message)s"

   # [Optional] log rotate, max_size (MB). default: 10MB
   # log_rotate_max_size_mb = 10

   # [Optional] log rotate, backup count. default: 10
   # log_rotate_backup_count = 10

   # [Optional] log rotate, compression. default: true
   # log_rotate_compression = true

   # [Optional] max queued jobs, -1 means unlimited
   max_queued_jobs = -1

   # [Optional] max job wait time, default value is 604800 seconds (7 days)
   max_job_wait_time = 604800

   # [Optional] job query interval, default value is 5 seconds
   job_query_interval = 5

   chip_name = "MQ02"
   token = "{LQ_MQ02 token, 需用bin/encrypt-password.py进行加密}"
   url = "https://cloud.logicalqubit.com"

   [lq_mq02.device_monitor]
   # [Optional] enable device monitor
   enable_device_monitor = true

   # [Optional] device monitor log file path
   monitor_log_file = "/var/log/qcos/device_monitor_lq_mq02.log"

   # [Optional] monitor polling interval (secs)
   polling_interval = 60

   [lq_mq02.transpiler.qpu_configs]
   qubits = 24

   coupler_map.CZ0_1 = ["Q0", "Q1"]
   coupler_map.CZ1_2 = ["Q1", "Q2"]
   coupler_map.CZ2_3 = ["Q2", "Q3"]
   coupler_map.CZ3_4 = ["Q3", "Q4"]
   coupler_map.CZ4_5 = ["Q4", "Q5"]
   coupler_map.CZ5_6 = ["Q5", "Q6"]
   coupler_map.CZ6_7 = ["Q6", "Q7"]
   coupler_map.CZ7_8 = ["Q7", "Q8"]
   coupler_map.CZ8_9 = ["Q8", "Q9"]
   coupler_map.CZ9_10 = ["Q9", "Q10"]
   coupler_map.CZ10_11 = ["Q10", "Q11"]
   coupler_map.CZ11_12 = ["Q11", "Q12"]
   coupler_map.CZ12_13 = ["Q12", "Q13"]
   coupler_map.CZ13_14 = ["Q13", "Q14"]
   coupler_map.CZ14_15 = ["Q14", "Q15"]
   coupler_map.CZ15_16 = ["Q15", "Q16"]
   coupler_map.CZ16_17 = ["Q16", "Q17"]
   coupler_map.CZ17_18 = ["Q17", "Q18"]
   coupler_map.CZ18_19 = ["Q18", "Q19"]
   coupler_map.CZ19_20 = ["Q19", "Q20"]
   coupler_map.CZ20_21 = ["Q20", "Q21"]
   coupler_map.CZ21_22 = ["Q21", "Q22"]
   coupler_map.CZ22_23 = ["Q22", "Q23"]

   readout_error.Q0 = 0.025
   readout_error.Q1 = 0.021
   readout_error.Q2 = 0.025
   readout_error.Q3 = 0.014
   readout_error.Q4 = 0.0155
   readout_error.Q5 = 0.0085
   readout_error.Q6 = 0.0125
   readout_error.Q7 = 0.017
   readout_error.Q8 = 0.015
   readout_error.Q9 = 0.014
   readout_error.Q10 = 0.0205
   readout_error.Q11 = 0.0075
   readout_error.Q12 = 0.016
   readout_error.Q13 = 0.021
   readout_error.Q14 = 0.0155
   readout_error.Q15 = 0.0195
   readout_error.Q16 = 0.0455
   readout_error.Q17 = 0.0085
   readout_error.Q18 = 0.011
   readout_error.Q19 = 0.0075
   readout_error.Q20 = 0.006
   readout_error.Q21 = 0.0145
   readout_error.Q22 = 0.026
   readout_error.Q23 = 0.028

   coupler_error.CZ0_1 = 0.0065
   coupler_error.CZ1_2 = 0.0109
   coupler_error.CZ2_3 = 0.005
   coupler_error.CZ3_4 = 0.0034
   coupler_error.CZ4_5 = 0.0063
   coupler_error.CZ5_6 = 0.0024
   coupler_error.CZ6_7 = 0.0047
   coupler_error.CZ7_8 = 0.0042
   coupler_error.CZ8_9 = 0.0039
   coupler_error.CZ9_10 = 0.0031
   coupler_error.CZ10_11 = 0.0023
   coupler_error.CZ11_12 = 0.0021
   coupler_error.CZ12_13 = 0.0044
   coupler_error.CZ13_14 = 0.0025
   coupler_error.CZ14_15 = 0.0016
   coupler_error.CZ15_16 = 0.0031
   coupler_error.CZ16_17 = 0.0043
   coupler_error.CZ17_18 = 0.0094
   coupler_error.CZ18_19 = 0.0052
   coupler_error.CZ19_20 = 0.0026
   coupler_error.CZ20_21 = 0.0057
   coupler_error.CZ21_22 = 0.0028
   coupler_error.CZ22_23 = 0.0048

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

常见问题
~~~~~~~~

**1. Docker 重启后 QCOS 服务器连接失败**

确保 IP 地址都能 ping 通。

**2. qcos-cli 命令访问连接失败**

配置正确的 Server IP 地址和 SSL 证书（若开启 SSL 验证）。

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