#This code defines a simple local queue for file mutation jobs like create, modify, and delete events. It gives the watcher pipeline a structured way to hold pending indexing work, retry failed jobs, and process events one by one inside the modular monolith design the plan recommends.

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from queue import Empty, Queue
from time import time


@dataclass
class IndexJob:
    event_type: str
    source_path: Path
    attempts: int = 0
    created_at: float = field(default_factory=time)
    last_error: str | None = None

    def mark_failed(self, error: Exception) -> None:
        self.attempts += 1
        self.last_error = str(error)


class IndexJobQueue:
    def __init__(self) -> None:
        self._queue: Queue[IndexJob] = Queue()

    def put(self, event_type: str, source_path: str | Path) -> IndexJob:
        job = IndexJob(
            event_type=event_type,
            source_path=Path(source_path).resolve(),
        )
        self._queue.put(job)
        return job

    def get(self, timeout: float | None = None) -> IndexJob | None:
        try:
            return self._queue.get(timeout=timeout)
        except Empty:
            return None

    def task_done(self) -> None:
        self._queue.task_done()

    def requeue(self, job: IndexJob) -> None:
        self._queue.put(job)

    def empty(self) -> bool:
        return self._queue.empty()

    def qsize(self) -> int:
        return self._queue.qsize()