#!/usr/bin/env python3
"""Smoke test: create a K8s Job, wait for completion, print logs, delete Job."""

import asyncio
import sys
import uuid
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "backend"))

from app.config import get_settings
from app.k8s import job_builder, watcher
from app.k8s.client import init_k8s_client


async def main() -> int:
    init_k8s_client()
    settings = get_settings()
    task_id = str(uuid.uuid4())
    job_name = f"smoke-{_short_id(task_id)}"

    manifest = job_builder.build_job_manifest(
        task_id=task_id,
        job_name=job_name,
        image=settings.default_image,
        namespace=settings.k8s_namespace,
        env_vars={"BASE_URL": "https://httpbin.org"},
        task_type="unit_test",
    )

    print(f"Creating job: {job_name}")
    watcher.create_job(manifest)

    pod_name = await watcher.wait_for_pod_running(job_name, settings.k8s_namespace)
    if not pod_name:
        print("ERROR: Pod not found")
        watcher.delete_job(job_name, settings.k8s_namespace)
        return 1

    print(f"Pod running: {pod_name}")
    print("--- logs ---")
    async for line in watcher.stream_pod_logs(pod_name, settings.k8s_namespace, follow=True):
        print(line)

    status = await watcher.wait_for_job_completion(job_name, settings.k8s_namespace)
    print(f"--- job status: {status} ---")

    watcher.delete_job(job_name, settings.k8s_namespace)
    print("Job deleted.")
    return 0 if status == "succeeded" else 1


def _short_id(task_id: str) -> str:
    return task_id.replace("-", "")[:8]


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
