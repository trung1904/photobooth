from __future__ import annotations

import os
from typing import Literal

from PIL import Image, ImageEnhance, ImageOps

from photobooth.utils.fs import ensure_dir


def bgr_to_pil(frame_bgr) -> Image.Image:
    # keep cv2 import local to avoid import-time errors in environments w/out it
    import cv2

    rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    return Image.fromarray(rgb)


def apply_filter(img: Image.Image, filter_id: str) -> Image.Image:
    if filter_id == "bw":
        return ImageOps.grayscale(img).convert("RGB")
    if filter_id == "warm":
        # simple warm tone: boost red, slightly reduce blue
        r, g, b = img.split()
        r = ImageEnhance.Brightness(r).enhance(1.08)
        b = ImageEnhance.Brightness(b).enhance(0.94)
        return Image.merge("RGB", (r, g, b))
    return img


def composite_layout(
    photos: list[Image.Image],
    layout_id: str,
    overlay_path: str | None = None,
    canvas_size: tuple[int, int] = (1240, 1800),
) -> Image.Image:
    w, h = canvas_size
    canvas = Image.new("RGB", (w, h), (245, 245, 245))

    n = max(1, min(len(photos), 6))

    # basic grid layout depending on photo count
    if n == 1:
        img = ImageOps.contain(photos[0], (w - 80, h - 80))
        x = (w - img.width) // 2
        y = (h - img.height) // 2
        canvas.paste(img, (x, y))
    else:
        if n == 2:
            cols, rows = 1, 2  # Xếp dọc từ trên xuống
        elif n == 3:
            cols, rows = 3, 1
        elif n == 4:
            cols, rows = 2, 2
        elif n == 6:
            cols, rows = 3, 2
        else:
            cols = min(3, n)
            rows = (n + cols - 1) // cols

        pad = 48
        gap = 16
        slot_w = (w - pad * 2 - gap * (cols - 1)) // cols
        slot_h = (h - pad * 2 - gap * (rows - 1)) // rows

        idx = 0
        for r in range(rows):
            for c in range(cols):
                if idx >= n:
                    break
                img = ImageOps.fit(photos[idx], (slot_w, slot_h), method=Image.Resampling.LANCZOS)
                x = pad + c * (slot_w + gap)
                y = pad + r * (slot_h + gap)
                canvas.paste(img, (x, y))
                idx += 1

    if overlay_path and os.path.exists(overlay_path):
        overlay = Image.open(overlay_path).convert("RGBA")
        overlay = overlay.resize((w, h), Image.Resampling.LANCZOS)
        canvas_rgba = canvas.convert("RGBA")
        canvas_rgba.alpha_composite(overlay)
        canvas = canvas_rgba.convert("RGB")

    return canvas


def save_jpg(img: Image.Image, out_path: str, quality: int = 92) -> str:
    ensure_dir(os.path.dirname(os.path.abspath(out_path)))
    img.save(out_path, format="JPEG", quality=quality, optimize=True)
    return out_path


