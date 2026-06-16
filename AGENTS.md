# AGENTS.md

本文件为 AI 助手与协作者提供 KubeRunner 仓库的工作约定。

## Project Overview

**KubeRunner** 是基于 Kubernetes 的云原生自动化测试执行平台。

| Layer | Stack |
|-------|-------|
| Backend | FastAPI, aiosqlite, pydantic-settings |
| Orchestration | Kubernetes Jobs (Kind for local dev) |
| Frontend | Vanilla HTML/JS, SSE (`EventSource`) |
| Test runner | pytest in Docker (`runner/`) |
| Package manager | **uv** (not pip/venv directly) |

核心数据流：API 创建任务 → SQLite 记录 → K8s Job → Pod 执行 pytest → 日志经 SSE 推送 → 报告落盘至 `data/reports/`。

## Repository Layout

```text
backend/app/
  main.py           # FastAPI entry, static files, lifespan
  config.py         # KUBERUNNER_* settings
  api/tasks.py      # REST + SSE endpoints
  db/               # SQLite init + repository
  k8s/              # client, job_builder, watcher
  services/         # task_service, log_service, report_service
  models/           # Pydantic + enums
frontend/           # index.html, task.html, js/, css/
runner/             # Dockerfile, entrypoint.sh, tests/
scripts/            # setup-kind, build-runner, dev, setup-proxy, smoke_k8s
k8s/                # kind-config.yaml, rbac.yaml
```

`docs/` 为本地设计文档目录，**不纳入版本控制**，勿提交。

## Commands

```bash
# Dependencies
uv venv --python 3.12
uv pip install -r backend/requirements.txt

# Dev server
export PYTHONPATH=backend
./scripts/dev.sh
# or: uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Tests
uv run pytest backend/tests -v

# Infrastructure (first time / after reboot)
source scripts/setup-proxy.sh   # if network restricted
./scripts/setup-kind.sh
./scripts/build-runner.sh
```

## Coding Conventions

1. **Minimal diff** — 只改任务相关文件，不顺手重构。
2. **Match existing style** — 异步 FastAPI、aiosqlite、`KUBERUNNER_` 环境变量前缀。
3. **K8s Job 约定** — `backoffLimit: 0`，`restartPolicy: Never`，标签 `app=kuberunner`，`task-id` 为任务 UUID。
4. **报告提取** — Runner 通过 stdout 输出 `KUBERUNNER_REPORT_JSON_BEGIN/END` 标记块；解析逻辑在 `report_service.py`。
5. **日志** — `log_service` 内存缓冲 + SSE 订阅；新订阅者应先回放缓冲再接收新行。
6. **Python** — 使用项目 `.venv`（uv 管理），`PYTHONPATH=backend` 运行应用与测试。

## What Not to Do

- 不要提交 `docs/`、`data/`、`.env`、`.venv/`。
- 不要引入 Redis/Celery/PostgreSQL 等 MVP 范围外的依赖，除非明确要求。
- 不要修改计划文件（`.cursor/plans/`）除非用户要求。
- 不要 `git push --force` 到 `main`，除非用户明确要求。

## Verification

任务完成后应说明验证方式：

| Change type | Verification |
|-------------|--------------|
| Backend logic | `uv run pytest backend/tests -v` |
| API / routes | `curl` 或访问 `/docs` |
| K8s integration | `./scripts/smoke_k8s.py` 或创建任务观察 Job 状态 |
| Frontend | 浏览器访问 `http://localhost:8000` |
| Scripts | 实际执行脚本并确认输出 |

## Key Files for Common Tasks

| Task | Files |
|------|-------|
| Add API endpoint | `backend/app/api/tasks.py`, `backend/app/models/task.py` |
| Change Job spec | `backend/app/k8s/job_builder.py` |
| Task lifecycle | `backend/app/services/task_service.py` |
| Runner behavior | `runner/entrypoint.sh`, `runner/tests/` |
| UI | `frontend/index.html`, `frontend/task.html` |
| Config | `backend/app/config.py`, `.env.example` |

## Environment Notes

- 本地开发使用 Kind 集群名 `kuberunner`，上下文 `kind-kuberunner`。
- 网络受限时通过 `scripts/setup-proxy.sh` 设置 `127.0.0.1:7890` 代理。
- Docker 守护进程代理需与 shell 代理一致，否则 `docker pull` / Kind 拉镜像会失败。
- `setup-kind.sh` 会在创建集群前清理残留的 `{cluster}-control-plane` 容器。
