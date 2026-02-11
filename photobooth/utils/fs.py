from __future__ import annotations

import json
import os
import shutil
import tempfile
from typing import Any


def ensure_dir(path: str) -> str:
    os.makedirs(path, exist_ok=True)
    return path


def atomic_write_text(path: str, content: str, encoding: str = "utf-8") -> None:
    parent = os.path.dirname(os.path.abspath(path))
    ensure_dir(parent)
    fd, tmp_path = tempfile.mkstemp(prefix=".tmp-", dir=parent, text=True)
    try:
        with os.fdopen(fd, "w", encoding=encoding, newline="\n") as f:
            f.write(content)
        os.replace(tmp_path, path)
    finally:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except OSError:
            pass


def atomic_write_json(path: str, obj: Any) -> None:
    atomic_write_text(path, json.dumps(obj, ensure_ascii=False, indent=2))


def safe_copy(src: str, dst: str) -> None:
    ensure_dir(os.path.dirname(os.path.abspath(dst)))
    shutil.copy2(src, dst)








