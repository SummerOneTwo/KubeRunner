import json
from collections.abc import AsyncGenerator

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse

from app.models.task import TaskCreate, TaskListResponse, TaskResponse
from app.services.log_service import log_service
from app.services import report_service, task_service

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.post("", response_model=TaskResponse, status_code=201)
async def create_task(payload: TaskCreate) -> TaskResponse:
    try:
        return await task_service.create_and_schedule_task(payload)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("", response_model=TaskListResponse)
async def list_tasks(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
) -> TaskListResponse:
    items, total = await task_service.list_task_responses(page=page, size=size)
    return TaskListResponse(items=items, total=total, page=page, size=size)


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str) -> TaskResponse:
    task = await task_service.get_task_response(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.get("/{task_id}/stream")
async def stream_task_logs(task_id: str) -> StreamingResponse:
    task = await task_service.get_task_response(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    async def event_generator() -> AsyncGenerator[str, None]:
        yield _sse_event("status", {"status": task.status.value})
        async for line in log_service.subscribe(task_id):
            yield _sse_event("log", {"line": line})

        current = await task_service.get_task_response(task_id)
        if current:
            yield _sse_event(
                "done",
                {
                    "status": current.status.value,
                    "summary": current.summary.model_dump() if current.summary else None,
                },
            )

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/{task_id}/report")
async def download_report(task_id: str) -> FileResponse:
    task = await task_service.get_task_response(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    report_file = report_service.get_report_file(task_id, prefer_html=True)
    if report_file is None:
        raise HTTPException(status_code=404, detail="Report not found")

    media_type = "text/html" if report_file.suffix == ".html" else "application/json"
    return FileResponse(
        path=report_file,
        media_type=media_type,
        filename=report_file.name,
    )


@router.delete("/{task_id}", status_code=204)
async def delete_task(task_id: str) -> None:
    task = await task_service.get_task_response(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    await task_service.cancel_or_cleanup_task(task_id)


def _sse_event(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
