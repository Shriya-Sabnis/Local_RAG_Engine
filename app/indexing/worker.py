
from __future__ import annotations

import time

from app.indexing.jobs import IndexJob, IndexJobQueue
from app.indexing.pipeline import IndexingPipeline


class IndexingWorker:
    def __init__(
        self,
        job_queue: IndexJobQueue,
        pipeline: IndexingPipeline,
        max_retries: int = 2,
        idle_sleep: float = 0.25,
    ) -> None:
        self.job_queue = job_queue
        self.pipeline = pipeline
        self.max_retries = max_retries
        self.idle_sleep = idle_sleep
        self._running = False

    def run_forever(self) -> None:
        self._running = True

        while self._running:
            job = self.job_queue.get(timeout=0.25)
            if job is None:
                time.sleep(self.idle_sleep)
                continue

            self._process_job(job)

    def stop(self) -> None:
        self._running = False

    def _process_job(self, job: IndexJob) -> None:
        try:
            if job.event_type in {"added", "modified", "upsert"}:
                success = self.pipeline.process_upsert(job.source_path)
            elif job.event_type in {"deleted", "delete"}:
                success = self.pipeline.process_delete(job.source_path)
            else:
                print(f"[worker] skipped unknown event type: {job.event_type}")
                return

            if success:
                print(f"[worker] processed {job.event_type}: {job.source_path}")
                return

            self._retry(job, "pipeline returned False")
        except Exception as exc:
            self._retry(job, str(exc))
    def _retry(self, job: IndexJob, error_message: str) -> None:
        job.attempts += 1
        job.last_error = error_message

        if job.attempts > self.max_retries:
            print(
                f"[worker] failed permanently after {job.attempts} attempts: "
                f"{job.source_path} | {error_message}"
            )
            return

        print(
            f"[worker] retrying ({job.attempts}/{self.max_retries}) "
            f"{job.source_path} | {error_message}"
        )
        self.job_queue.requeue(job)