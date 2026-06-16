from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.tasks import router as tasks_router
from app.db.database import init_db
from app.k8s.client import check_k8s_connectivity, init_k8s_client

ROOT_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIR = ROOT_DIR / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    try:
        init_k8s_client()
    except RuntimeError:
        pass
    yield


app = FastAPI(
    title="KubeRunner",
    description="云原生自动化测试执行平台",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(tasks_router)


@app.get("/health")
async def health():
    k8s_ok = check_k8s_connectivity()
    return {
        "status": "ok" if k8s_ok else "degraded",
        "kubernetes": k8s_ok,
    }


@app.get("/")
async def index():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/task.html")
async def task_page():
    return FileResponse(FRONTEND_DIR / "task.html")


if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")
