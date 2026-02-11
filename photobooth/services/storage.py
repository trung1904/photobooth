from __future__ import annotations

import os
import time
import uuid
from dataclasses import dataclass

from photobooth.utils.fs import ensure_dir


@dataclass(frozen=True)
class SessionPaths:
    session_id: str
    session_dir: str
    captures_dir: str
    renders_dir: str
    exports_dir: str
    meta_json: str


class Storage:
    """
    Layout:
      data/
        sessions/<session_id>/
          meta.json
          captures/
          renders/
          exports/
        queue/jobs.jsonl
        queue/state.json
    """

    def __init__(self, data_dir: str):
        self.data_dir = os.path.abspath(data_dir)
        ensure_dir(self.data_dir)
        ensure_dir(self.sessions_root)
        ensure_dir(self.queue_dir)

    @property
    def sessions_root(self) -> str:
        return os.path.join(self.data_dir, "sessions")

    @property
    def queue_dir(self) -> str:
        return os.path.join(self.data_dir, "queue")

    @property
    def jobs_path(self) -> str:
        return os.path.join(self.queue_dir, "jobs.jsonl")

    @property
    def queue_state_path(self) -> str:
        return os.path.join(self.queue_dir, "state.json")

    def new_session_id(self) -> str:
        # sortable-ish id: yyyymmddHHMMSS-rand
        ts = time.strftime("%Y%m%d%H%M%S")
        return f"{ts}-{uuid.uuid4().hex[:8]}"

    def session_paths(self, session_id: str) -> SessionPaths:
        session_dir = os.path.join(self.sessions_root, session_id)
        captures_dir = ensure_dir(os.path.join(session_dir, "captures"))
        renders_dir = ensure_dir(os.path.join(session_dir, "renders"))
        exports_dir = ensure_dir(os.path.join(session_dir, "exports"))
        meta_json = os.path.join(session_dir, "meta.json")
        ensure_dir(session_dir)
        return SessionPaths(
            session_id=session_id,
            session_dir=session_dir,
            captures_dir=captures_dir,
            renders_dir=renders_dir,
            exports_dir=exports_dir,
            meta_json=meta_json,
        )








