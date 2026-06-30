#This code stores recent file events in memory and waits a short delay before releasing them, so multiple rapid updates to the same file collapse into one final event. That fits the watcher-stage goal of debounce logic for save bursts before handing work to the local indexing pipeline.

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path


@dataclass
class DebouncedEvent:
    event_type: str
    path: Path
    ready_at: float


class DebounceBuffer:
    def __init__(self, debounce_seconds: float = 0.75) -> None:
        self.debounce_seconds = debounce_seconds
        self._events: dict[Path, DebouncedEvent] = {}

    def add(self, event_type: str, path: str | Path) -> None:
        file_path = Path(path).resolve()
        self._events[file_path] = DebouncedEvent(
            event_type=event_type,
            path=file_path,
            ready_at=time.monotonic() + self.debounce_seconds,
        )

    def pop_ready(self) -> list[DebouncedEvent]:
        now = time.monotonic()
        ready_paths = [
            path for path, event in self._events.items()
            if event.ready_at <= now
        ]

        ready_events = [self._events.pop(path) for path in ready_paths]
        ready_events.sort(key=lambda event: str(event.path))
        return ready_events

    def has_pending(self) -> bool:
        return bool(self._events)

    def clear(self) -> None:
        self._events.clear()