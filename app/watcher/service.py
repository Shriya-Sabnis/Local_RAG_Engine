#This service watches configured folders continuously, collects raw file events, debounces repeated changes, and converts stable events into queued indexing work. That matches the plan’s goal of moving from manual indexing to an automated background daemon that keeps local folders synchronized

from __future__ import annotations

from pathlib import Path

from watchfiles import watch

from app.watcher.debounce import DebounceBuffer
from app.watcher.handlers import WatchEventHandler


class WatchService:
    def __init__(
        self,
        paths: list[str | Path],
        event_handler: WatchEventHandler,
        debounce_seconds: float = 0.75,
    ) -> None:
        self.paths = [str(Path(path).resolve()) for path in paths]
        self.event_handler = event_handler
        self.debounce = DebounceBuffer(debounce_seconds=debounce_seconds)

    def run(self) -> None:
        print("Watcher started.")
        print("Watching paths:")
        for path in self.paths:
            print(f" - {path}")

        for changes in watch(
            *self.paths,
            raise_interrupt=False,
            yield_on_timeout=True,
        ):
            for change, changed_path in changes:
                event_type = change.name.lower()
                self.debounce.add(event_type=event_type, path=changed_path)

            self._flush_ready_events()

    def _flush_ready_events(self) -> None:
        ready_events = self.debounce.pop_ready()
        for event in ready_events:
            handled = self.event_handler.handle(
                event_type=event.event_type,
                path=event.path,
            )
            if handled:
                print(f"[watch] queued {event.event_type}: {event.path}")