import asyncio
from collections import defaultdict
from collections.abc import AsyncGenerator

from app.models.enums import TaskStatus


class LogService:
    def __init__(self) -> None:
        self._buffers: dict[str, list[str]] = defaultdict(list)
        self._subscribers: dict[str, list[asyncio.Queue[str | None]]] = defaultdict(list)
        self._lock = asyncio.Lock()

    async def append_log(self, task_id: str, line: str) -> None:
        async with self._lock:
            self._buffers[task_id].append(line)
            for queue in self._subscribers.get(task_id, []):
                await queue.put(line)

    async def append_logs(self, task_id: str, lines: list[str]) -> None:
        for line in lines:
            await self.append_log(task_id, line)

    async def get_buffer(self, task_id: str) -> list[str]:
        async with self._lock:
            return list(self._buffers.get(task_id, []))

    async def subscribe(self, task_id: str) -> AsyncGenerator[str, None]:
        queue: asyncio.Queue[str | None] = asyncio.Queue()
        async with self._lock:
            self._subscribers[task_id].append(queue)
            buffer = list(self._buffers.get(task_id, []))

        for line in buffer:
            yield line

        try:
            while True:
                item = await queue.get()
                if item is None:
                    break
                yield item
        finally:
            async with self._lock:
                subs = self._subscribers.get(task_id, [])
                if queue in subs:
                    subs.remove(queue)

    async def notify_done(self, task_id: str) -> None:
        async with self._lock:
            for queue in self._subscribers.get(task_id, []):
                await queue.put(None)

    async def publish_event(self, task_id: str, event_line: str) -> None:
        await self.append_log(task_id, event_line)


log_service = LogService()
