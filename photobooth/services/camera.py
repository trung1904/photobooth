from __future__ import annotations

import threading
import time
from dataclasses import dataclass

import cv2


@dataclass(frozen=True)
class CameraStatus:
    ok: bool
    message: str


@dataclass(frozen=True)
class CameraInfo:
    index: int
    name: str
    available: bool


def list_available_cameras(max_check: int = 10) -> list[CameraInfo]:
    """
    List all available cameras by trying to open each index.
    Returns list of CameraInfo with index, name, and availability.
    """
    cameras = []
    for i in range(max_check):
        try:
            cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
            if cap.isOpened():
                # Try to get camera name (may not work on all systems)
                name = f"Camera {i}"
                try:
                    # Some backends support getting camera name
                    backend_name = cap.getBackendName()
                    name = f"Camera {i} ({backend_name})"
                except Exception:
                    pass
                
                # Test if we can actually read from it
                ret, _ = cap.read()
                available = ret
                cap.release()
                
                cameras.append(CameraInfo(
                    index=i,
                    name=name,
                    available=available
                ))
            else:
                cap.release()
        except Exception:
            pass
    
    return cameras


class Camera:
    """
    Thread-safe webcam camera wrapper using OpenCV.
    For DSLR/SDK: replace implementation but keep same interface.
    """

    def __init__(self, index: int, width: int, height: int):
        self.index = index
        self.width = width
        self.height = height
        self._lock = threading.Lock()
        self._cap: cv2.VideoCapture | None = None
        self._last_ok_at = 0.0
        self._preview_thread: threading.Thread | None = None
        self._preview_running = False
        self._preview_jpeg: bytes | None = None
        self._preview_updated_at = 0.0

    def change_camera(self, new_index: int) -> bool:
        """
        Change to a different camera index.
        Closes current camera and opens new one.
        Returns True if successful, False otherwise.
        """
        # Stop preview if running (outside lock to avoid deadlock)
        was_previewing = False
        with self._lock:
            was_previewing = self._preview_running
            if was_previewing:
                self._preview_running = False
        
        # Wait for preview thread to finish
        if was_previewing and self._preview_thread and self._preview_thread.is_alive():
            self._preview_thread.join(timeout=2.0)
        
        with self._lock:
            # Close current camera
            if self._cap is not None:
                try:
                    self._cap.release()
                except Exception:
                    pass
                self._cap = None
            
            # Try to open new camera
            old_index = self.index
            self.index = new_index
            try:
                cap = cv2.VideoCapture(self.index, cv2.CAP_DSHOW)
                if not cap.isOpened():
                    self.index = old_index
                    return False
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
                self._cap = cap
            except Exception:
                self.index = old_index
                return False
        
        # Restart preview if it was running (after lock is released)
        # Note: Preview will be restarted automatically when needed via start_preview()
        
        return True

    def start_preview(self, fps: int = 15, jpeg_quality: int = 70, max_width: int = 960) -> None:
        """
        Continuously grabs frames and stores the latest JPEG in memory for low-latency live view.
        """
        if self._preview_thread and self._preview_thread.is_alive():
            return
        self._preview_running = True

        def _run() -> None:
            delay = 1.0 / max(1, int(fps))
            q = int(max(30, min(jpeg_quality, 90)))
            while self._preview_running:
                try:
                    frame = self.capture_bgr()
                    h, w = frame.shape[:2]
                    if w > max_width:
                        scale = max_width / float(w)
                        frame = cv2.resize(frame, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
                    ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), q])
                    if ok:
                        with self._lock:
                            self._preview_jpeg = buf.tobytes()
                            self._preview_updated_at = time.time()
                except Exception:
                    # swallow errors; status() will reflect issues
                    pass
                time.sleep(delay)

        self._preview_thread = threading.Thread(target=_run, daemon=True)
        self._preview_thread.start()

    def get_preview_jpeg(self) -> bytes | None:
        with self._lock:
            return self._preview_jpeg

    def _ensure_open(self) -> cv2.VideoCapture:
        if self._cap is not None and self._cap.isOpened():
            return self._cap
        # Close old capture if exists but not opened
        if self._cap is not None:
            try:
                self._cap.release()
            except Exception:
                pass
        cap = cv2.VideoCapture(self.index, cv2.CAP_DSHOW)
        if not cap.isOpened():
            raise RuntimeError(f"Failed to open camera {self.index}")
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self._cap = cap
        return cap

    def status(self) -> CameraStatus:
        with self._lock:
            cap = self._ensure_open()
            if not cap.isOpened():
                return CameraStatus(False, "Camera not opened")
            # lightweight probe: try grab
            ok = cap.grab()
            if ok:
                self._last_ok_at = time.time()
                return CameraStatus(True, "OK")
            return CameraStatus(False, "Camera grab failed")

    def capture_bgr(self):
        with self._lock:
            cap = self._ensure_open()
            if not cap.isOpened():
                raise RuntimeError("Camera not opened")
            ok, frame = cap.read()
            if not ok or frame is None:
                raise RuntimeError("Camera read failed")
            self._last_ok_at = time.time()
            return frame

    def close(self) -> None:
        """Stop preview thread and release camera."""
        with self._lock:
            self._preview_running = False
            if self._cap is not None:
                try:
                    self._cap.release()
                except Exception:
                    pass
                finally:
                    self._cap = None
        # Wait for preview thread to finish (with timeout)
        if self._preview_thread and self._preview_thread.is_alive():
            self._preview_thread.join(timeout=2.0)


