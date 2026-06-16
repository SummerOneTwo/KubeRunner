# KubeRunner

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com/)
[![Kubernetes](https://img.shields.io/badge/Kubernetes-Kind-326CE5.svg)](https://kind.sigs.k8s.io/)

云原生自动化测试执行平台。通过 REST API 触发测试任务，在 Kubernetes Job 中运行 pytest，并通过 SSE 实时推送日志与测试报告。

## Features

- **按需调度** — API 触发后动态创建 K8s Job，测试在独立 Pod 中执行
- **环境隔离** — 每个任务使用独立容器，依赖由镜像固化
- **实时观测** — Server-Sent Events 流式日志，任务结束后可下载 HTML/JSON 报告
- **多测试类型** — 支持 API 测试、单元测试（可扩展集成测试）
- **轻量部署** — 本地 Kind 集群 + SQLite，无重型中间件依赖

## Architecture

```text
Browser (HTML/JS)  ←→  FastAPI  ←→  Kubernetes API  ←→  Job/Pod (pytest)
                           ↓
                    SQLite + local reports
```

## Prerequisites

| Tool | Version | Purpose |
|------|---------|---------|
| [Docker](https://docs.docker.com/) | 20+ | 构建测试镜像、运行 Kind |
| [Kind](https://kind.sigs.k8s.io/) | 0.27+ | 本地 Kubernetes 集群 |
| [kubectl](https://kubernetes.io/docs/tasks/tools/) | 1.28+ | 集群管理 |
| [uv](https://docs.astral.sh/uv/) | latest | Python 依赖管理 |
| Python | 3.12+ | 后端运行时 |

## Quick Start

```bash
# 1. Clone and enter project
git clone https://github.com/SummerOneTwo/KubeRunner.git
cd KubeRunner

# 2. (Optional) Set proxy if network is restricted
source scripts/setup-proxy.sh

# 3. Create Kind cluster and load test image
chmod +x scripts/*.sh
./scripts/setup-kind.sh
./scripts/build-runner.sh

# 4. Install dependencies and start server
cp .env.example .env
uv venv --python 3.12
uv pip install -r backend/requirements.txt
./scripts/dev.sh
```

Open **http://localhost:8000** in your browser.

## Configuration

Copy `.env.example` to `.env`. All variables use the `KUBERUNNER_` prefix:

| Variable | Default | Description |
|----------|---------|-------------|
| `KUBERUNNER_K8S_NAMESPACE` | `default` | Kubernetes namespace for Jobs |
| `KUBERUNNER_K8S_KUBECONFIG` | _(empty)_ | Kubeconfig path; empty uses default |
| `KUBERUNNER_DB_PATH` | `./data/kuberunner.db` | SQLite database path |
| `KUBERUNNER_REPORTS_DIR` | `./data/reports` | Test report storage directory |
| `KUBERUNNER_MAX_CONCURRENT` | `5` | Max concurrent running tasks |
| `KUBERUNNER_JOB_TIMEOUT_SECONDS` | `600` | Job active deadline (seconds) |
| `KUBERUNNER_DEFAULT_IMAGE` | `test-runner:latest` | Default pytest runner image |

## API

Interactive docs: **http://localhost:8000/docs**

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/tasks` | Create a test task |
| `GET` | `/api/tasks` | List tasks (paginated) |
| `GET` | `/api/tasks/{id}` | Get task details |
| `GET` | `/api/tasks/{id}/stream` | SSE log stream |
| `GET` | `/api/tasks/{id}/report` | Download test report |
| `DELETE` | `/api/tasks/{id}` | Delete task and K8s resources |
| `GET` | `/health` | Health check (includes K8s connectivity) |

**Example — create a task:**

```bash
curl -X POST http://localhost:8000/api/tasks \
  -H "Content-Type: application/json" \
  -d '{"type": "unit_test", "env_vars": {"BASE_URL": "https://httpbin.org"}}'
```

## Development

```bash
# Run unit tests
export PYTHONPATH=backend
uv run pytest backend/tests -v

# K8s smoke test (requires Kind cluster)
uv run python scripts/smoke_k8s.py
```

### Project Layout

```text
KubeRunner/
├── backend/          # FastAPI application
│   └── app/
│       ├── api/      # REST + SSE routes
│       ├── db/       # SQLite layer
│       ├── k8s/      # Kubernetes client & Job builder
│       ├── models/   # Pydantic schemas
│       └── services/ # Task lifecycle, logs, reports
├── frontend/         # Static HTML/JS UI
├── runner/           # pytest Docker image & sample tests
├── k8s/              # Kind & RBAC manifests
└── scripts/          # Setup and dev scripts
```

## Troubleshooting

<details>
<summary><strong>ImagePullBackOff</strong></summary>

Kind cannot pull locally built images from a registry. Load the image into the cluster:

```bash
./scripts/build-runner.sh
```

</details>

<details>
<summary><strong>K8s connection failed</strong></summary>

Verify cluster status:

```bash
kubectl cluster-info --context kind-kuberunner
```

</details>

<details>
<summary><strong>Network / proxy issues</strong></summary>

```bash
source scripts/setup-proxy.sh
./scripts/setup-kind.sh
```

If Docker daemon proxy is misconfigured, update `/etc/systemd/system/docker.service.d/proxy.conf` to point at your local proxy (e.g. `127.0.0.1:7890`) and restart Docker.

</details>

## License

MIT
