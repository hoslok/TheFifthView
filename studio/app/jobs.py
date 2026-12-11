"""Durable SQLite-backed local background job manager."""

import asyncio
from datetime import datetime, timezone
from typing import Awaitable, Callable, Dict

from app.db import get_connection


class LocalJobManager:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self._tasks: Dict[str, asyncio.Task] = {}
        self._cancel_flags: Dict[str, bool] = {}

    def is_running(self, topic_id: str) -> bool:
        task = self._tasks.get(topic_id)
        return task is not None and not task.done()

    def is_cancelled(self, topic_id: str) -> bool:
        return self._cancel_flags.get(topic_id, False)

    def cancel(self, topic_id: str) -> bool:
        self._cancel_flags[topic_id] = True
        task = self._tasks.get(topic_id)
        if task and not task.done():
            task.cancel()
            conn = get_connection(self.db_path)
            try:
                conn.execute(
                    "UPDATE topics SET status = 'paused', updated_at = ? WHERE topic_id = ?",
                    (datetime.now(timezone.utc).isoformat(), topic_id),
                )
                conn.commit()
            finally:
                conn.close()
            return True
        return False

    def start(self, topic_id: str, coro_factory: Callable[[], Awaitable[None]]) -> bool:
        if self.is_running(topic_id):
            return False  # Prevent duplicate concurrent jobs for the same topic.
        self._cancel_flags[topic_id] = False

        async def _runner() -> None:
            try:
                await coro_factory()
            except asyncio.CancelledError:
                pass
            except Exception as exc:
                conn = get_connection(self.db_path)
                try:
                    conn.execute(
                        "UPDATE topics SET status = 'failed', updated_at = ? WHERE topic_id = ?",
                        (datetime.now(timezone.utc).isoformat(), topic_id),
                    )
                    conn.execute(
                        """
                        INSERT INTO verification_findings (
                            finding_id, topic_id, perspective_id, check_source,
                            severity, status, explanation
                        ) VALUES (?, ?, 'system', 'pipeline_runner', 'informational', 'open', ?)
                        """,
                        (f"err-{topic_id}", topic_id, str(exc)),
                    )
                    conn.commit()
                finally:
                    conn.close()

        self._tasks[topic_id] = asyncio.create_task(_runner())
        return True
