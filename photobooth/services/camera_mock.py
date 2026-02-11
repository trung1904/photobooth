"""
Mock camera for cloud deployment where no camera hardware is available.
Generates test images instead of capturing from real camera.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageFont


@dataclass(frozen=True)
class CameraStatus:
    ok: bool
    message: str


class MockCamera:
    """
    Mock camera that generates test images instead of capturing from hardware.
    Use this for cloud deployment where camera is not available.
    """

    def __init__(self, index: int, width: int, height: int):
        self.index = index
        self.width = width
        self.height = height
        self._lock = threading.Lock()
        self._preview_thread: threading.Thread | None = None
        self._preview_running = False
        self._preview_jpeg: bytes | None = None
        self._preview_updated_at = 0.0
        self._frame_counter = 0

    def _generate_test_image(self) -> Image.Image:
        """Generate a test image with pattern and timestamp."""
        img = Image.new("RGB", (self.width, self.height), color=(240, 240, 240))
        draw = ImageDraw.Draw(img)
        
        # Draw pattern
        for i in range(0, self.width, 50):
            draw.line([(i, 0), (i, self.height)], fill=(200, 200, 200), width=1)
        for i in range(0, self.height, 50):
            draw.line([(0, i), (self.width, i)], fill=(200, 200, 200), width=1)
        
        # Draw center circle
        center_x, center_y = self.width // 2, self.height // 2
        radius = min(self.width, self.height) // 4
        draw.ellipse(
            [center_x - radius, center_y - radius, center_x + radius, center_y + radius],
            fill=(100, 150, 200),
            outline=(50, 100, 150),
            width=5
        )
        
        # Draw text
        try:
            # Try to use default font
            font = ImageFont.load_default()
        except:
            font = None
        
        text = f"Mock Camera\nFrame: {self._frame_counter}\n{time.strftime('%H:%M:%S')}"
        bbox = draw.textbbox((0, 0), text, font=font) if font else (0, 0, 100, 40)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        text_x = center_x - text_width // 2
        text_y = center_y - text_height // 2
        draw.text((text_x, text_y), text, fill=(255, 255, 255), font=font)
        
        self._frame_counter += 1
        return img

    def _pil_to_jpeg_bytes(self, img: Image.Image, quality: int = 75) -> bytes:
        """Convert PIL Image to JPEG bytes."""
        from io import BytesIO
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=quality)
        return buf.getvalue()

    def start_preview(self, fps: int = 15, jpeg_quality: int = 70, max_width: int = 960) -> None:
        """Start preview thread that generates test images."""
        if self._preview_thread and self._preview_thread.is_alive():
            return
        self._preview_running = True

        def _run() -> None:
            delay = 1.0 / max(1, int(fps))
            q = int(max(30, min(jpeg_quality, 90)))
            while self._preview_running:
                try:
                    img = self._generate_test_image()
                    # Resize if needed
                    if img.width > max_width:
                        ratio = max_width / img.width
                        new_size = (max_width, int(img.height * ratio))
                        img = img.resize(new_size, Image.Resampling.LANCZOS)
                    
                    jpeg_data = self._pil_to_jpeg_bytes(img, q)
                    with self._lock:
                        self._preview_jpeg = jpeg_data
                        self._preview_updated_at = time.time()
                except Exception:
                    pass
                time.sleep(delay)

        self._preview_thread = threading.Thread(target=_run, daemon=True)
        self._preview_thread.start()

    def get_preview_jpeg(self) -> bytes | None:
        with self._lock:
            return self._preview_jpeg

    def status(self) -> CameraStatus:
        return CameraStatus(ok=True, message="Mock Camera (Cloud Mode)")

    def capture_bgr(self):
        """Capture a test image and return as BGR array (for compatibility)."""
        img = self._generate_test_image()
        # Convert PIL to BGR array (OpenCV format)
        import numpy as np
        rgb_array = np.array(img)
        # PIL uses RGB, OpenCV uses BGR
        bgr_array = rgb_array[:, :, ::-1].copy()
        return bgr_array

    def change_camera(self, new_index: int) -> bool:
        """Change camera index (no-op for mock)."""
        self.index = new_index
        return True

    def close(self) -> None:
        """Stop preview thread."""
        with self._lock:
            self._preview_running = False
        if self._preview_thread and self._preview_thread.is_alive():
            self._preview_thread.join(timeout=2.0)

