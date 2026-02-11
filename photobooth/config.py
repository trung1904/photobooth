from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    secret_key: str
    base_url: str
    data_dir: str
    assets_dir: str

    camera_index: int
    camera_width: int
    camera_height: int

    queue_tick_seconds: float

    # Stubs for "marketing integrations"
    email_enabled: bool
    crm_enabled: bool
    cloud_upload_enabled: bool


def load_config() -> Config:
    data_dir = os.path.abspath(os.getenv("PHOTOBOOTH_DATA_DIR", "data"))
    assets_dir = os.path.abspath(os.getenv("PHOTOBOOTH_ASSETS_DIR", "assets"))
    return Config(
        secret_key=os.getenv("PHOTOBOOTH_SECRET_KEY", "dev-secret-change-me"),
        base_url=os.getenv("PHOTOBOOTH_BASE_URL", "http://127.0.0.1:5000"),
        data_dir=data_dir,
        assets_dir=assets_dir,
        camera_index=int(os.getenv("PHOTOBOOTH_CAMERA_INDEX", "0")),
        camera_width=int(os.getenv("PHOTOBOOTH_CAMERA_WIDTH", "1280")),
        camera_height=int(os.getenv("PHOTOBOOTH_CAMERA_HEIGHT", "720")),
        queue_tick_seconds=float(os.getenv("PHOTOBOOTH_QUEUE_TICK_SECONDS", "2.0")),
        email_enabled=os.getenv("PHOTOBOOTH_EMAIL_ENABLED", "0") == "1",
        crm_enabled=os.getenv("PHOTOBOOTH_CRM_ENABLED", "0") == "1",
        cloud_upload_enabled=os.getenv("PHOTOBOOTH_CLOUD_UPLOAD_ENABLED", "0") == "1",
    )








