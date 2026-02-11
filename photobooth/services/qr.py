from __future__ import annotations

import os

import qrcode
from qrcode.constants import ERROR_CORRECT_M

from photobooth.utils.fs import ensure_dir


class QRService:
    def make_png(self, data: str, out_path: str, size: int = 10, border: int = 4) -> str:
        """
        Generate QR code PNG with better settings for mobile scanning.
        
        Args:
            data: URL or text to encode
            out_path: Output file path
            size: Box size (pixels per module, default 10)
            border: Border size in boxes (default 4, minimum for reliable scanning)
        """
        ensure_dir(os.path.dirname(os.path.abspath(out_path)))
        
        # Create QR code with high error correction and proper border
        qr = qrcode.QRCode(
            version=1,  # Auto-detect version based on data
            error_correction=ERROR_CORRECT_M,  # Medium error correction (~15%)
            box_size=size,
            border=border,  # Minimum 4 for reliable scanning
        )
        qr.add_data(data)
        qr.make(fit=True)
        
        # Create image with high contrast (black on white)
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Ensure minimum size for mobile scanning (at least 200x200px)
        min_size = 200
        if img.size[0] < min_size or img.size[1] < min_size:
            scale = min_size / min(img.size[0], img.size[1])
            new_size = (int(img.size[0] * scale), int(img.size[1] * scale))
            img = img.resize(new_size, resample=0)  # 0 = NEAREST for QR codes
        
        img.save(out_path, format="PNG", optimize=False)
        return out_path



