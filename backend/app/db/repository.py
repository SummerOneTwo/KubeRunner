import json
from datetime import datetime, timezone
from typing import Any

from app.db.database import get_db
from app.models.enums import TaskStatus


def _row_to_dict(row) -> dict[str, Any]:
    data = dict(row)
    if data.get("env_vars"):
        data["env_vars"] = json.loads(data["env_vars"])
    if data.get("summary"):
        data["summary"] = json.loads(data["summary"])
    return data


async def create_task(
    *,
    task_id: str,
    task_type: str,
    image: str,
    env_vars: dict[str, str] | None = None,
    command: str | None = None,
    k8s_job_name: str | None = None,
    k8s_namespace: str = "default",
) -> dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat()
    async with get_db() as db:
        await db.execute(
            """
            INSERT INTO tasks (
                id, type, image, env_vars, command, status,
                created_at, k8s_job_name, k8s_namespace
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                task_id,
                task_type,
                image,
                json.dumps(env_vars or {}),
                command,
                TaskStatus.PENDING.value,
                now,
                k8s_job_name,
                k8s_namespace,
            ),
        )
        await db.commit()
    task = await get_task(task_id)
    assert task is not None
    return task


async def get_task(task_id: str) -> dict[str, Any] | None:
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        row = await cursor.fetchone()
        if row is None:
            return None
        return _row_to_dict(row)


async def list_tasks(offset: int = 0, limit: int = 20) -> tuple[list[dict[str, Any]], int]:
    async with get_db() as db:
        cursor = await db.execute("SELECT COUNT(*) FROM tasks")
        total_row = await cursor.fetchone()
        total = total_row[0] if total_row else 0

        cursor = await db.execute(
            "SELECT * FROM tasks ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (limit, offset),
        )
        rows = await cursor.fetchall()
        return [_row_to_dict(row) for row in rows], total


async def update_task_status(
    task_id: str,
    status: TaskStatus,
    *,
    error_message: str | None = None,
    finished_at: datetime | None = None,
    k8s_job_name: str | None = None,
) -> None:
    fields = ["status = ?"]
    values: list[Any] = [status.value]

    if error_message is not None:
        fields.append("error_message = ?")
        values.append(error_message)
    if finished_at is not None:
        fields.append("finished_at = ?")
        values.append(finished_at.isoformat())
    if k8s_job_name is not None:
        fields.append("k8s_job_name = ?")
        values.append(k8s_job_name)

    values.append(task_id)
    async with get_db() as db:
        await db.execute(
            f"UPDATE tasks SET {', '.join(fields)} WHERE id = ?",
            values,
        )
        await db.commit()


async def update_task_summary(
    task_id: str,
    summary: dict[str, Any],
    report_path: str | None = None,
) -> None:
    async with get_db() as db:
        if report_path is not None:
            await db.execute(
                "UPDATE tasks SET summary = ?, report_path = ? WHERE id = ?",
                (json.dumps(summary), report_path, task_id),
            )
        else:
            await db.execute(
                "UPDATE tasks SET summary = ? WHERE id = ?",
                (json.dumps(summary), task_id),
            )
        await db.commit()


async def delete_task(task_id: str) -> bool:
    async with get_db() as db:
        cursor = await db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        await db.commit()
        return cursor.rowcount > 0


async def count_running_tasks() -> int:
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT COUNT(*) FROM tasks WHERE status = ?",
            (TaskStatus.RUNNING.value,),
        )
        row = await cursor.fetchone()
        return row[0] if row else 0
