#This stores pending index jobs in a small local JSON file and reloads them on restart. That gives the daemon a basic crash-recovery path, which the plan explicitly requires so interrupted indexing can resume cleanly without always rebuilding from scratch.

from __future__ import annotations

import json
from pathlib import Path

from app.indexing.jobs import IndexJob


class RecoveryStore:
    def __init__(self, state_path: str | Path) -> None:
        self.state_path = Path(state_path).resolve()

    def save_pending(self, jobs: list[IndexJob]) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)

        payload = [
            {
                "event_type": job.event_type,
                "source_path": str(job.source_path),
                "attempts": job.attempts,
                "created_at": job.created_at,
                "last_error": job.last_error,
            }
            for job in jobs
        ]

        self.state_path.write_text(
            json.dumps(payload, indent=2),
            encoding="utf-8",
        )

    def load_pending(self) -> list[IndexJob]:
        if not self.state_path.exists():
            return []

        try:
            payload = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []

        jobs: list[IndexJob] = []
        for item in payload:
            try:
                jobs.append(
                    IndexJob(
                        event_type=item["event_type"],
                        source_path=Path(item["source_path"]).resolve(),
                        attempts=int(item.get("attempts", 0)),
                        created_at=float(item.get("created_at", 0)),
                        last_error=item.get("last_error"),
                    )
                )
            except (KeyError, TypeError, ValueError):
                continue

        return jobs

    def clear(self) -> None:
        if self.state_path.exists():
            self.state_path.unlink()