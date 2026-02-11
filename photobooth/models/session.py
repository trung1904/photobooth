from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal


LayoutId = Literal["2", "3", "4", "6"]
MotionMode = Literal["photo", "boomerang"]


@dataclass
class LeadData:
    name: str = ""
    email: str = ""
    phone: str = ""
    consent: bool = False


@dataclass
class Session:
    session_id: str
    created_at_ms: int
    status: Literal["new", "capturing", "review", "done"] = "new"

    capture_target: int = 10
    layout_id: LayoutId = "4"
    filter_id: str = "none"
    background_id: str = "none"
    motion_mode: MotionMode = "photo"
    motion_frames: int = 10
    motion_fps: int = 8

    lead: LeadData = field(default_factory=LeadData)

    captures: list[str] = field(default_factory=list)  # relative paths
    selected: list[str] = field(default_factory=list)  # relative paths (subset of captures)
    video_frames: dict[str, list[str]] = field(default_factory=dict)  # capture_relpath -> list of frame paths (5s video)
    overlay_path: str = ""  # relative path to overlay PNG
    final_render: str = ""  # relative path
    export_file: str = ""  # relative path
    export_gif: str = ""  # relative path
    share_url: str = ""
    cloud_urls: dict[str, str] = field(default_factory=dict)  # {"jpg": "https://...", "gif": "https://..."}

    def to_json(self) -> dict[str, Any]:
        d = asdict(self)
        return d

    @staticmethod
    def from_json(obj: dict[str, Any]) -> "Session":
        lead_obj = obj.get("lead") or {}
        lead = LeadData(**{k: lead_obj.get(k, v) for k, v in asdict(LeadData()).items()})
        s = Session(
            session_id=obj["session_id"],
            created_at_ms=int(obj["created_at_ms"]),
            status=obj.get("status", "new"),
            capture_target=int(obj.get("capture_target", 10)),
            layout_id=obj.get("layout_id", "4"),
            filter_id=obj.get("filter_id", "none"),
            background_id=obj.get("background_id", "none"),
            motion_mode=obj.get("motion_mode", "photo"),
            motion_frames=int(obj.get("motion_frames", 10)),
            motion_fps=int(obj.get("motion_fps", 8)),
            lead=lead,
            captures=list(obj.get("captures") or []),
            selected=list(obj.get("selected") or []),
            video_frames=dict(obj.get("video_frames") or {}),
            overlay_path=obj.get("overlay_path", ""),
            final_render=obj.get("final_render", ""),
            export_file=obj.get("export_file", ""),
            export_gif=obj.get("export_gif", ""),
            share_url=obj.get("share_url", ""),
            cloud_urls=dict(obj.get("cloud_urls") or {}),
        )
        return s


