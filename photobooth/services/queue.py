from __future__ import annotations

import json
import os
import time
import traceback
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Literal

from photobooth.utils.fs import atomic_write_json, ensure_dir


JobType = Literal["cloud_upload", "send_email", "crm_sync"]
JobStatus = Literal["queued", "running", "succeeded", "failed"]


@dataclass
class Job:
    job_id: str
    created_at_ms: int
    job_type: JobType
    payload: dict[str, Any]
    status: JobStatus = "queued"
    attempts: int = 0
    next_run_at_ms: int = 0
    last_error: str = ""


@dataclass
class QueueState:
    processed_ok: int = 0
    processed_failed: int = 0
    last_error: str = ""
    last_tick_at_ms: int = 0


class OfflineQueue:
    """
    Minimal persisted queue:
      - jobs stored as JSONL append-only (jobs.jsonl)
      - state stored in state.json

    For a prototype, we keep an in-memory index loaded at startup.
    """

    def __init__(self, jobs_path: str, state_path: str):
        self.jobs_path = jobs_path
        self.state_path = state_path
        ensure_dir(os.path.dirname(os.path.abspath(self.jobs_path)))
        ensure_dir(os.path.dirname(os.path.abspath(self.state_path)))

        self._jobs: dict[str, Job] = {}
        self._load()

        self.state = self._load_state()

    def _load(self) -> None:
        if not os.path.exists(self.jobs_path):
            return
        with open(self.jobs_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                    job = Job(**obj)
                    self._jobs[job.job_id] = job
                except Exception:
                    # ignore corrupt line in prototype
                    continue

    def _load_state(self) -> QueueState:
        if not os.path.exists(self.state_path):
            return QueueState()
        try:
            with open(self.state_path, "r", encoding="utf-8") as f:
                obj = json.load(f)
            return QueueState(**obj)
        except Exception:
            return QueueState()

    def _persist_state(self) -> None:
        atomic_write_json(self.state_path, asdict(self.state))

    def _append_job(self, job: Job) -> None:
        with open(self.jobs_path, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(asdict(job), ensure_ascii=False) + "\n")

    def enqueue(self, job: Job) -> None:
        self._jobs[job.job_id] = job
        self._append_job(job)

    def list_jobs(self, limit: int = 200) -> list[Job]:
        # newest first
        jobs = sorted(self._jobs.values(), key=lambda j: j.created_at_ms, reverse=True)
        return jobs[:limit]

    def _update_job(self, job: Job) -> None:
        # Prototype: append updated record (event-sourcing style)
        self._jobs[job.job_id] = job
        self._append_job(job)

    def tick(
        self,
        handlers: dict[JobType, Callable[[Job], None]],
        now_ms: int | None = None,
        max_jobs: int = 3,
    ) -> None:
        now_ms = int(time.time() * 1000) if now_ms is None else now_ms
        self.state.last_tick_at_ms = now_ms

        runnable = [
            j
            for j in self._jobs.values()
            if j.status in ("queued", "failed") and (j.next_run_at_ms or 0) <= now_ms
        ]
        runnable.sort(key=lambda j: j.created_at_ms)

        ran = 0
        for job in runnable:
            if ran >= max_jobs:
                break
            handler = handlers.get(job.job_type)
            if handler is None:
                job.status = "failed"
                job.last_error = f"No handler for job_type={job.job_type}"
                self._update_job(job)
                self.state.processed_failed += 1
                self.state.last_error = job.last_error
                continue

            try:
                job.status = "running"
                self._update_job(job)

                handler(job)

                job.status = "succeeded"
                job.last_error = ""
                self._update_job(job)
                self.state.processed_ok += 1
            except Exception as e:
                job.attempts += 1
                job.status = "failed"
                tb = traceback.format_exc()
                job.last_error = f"{type(e).__name__}: {e}\n{tb}"
                # exponential-ish backoff (2s, 5s, 10s, 30s, 60s...)
                delay_s = [2, 5, 10, 30, 60, 120, 300][min(job.attempts, 6)]
                job.next_run_at_ms = now_ms + int(delay_s * 1000)
                self._update_job(job)

                self.state.processed_failed += 1
                self.state.last_error = f"{job.job_type}/{job.job_id}: {type(e).__name__}: {e}"
            finally:
                ran += 1

        self._persist_state()








