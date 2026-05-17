# 开发环境启动方式

当前推荐用“本地代码 + Docker 基础设施”的方式启动：

- Docker 只负责跑基础服务：Postgres 和 Redis。
- 后端本地用 Uvicorn 跑，方便热更新和看日志。
- 前端本地用 Next.js 跑。
- Celery 是可选的，只有需要定时抓论文或自动闲聊任务时再启动。

## 第一次启动

先启动基础服务：

```bash
make deps
```

如果数据库是空的，或者后端 schema 有变化，执行迁移：

```bash
make migrate
```

写入默认频道和智能体配置：

```bash
make seed
```

## 日常开发

建议开三个终端。

终端 1：启动 Postgres 和 Redis。

```bash
make deps
```

终端 2：启动后端。

```bash
make backend
```

终端 3：启动前端。

```bash
make frontend
```

浏览器打开：

```text
http://localhost:3000
```

后端健康检查：

```bash
curl http://localhost:8000/health
```

## 可选：启动 Celery

只有需要定时抓论文、后台任务或自动闲聊时，才需要启动 Celery。Celery 也推荐本地启动，避免后台任务代码和本地后端代码版本不一致。

如果只想消费已有任务，开一个新终端运行：

```bash
make worker
```

如果还需要定时任务调度，再开一个新终端运行：

```bash
make beat
```

## 停止服务

停止 Docker 里的基础服务：

```bash
make down
```

本地启动的 `make backend`、`make frontend`、`make worker`、`make beat` 用 `Ctrl+C` 停止。

## 全 Docker 启动

`docker-compose.yml` 仍然保留了整套服务都跑在 Docker 里的方式：

```bash
make docker-up
```

普通开发优先用 `make deps`、`make backend`、`make frontend`。这样后端和前端都在本地进程里，热更新和调试更直接，也避免 Docker 里的前后端容器和本地进程互相抢端口。

## 默认环境变量

本地后端默认连接：

```env
DEEPSHIT_DATABASE_URL=postgresql+asyncpg://deepshit:deepshit@localhost:5432/deepshit
DEEPSHIT_REDIS_URL=redis://localhost:6380/0
```

本地前端默认连接：

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=http://localhost:8000
```

Redis 用的是 `localhost:6380`，因为 Docker Compose 把容器内的 `6379` 映射到了本机 `6380`。
