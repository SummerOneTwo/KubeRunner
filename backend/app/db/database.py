import json
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import AsyncIterator

import aiosqlite

from app.config import get_settings

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY,
    type TEXT NOT NULL,
    image TEXT NOT NULL,
    env_vars JSON,
    command TEXT,
    status TEXT DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    finished_at TIMESTAMP,
    k8s_job_name TEXT,
    k8s_namespace TEXT DEFAULT 'default',
    summary JSON,
    report_path TEXT,
    error_message TEXT
);
"""

_db_path: Path | None = None


async def init_db() -> None:
    global _db_path
    settings = get_settings()
    _db_path = settings.resolve_db_path()
    _db_path.parent.mkdir(parents=True, exist_ok=True)
    reports_dir = settings.resolve_reports_dir()
    reports_dir.mkdir(parents=True, exist_ok=True)

    async with aiosqlite.connect(_db_path) as db:
        await db.execute(CREATE_TABLE_SQL)
        await db.commit()


def get_db_path() -> Path:
    if _db_path is None:
        return get_settings().resolve_db_path()
    return _db_path


@asynccontextmanager
async def get_db() -> AsyncIterator[aiosqlite.Connection]:
    db = await aiosqlite.connect(get_db_path())
    db.row_factory = aiosqlite.Row
    try:
        yield db
    finally:
        await db.close()
