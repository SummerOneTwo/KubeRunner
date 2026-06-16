from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.models.enums import TaskStatus, TaskType


class TaskCreate(BaseModel):
    type: TaskType
    image: str | None = None
    env_vars: dict[str, str] = Field(default_factory=dict)
    command: str | None = None


class TaskSummary(BaseModel):
    total: int = 0
    passed: int = 0
    failed: int = 0
    error: int = 0


class TaskResponse(BaseModel):
    id: str
    type: str
    image: str
    env_vars: dict[str, str] = Field(default_factory=dict)
    command: str | None = None
    status: TaskStatus
    created_at: datetime
    finished_at: datetime | None = None
    k8s_job_name: str | None = None
    k8s_namespace: str = "default"
    summary: TaskSummary | None = None
    report_path: str | None = None
    error_message: str | None = None


class TaskListResponse(BaseModel):
    items: list[TaskResponse]
    total: int
    page: int
    size: int
