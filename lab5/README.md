# 实验五 · 外卖点餐与配送系统

本目录在前序项目的基础上增加了 FastAPI 服务和 Docker 离线构建配置。实验五源码位于 [code/](code/)，仓库根目录的 [原项目](../code/) 保留前序版本。公共 API 遵循 `common-v1`，项目标识为 `food`。

**本地评测记录**　加入购物车接口前的版本（`b879d8a`）在 Docker 镜像模式下通过 SET、P0～P5，公开样例为 6/6。手动删除并重建容器后，原数据卷中的初始化状态、两个账号的编号、菜品价格和删除结果均保持一致。购物车扩展需要单独验证。

## 1. 选择运行方式

以下命令适用于 WSL Bash。先从仓库根目录进入实验五的构建目录，后续命令在同一个终端执行。

```bash
cd lab5/code
export COURSE_BOOTSTRAP_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
```

初始化令牌只用于空库首次创建管理员。不要将令牌、账号密码或本地数据库提交到 Git。选择下方任一方式启动服务。

### 方式 A · 本地 Python

使用 Python 3.12 创建独立环境。首次安装需要联网。

```bash
python3.12 -m venv "$HOME/.venvs/food-lab5"
source "$HOME/.venvs/food-lab5/bin/activate"
python -m pip install -r requirements.txt
export LAB5_DB="$PWD/lab5-test.sqlite3"
python -m app.main
```

打开 [本地接口文档](http://127.0.0.1:8080/docs) 或 [就绪检查](http://127.0.0.1:8080/v1/ready)。按 Ctrl+C 停止服务。虚拟环境建在 WSL 用户目录，避免与 Windows 的虚拟环境混用。

### 方式 B · Docker

#### 联网准备基础镜像和依赖

Git 忽略了 `wheels/`。新克隆的仓库需要先下载离线包。使用目标平台的 Python 容器下载依赖，避免混入 Windows 平台的二进制包。

```bash
docker pull --platform linux/amd64 python:3.12-slim
mkdir -p wheels
docker run --rm --platform linux/amd64 \
  --user "$(id -u):$(id -g)" \
  -v "$PWD:/src" -w /src python:3.12-slim \
  python -m pip download --only-binary=:all: --no-cache-dir \
  -r requirements.txt -d wheels
```

[requirements.txt](code/requirements.txt) 固定了 FastAPI、Pydantic 和 Uvicorn 的版本。间接依赖由 pip 解析，重新下载时版本可能变化。需要复现已评测的依赖组合时，保留当次提交包中的完整 `wheels/`。

#### 离线构建并启动

```bash
docker build --platform linux/amd64 --network=none --pull=false --no-cache -t lab5:local .
docker volume create lab5-data
docker run -d --name lab5-server \
  -p 127.0.0.1:18080:8080 \
  -e COURSE_BOOTSTRAP_TOKEN \
  -v lab5-data:/data lab5:local
docker logs lab5-server
curl -i http://127.0.0.1:18080/v1/ready
```

容器运行 [Dockerfile](code/Dockerfile) 的默认命令 `python -m app.main`，监听 `0.0.0.0:8080`。宿主机访问 [容器接口文档](http://127.0.0.1:18080/docs) 时使用 **18080**。SQLite 文件保存在 `/data/food.sqlite3`，与方式 A 的本地数据库相互独立。

同名数据卷已存在时，Docker 会复用原数据。需要空库时，在创建卷和挂载卷两处使用同一个新卷名。若 `lab5-server` 已存在，可用 `docker start lab5-server` 启动已停止的容器。

## 2. 初始化与接口调用

1. 调用 `GET /v1/ready`。新库应返回 HTTP 200 和 `initialized: false`。已初始化的库可以直接登录。
2. 在 Swagger UI 的 **Authorize** 中填写初始化令牌本身。WSL 可用 `printf '%s' "$COURSE_BOOTSTRAP_TOKEN" | clip.exe` 复制令牌。向 `POST /v1/bootstrap` 提交测试用户名和密码，成功后返回 201。
3. 用同一账号调用 `POST /v1/auth/login`。在 **Authorize** 中清除初始化令牌，改用响应中的 `accessToken`。调用 `GET /v1/me` 核对身份。
4. 管理员向 `POST /v1/item` 提交 `{"value":990}`，保存返回的 `id`。用该编号查询、修改或删除菜品。截图前遮蔽密码和令牌。

| 方法与路径 | 功能 | 权限 |
|---|---|---|
| `GET /v1/ready` | 查询就绪及初始化状态 | 匿名 |
| `POST /v1/bootstrap` | 创建初始管理员 | 空库及初始化令牌 |
| `POST /v1/accounts` | 注册顾客 | 已初始化，匿名 |
| `POST /v1/auth/login` | 获取独立登录令牌 | 用户名和密码 |
| `GET /v1/me`、`POST /v1/auth/logout` | 查询身份、退出当前会话 | 已登录 |
| `GET /v1/accounts`、`PUT /v1/accounts/{accountId}/access` | 读取账号列表、更新角色与状态 | 管理员 |
| `GET /v1/item`、`GET /v1/item?id=…` | 查询列表、查询详情 | 管理员或顾客 |
| `POST /v1/item`、`PATCH /v1/item?id=…`、`DELETE /v1/item?id=…` | 新增、改价、删除 | 管理员 |

### 扩展业务动作 · 顾客将菜品加入购物车

在 Swagger UI 中以顾客身份登录，调用 `GET /v1/item` 获取菜品编号。以下示例中的 `I7` 和 `C1` 需要换成当前服务返回的实际编号。

| 操作 | 方法与路径 | 请求正文 | 预期结果 |
|---|---|---|---|
| 获取购物车 | `POST /v1/carts` | `{"itemId":"I7"}` | 200，返回该店铺的 `cartId`，不改变数量 |
| 加入一份 | `POST /v1/carts/C1/items` | `{"itemId":"I7","quantity":1}` | 200，返回菜品编号和累计数量 |
| 查询购物车 | `GET /v1/carts/C1` | 无 | 200，返回 `cartId` 和 `items` |

同一顾客和店铺复用同一购物车。使用一条新建且库存为 100 的菜品，先加入 1 份，再加入 2 份，预期累计 3 份。继续加入 98 份应返回 409 `INSUFFICIENT_STOCK`，重新查询应仍为 3 份。管理员及其他顾客无权操作该购物车。加入购物车时不预扣库存。

## 3. 源码导航

| 路径 | 功能 |
|---|---|
| [app/main.py](code/app/main.py) | 初始化数据库，注册路由，启动 HTTP 服务 |
| [app/api/](code/app/api/) | 账号和菜品接口、认证、集中权限管理、校验、错误响应及 OpenAPI 文档 |
| [identity.py](code/app/identity.py) | 复用密码存储与验证逻辑 |
| [catalog.py](code/app/catalog.py) | 复用菜品写入、分类校验和操作日志 |
| [schema.sql](code/app/schema.sql) | 账号扩展、初始化标记、会话撤销触发器、逻辑删除及查询视图 |
| [ui/data.py](code/app/ui/data.py)、[promotions.py](code/app/promotions.py) | 过滤已逻辑删除的菜品 |

公共接口开放 `admin` 与 `customer`，底层保留商家和配送员角色。菜品单价 `value` 对应 `menu_items.price_cents`，单位为分，允许 0～1000000 的整数金额。新增时自动补齐默认店铺、名称、分类和库存。查询覆盖各店铺未删除的菜品。

## 4. 数据持久化与公开评测

手动验证时，先记录账号编号、改价后保留的菜品编号和已删除的菜品编号。以下命令会停止并删除本次实验容器，保留命名卷。确认挂载的是预期数据卷后再执行删除。

```bash
docker inspect lab5-server --format '{{.Id}} {{range .Mounts}}{{.Name}} -> {{.Destination}}{{end}}'
docker stop lab5-server
docker rm lab5-server
docker volume ls
```

重新执行方式 B 中的 `docker run -d` 命令，复用原卷和初始化令牌。确认容器编号改变，`initialized` 仍为 `true`。重复初始化应返回 409。使用原凭据重新登录，核对账号编号、菜品价格和已删除记录的 404 响应。

课程评测器单独提供。进入解压后的 `lab5-offline-judge/` 目录，使用 Python 3.11 或更高版本执行以下命令。评测器为镜像创建独立容器和空卷，P5 自动重建容器并从原卷读回数据。

```bash
python3 lab5.py --image lab5:local \
  --report lab5-docker-report.html \
  --json lab5-docker-report.json
```

## 5. 课程提交包

将报告 PDF 与 `code/` 放在 ZIP 根目录。`code/` 内保留 Dockerfile、.dockerignore、requirements.txt、完整的 wheels/ 和 app/。排除虚拟环境、缓存、数据库和凭据。Git 忽略的离线包需要单独加入 ZIP，仅使用仓库归档会遗漏这些文件。
