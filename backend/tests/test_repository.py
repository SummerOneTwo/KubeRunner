import os
import tempfile
from pathlib import Path

import pytest
import pytest_asyncio

from app.config import get_settings
from app.db import database, repository
from app.models.enums import TaskStatus


@pytest_asyncio.fixture
async def temp_db(monkeypatch):
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        reports_dir = Path(tmpdir) / "reports"
        monkeypatch.setenv("KUBERUNNER_DB_PATH", str(db_path))
        monkeypatch.setenv("KUBERUNNER_REPORTS_DIR", str(reports_dir))
        get_settings.cache_clear()
        await database.init_db()
        yield db_path
        get_settings.cache_clear()


@pytest.mark.asyncio
async def test_create_and_get_task(temp_db):
    task = await repository.create_task(
        task_id="task-001",
        task_type="unit_test",
        image="test-runner:latest",
        env_vars={"BASE_URL": "https://httpbin.org"},
        k8s_job_name="test-runner-001",
    )
    assert task["id"] == "task-001"
    assert task["status"] == TaskStatus.PENDING.value

    fetched = await repository.get_task("task-001")
    assert fetched is not None
    assert fetched["env_vars"]["BASE_URL"] == "https://httpbin.org"


@pytest.mark.asyncio
async def test_list_and_delete_task(temp_db):
    await repository.create_task(
        task_id="task-a",
        task_type="api_test",
        image="test-runner:latest",
    )
    await repository.create_task(
        task_id="task-b",
        task_type="api_test",
        image="test-runner:latest",
    )

    items, total = await repository.list_tasks()
    assert total == 2
    assert len(items) == 2

    deleted = await repository.delete_task("task-a")
    assert deleted is True
    items, total = await repository.list_tasks()
    assert total == 1


@pytest.mark.asyncio
async def test_update_status_and_summary(temp_db):
    await repository.create_task(
        task_id="task-upd",
        task_type="unit_test",
        image="test-runner:latest",
    )
    await repository.update_task_status("task-upd", TaskStatus.RUNNING)
    await repository.update_task_summary(
        "task-upd",
        {"total": 3, "passed": 3, "failed": 0, "error": 0},
        report_path="/tmp/reports/task-upd",
    )

    task = await repository.get_task("task-upd")
    assert task["status"] == TaskStatus.RUNNING.value
    assert task["summary"]["passed"] == 3
    assert task["report_path"] == "/tmp/reports/task-upd"
