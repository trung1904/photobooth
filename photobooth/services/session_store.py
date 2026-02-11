from __future__ import annotations

import os
import time
from dataclasses import asdict

from photobooth.models.session import Session
from photobooth.services.storage import Storage
from photobooth.utils.fs import atomic_write_json, ensure_dir


class SessionStore:
    def __init__(self, storage: Storage):
        self.storage = storage

    def create(self) -> Session:
        session_id = self.storage.new_session_id()
        now_ms = int(time.time() * 1000)
        s = Session(session_id=session_id, created_at_ms=now_ms)
        self.save(s)
        return s

    def load(self, session_id: str) -> Session:
        paths = self.storage.session_paths(session_id)
        if not os.path.exists(paths.meta_json):
            raise FileNotFoundError(paths.meta_json)
        import json

        with open(paths.meta_json, "r", encoding="utf-8") as f:
            obj = json.load(f)
        return Session.from_json(obj)

    def save(self, session: Session) -> None:
        paths = self.storage.session_paths(session.session_id)
        ensure_dir(paths.session_dir)
        atomic_write_json(paths.meta_json, session.to_json())








