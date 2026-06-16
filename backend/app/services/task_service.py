import asyncio
import uuid
from datetime import datetime, timezone

from app.config import get_settings
from app.db import repository
from app.k8s import job_builder, watcher
from app.models.enums import TaskStatus
from app.models.task import TaskCreate, TaskResponse, TaskSummary
from app.services.log_service import log_service
from app.services import report_service

_semaphore: asyncio.Semaphore | None = None
_running_tasks: set[str] = set()


def _get_semaphore() -> asyncio.Semaphore:
    global _semaphore
    if _semaphore is None:
        _semaphore = asyncio.Semaphore(get_settings().max_concurrent)
    return _semaphore


def _short_id(task_id: str) -> str:
    return task_id.replace("-", "")[:8]


def _resolve_image(payload: TaskCreate) -> str:
    settings = get_settings()
    if payload.image:
        return payload.image
    return settings.image_map.get(payload.type.value, settings.default_image)


def _to_response(data: dict) -> TaskResponse:
    summary = None
    if data.get("summary"):
        summary = TaskSummary(**data["summary"])
    return TaskResponse(
        id=data["id"],
        type=data["type"],
        image=data["image"],
        env_vars=data.get("env_vars") or {},
        command=data.get("command"),
        status=TaskStatus(data["status"]),
        created_at=datetime.fromisoformat(data["created_at"]),
        finished_at=(
            datetime.fromisoformat(data["finished_at"])
            if data.get("finished_at")
            else None
        ),
        k8s_job_name=data.get("k8s_job_name"),
        k8s_namespace=data.get("k8s_namespace") or "default",
        summary=summary,
        report_path=data.get("report_path"),
        error_message=data.get("error_message"),
    )


async def create_and_schedule_task(payload: TaskCreate) -> TaskResponse:
    settings = get_settings()
    task_id = str(uuid.uuid4())
    job_name = f"test-runner-{_short_id(task_id)}"
    image = _resolve_image(payload)

    task = await repository.create_task(
        task_id=task_id,
        task_type=payload.type.value,
        image=image,
        env_vars=payload.env_vars,
        command=payload.command,
        k8s_job_name=job_name,
        k8s_namespace=settings.k8s_namespace,
    )

    asyncio.create_task(run_task_lifecycle(task_id))
    return _to_response(task)


async def run_task_lifecycle(task_id: str) -> None:
    settings = get_settings()
    sem = _get_semaphore()

    await sem.acquire()
    _running_tasks.add(task_id)
    collected_logs: list[str] = []
    log_task: asyncio.Task | None = None

    try:
        task = await repository.get_task(task_id)
        if task is None:
            return

        await repository.update_task_status(task_id, TaskStatus.RUNNING)

        manifest = job_builder.build_job_manifest(
            task_id=task_id,
            job_name=task["k8s_job_name"],
            image=task["image"],
            namespace=task["k8s_namespace"],
            env_vars=task.get("env_vars"),
            command=task["command"].split() if task.get("command") else None,
            task_type=task["type"],
        )

        await asyncio.to_thread(watcher.create_job, manifest)
        await log_service.append_log(
            task_id, f"[kuberunner] Job {task['k8s_job_name']} created"
        )

        pod_name = await watcher.wait_for_pod_running(
            task["k8s_job_name"],
            task["k8s_namespace"],
        )

        if pod_name:
            log_task = asyncio.create_task(
                _follow_logs(task_id, pod_name, task["k8s_namespace"], collected_logs)
            )
        else:
            await log_service.append_log(
                task_id, "[kuberunner] Warning: pod not found within timeout"
            )

        job_status = await watcher.wait_for_job_completion(
            task["k8s_job_name"],
            task["k8s_namespace"],
            timeout=settings.job_timeout_seconds + 30,
        )

        if log_task:
            await asyncio.sleep(2)
            log_task.cancel()
            try:
                await log_task
            except asyncio.CancelledError:
                pass

        buffer = await log_service.get_buffer(task_id)
        collected_logs = buffer

        summary_dict, json_bytes, html_bytes = report_service.extract_report_from_logs(
            collected_logs
        )
        report_path = await report_service.save_reports(task_id, json_bytes, html_bytes)

        if summary_dict:
            await repository.update_task_summary(task_id, summary_dict, report_path)

        finished_at = datetime.now(timezone.utc)
        if job_status == "succeeded":
            failed = summary_dict.get("failed", 0) if summary_dict else 0
            errors = summary_dict.get("error", 0) if summary_dict else 0
            if failed > 0 or errors > 0:
                await repository.update_task_status(
                    task_id, TaskStatus.FAILED, finished_at=finished_at
                )
            else:
                await repository.update_task_status(
                    task_id, TaskStatus.SUCCESS, finished_at=finished_at
                )
        else:
            pod_name = watcher.get_pod_name_for_job(
                task["k8s_job_name"], task["k8s_namespace"]
            )
            reason = None
            if pod_name:
                reason = watcher.get_pod_failure_reason(pod_name, task["k8s_namespace"])
            await repository.update_task_status(
                task_id,
                TaskStatus.FAILED,
                error_message=reason or "Job failed or timed out",
                finished_at=finished_at,
            )

    except Exception as exc:
        await repository.update_task_status(
            task_id,
            TaskStatus.ERROR,
            error_message=str(exc),
            finished_at=datetime.now(timezone.utc),
        )
        await log_service.append_log(task_id, f"[kuberunner] Error: {exc}")
    finally:
        _running_tasks.discard(task_id)
        sem.release()
        await log_service.notify_done(task_id)


async def _follow_logs(
    task_id: str,
    pod_name: str,
    namespace: str,
    collected_logs: list[str],
) -> None:
    try:
        async for line in watcher.stream_pod_logs(pod_name, namespace, follow=True):
            collected_logs.append(line)
            await log_service.append_log(task_id, line)
    except Exception as exc:
        await log_service.append_log(
            task_id, f"[kuberunner] Log stream ended: {exc}"
        )


async def cancel_or_cleanup_task(task_id: str) -> None:
    task = await repository.get_task(task_id)
    if task is None:
        return

    if task.get("k8s_job_name"):
        try:
            await asyncio.to_thread(
                watcher.delete_job,
                task["k8s_job_name"],
                task["k8s_namespace"],
            )
        except Exception:
            pass

    report_service.delete_report_dir(task_id)
    await repository.delete_task(task_id)


async def get_task_response(task_id: str) -> TaskResponse | None:
    task = await repository.get_task(task_id)
    if task is None:
        return None
    return _to_response(task)


async def list_task_responses(page: int = 1, size: int = 20) -> tuple[list[TaskResponse], int]:
    offset = (page - 1) * size
    items, total = await repository.list_tasks(offset=offset, limit=size)
    return [_to_response(item) for item in items], total
