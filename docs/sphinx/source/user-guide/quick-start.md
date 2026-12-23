# 快速开始

本文介绍如何基于 DockerHub 预置容器镜像快速部署 QCOS 与 WebUI 管理界面，
无需本地编译源码。完整部署选项请参考
{doc}`/user-guide/deploy-guide/index`。

## 前提条件

- 操作系统：官方已适配 BCLinux 21.10U4、OpenEuler 24.03 (LTS)
- 已安装 docker 与 docker-compose，并且当前用户具备 root 权限
  （部署脚本需要创建 `/etc/qcos`、`/var/qcos` 等系统目录）

## 1. 获取部署脚本

部署脚本与配置模板位于代码仓库的 `build-scripts` 与 `etc` 目录，
克隆仓库即可使用：

```shell
git clone https://gitee.com/WUYUEQbit/qcos.git
cd qcos/build-scripts
```

## 2. 配置环境变量

复制环境变量模板并编辑：

```shell
cp env.template .env
vim .env
```

必须配置的密码类变量（未配置时启动脚本会报错退出）：

| 变量 | 说明 |
|:-----|:-----|
| `REDIS_PASSWORD` | Redis 访问密码 |
| `DEFAULT_ADMIN_PASSWORD` | 初始 admin 用户密码（JWT 认证模式使用） |
| `JWT_AUTH_SECRET_KEY` | JWT 令牌签名密钥 |
| `PASSWORD_SALT` | 用户密码哈希盐值 |
| `POSTGRES_ADMIN_PASSWORD` | PostgreSQL 管理员密码（`DB_BACKEND=postgres` 时必填） |
| `QCOS_DATABASE_PASSWORD` | QCOS 数据库用户密码（同上） |
| `PREFECT_DATABASE_PASSWORD` | Prefect 数据库用户密码（同上） |

为直接使用 DockerHub 上的预置镜像（跳过本地编译），将镜像仓库前缀
设置为 `qcos/`：

```shell
# .env
QCOS_REGISTRY=
# 镜像标签，默认为 2.0.0；也可设置为 DockerHub 上可用的其他标签（如 latest）
QCOS_IMAGE_VERSION=2.0.0
```

## 3. 拉取容器镜像

QCOS 镜像发布于 DockerHub（[qcos/qcos](https://hub.docker.com/r/qcos/qcos)、
[qcos/qcos-webui](https://hub.docker.com/r/qcos/qcos-webui)），
可提前手动拉取：

```shell
docker pull qcos/qcos:2.0.0
docker pull qcos/qcos-webui:2.0.0

docker tag qcos/qcos:2.0.0 qcos:2.0.0
docker tag qcos/qcos-webui:2.0.0 qcos-webui:2.0.0

如果无法拉取, 可以尝试:

docker pull crpi-2hkdvi0zstg2levp.cn-hangzhou.personal.cr.aliyuncs.com/qcos/qcos:2.0.0
docker pull crpi-2hkdvi0zstg2levp.cn-hangzhou.personal.cr.aliyuncs.com/qcos/qcos-webui:2.0.0

docker tag crpi-2hkdvi0zstg2levp.cn-hangzhou.personal.cr.aliyuncs.com/qcos/qcos:2.0.0 qcos:2.0.0
docker tag crpi-2hkdvi0zstg2levp.cn-hangzhou.personal.cr.aliyuncs.com/qcos/qcos-webui:2.0.0 qcos-webui:2.0.0
```

也可以跳过手动拉取：后文 `docker-compose up` 时会自动拉取 `.env`
指定标签的 QCOS 镜像，以及 PostgreSQL（`pgvector/pgvector`）、
Redis（`redis`）、Prefect（`prefecthq/prefect`）等依赖镜像。

## 4. 启动 QCOS

```shell
./run-docker.sh
```

脚本自动完成以下工作：

1. 创建 `/etc/qcos`、`/var/qcos`、`/var/log/qcos` 等目录并部署
   logrotate 配置；
1. 启动 PostgreSQL 容器并初始化 `prefect`、`qcos` 数据库用户与
   pgvector 扩展；
1. 启动 Redis、prefect-server 与 qcos 容器（均为 host 网络模式）。

QCOS API 默认监听 `18400` 端口。启动完成后可验证：

```shell
curl http://127.0.0.1:18400/version
```

> 全局配置文件 `/etc/qcos/qcos.toml` 不存在时容器会自动创建默认配置；
> 设备配置位于 `/etc/qcos/conf.d/` 下，默认即可使用 dummy 模拟器设备体验。
> 详见 {doc}`/user-guide/deploy-guide/build-run-docker`。

## 5. 启动 WebUI

WebUI 采用配置文件驱动的方式管理 QCOS API endpoint。先创建最小可用配置
（`/etc/qcos/qcos-webui.toml`）：

```toml
[DEFAULT]
DEBUG = false
LISTEN_IP   = "0.0.0.0"
LISTEN_PORT = 18401
DEFAULT_ENDPOINT = "local"

QCOS_API_ENDPOINTS = [
  { name = "local", alias = "本地环境", url = "http://127.0.0.1:18400" }
]
```

然后启动 WebUI 容器：

```shell
./run-docker-webui.sh
```

WebUI 默认监听 `18401` 端口，通过浏览器访问
`http://{部署机IP}:18401/`。

登录方式与 `QCOS_AUTH_MODE` 认证模式相关：

- `no`（默认）：免认证模式，登录页自动预填 `anonymous`，
  点击「直接登录」进入；
- `jwt`：使用用户名 `admin` 与 `.env` 中 `DEFAULT_ADMIN_PASSWORD`
  配置的密码登录。

## 6. WebUI 界面预览

**登录界面**

:::{figure} /\_static/user-guide/webui/login.png
:alt: 登录界面

登录界面
:::

**首页 · 量子算力资源**

:::{figure} /\_static/user-guide/webui/quantum-device-overview.png
:alt: 量子算力资源

量子算力资源
:::

**作业列表**

:::{figure} /\_static/user-guide/webui/job-list.png
:alt: 作业列表

作业列表
:::

**作业提交**

:::{figure} /\_static/user-guide/webui/job-submit.png
:alt: 作业提交

作业提交
:::

**监控中心**

:::{figure} /\_static/user-guide/webui/monitor-center.png
:alt: 监控中心

监控中心
:::

**量子 AI 智能体**

:::{figure} /\_static/user-guide/webui/ai-agent.png
:alt: 量子 AI 智能体

量子 AI 智能体
:::

## 下一步

- {doc}`/user-guide/deploy-guide/index`：K8s 部署、wheel 部署、
  监控告警与 HTTPS 等完整部署选项
- {doc}`/user-guide/webui/index`：WebUI 各功能页面的详细使用手册
- {doc}`/user-guide/cli/index`：qcos-cli 命令行工具手册
