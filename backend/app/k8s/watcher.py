import asyncio
from collections.abc import AsyncGenerator
from typing import Literal

from kubernetes.client import ApiException
from kubernetes.client.rest import RESTResponse

from app.config import get_settings
from app.k8s.client import get_batch_api, get_core_api

JobStatus = Literal["pending", "running", "succeeded", "failed", "unknown"]


def create_job(manifest: dict) -> str:
    namespace = manifest["metadata"]["namespace"]
    api = get_batch_api()
    result = api.create_namespaced_job(namespace=namespace, body=manifest)
    return result.metadata.name


def delete_job(job_name: str, namespace: str | None = None) -> None:
    ns = namespace or get_settings().k8s_namespace
    api = get_batch_api()
    try:
        api.delete_namespaced_job(
            name=job_name,
            namespace=ns,
            propagation_policy="Background",
        )
    except ApiException as exc:
        if exc.status != 404:
            raise


def get_job_status(job_name: str, namespace: str | None = None) -> JobStatus:
    ns = namespace or get_settings().k8s_namespace
    api = get_batch_api()
    try:
        job = api.read_namespaced_job(name=job_name, namespace=ns)
    except ApiException as exc:
        if exc.status == 404:
            return "unknown"
        raise

    status = job.status
    if status is None:
        return "pending"
    if status.succeeded:
        return "succeeded"
    if status.failed:
        return "failed"
    if status.active:
        return "running"
    return "pending"


def get_pod_name_for_job(job_name: str, namespace: str | None = None) -> str | None:
    ns = namespace or get_settings().k8s_namespace
    api = get_core_api()
    pods = api.list_namespaced_pod(
        namespace=ns,
        label_selector=f"job-name={job_name}",
    )
    if not pods.items:
        return None
    return pods.items[0].metadata.name


def get_pod_failure_reason(pod_name: str, namespace: str | None = None) -> str | None:
    ns = namespace or get_settings().k8s_namespace
    api = get_core_api()
    try:
        pod = api.read_namespaced_pod(name=pod_name, namespace=ns)
    except ApiException:
        return None

    if pod.status and pod.status.container_statuses:
        for cs in pod.status.container_statuses:
            if cs.state and cs.state.waiting and cs.state.waiting.reason:
                return cs.state.waiting.message or cs.state.waiting.reason
            if cs.state and cs.state.terminated and cs.state.terminated.reason:
                return cs.state.terminated.message or cs.state.terminated.reason
    return None


async def wait_for_pod_running(
    job_name: str,
    namespace: str | None = None,
    timeout: float = 120,
    interval: float = 2,
) -> str | None:
    elapsed = 0.0
    while elapsed < timeout:
        pod_name = await asyncio.to_thread(get_pod_name_for_job, job_name, namespace)
        if pod_name:
            ns = namespace or get_settings().k8s_namespace
            pod = await asyncio.to_thread(
                get_core_api().read_namespaced_pod, pod_name, ns
            )
            phase = pod.status.phase if pod.status else None
            if phase == "Running" or phase == "Succeeded" or phase == "Failed":
                return pod_name
        await asyncio.sleep(interval)
        elapsed += interval
    return get_pod_name_for_job(job_name, namespace)


async def stream_pod_logs(
    pod_name: str,
    namespace: str | None = None,
    follow: bool = True,
) -> AsyncGenerator[str, None]:
    ns = namespace or get_settings().k8s_namespace
    api = get_core_api()

    def _read_stream() -> RESTResponse:
        return api.read_namespaced_pod_log(
            name=pod_name,
            namespace=ns,
            follow=follow,
            _preload_content=False,
            tail_lines=None,
        )

    response = await asyncio.to_thread(_read_stream)
    try:
        while True:
            chunk = await asyncio.to_thread(response.read, 1024)
            if not chunk:
                break
            text = chunk.decode("utf-8", errors="replace")
            for line in text.splitlines(keepends=True):
                yield line.rstrip("\n")
    finally:
        response.close()


async def wait_for_job_completion(
    job_name: str,
    namespace: str | None = None,
    timeout: float = 600,
    interval: float = 5,
) -> JobStatus:
    elapsed = 0.0
    while elapsed < timeout:
        status = await asyncio.to_thread(get_job_status, job_name, namespace)
        if status in ("succeeded", "failed"):
            return status
        await asyncio.sleep(interval)
        elapsed += interval
    return await asyncio.to_thread(get_job_status, job_name, namespace)
