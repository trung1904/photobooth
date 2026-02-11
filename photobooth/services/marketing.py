from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import requests


@dataclass(frozen=True)
class CloudUploadResult:
    public_url: str


class MarketingIntegrations:
    """
    Cloud upload, email, CRM integrations.
    Supports Cloudinary and Imgur for image hosting.
    """

    def __init__(self):
        self.cloudinary_cloud_name = os.getenv("CLOUDINARY_CLOUD_NAME", "")
        self.cloudinary_api_key = os.getenv("CLOUDINARY_API_KEY", "")
        self.cloudinary_api_secret = os.getenv("CLOUDINARY_API_SECRET", "")
        self.imgur_client_id = os.getenv("IMGUR_CLIENT_ID", "")

    def cloud_upload(self, file_path: str, meta: dict[str, Any]) -> CloudUploadResult:
        """
        Upload file to cloud storage (Cloudinary or Imgur).
        Returns public URL.
        """
        # Try Cloudinary first
        if self.cloudinary_cloud_name and self.cloudinary_api_key and self.cloudinary_api_secret:
            return self._upload_cloudinary(file_path, meta)
        
        # Fallback to Imgur
        if self.imgur_client_id:
            return self._upload_imgur(file_path, meta)
        
        raise RuntimeError(
            "cloud_upload not configured. Set CLOUDINARY_* or IMGUR_CLIENT_ID in .env"
        )

    def _upload_cloudinary(self, file_path: str, meta: dict[str, Any]) -> CloudUploadResult:
        """Upload to Cloudinary."""
        try:
            import cloudinary
            import cloudinary.uploader
        except ImportError:
            raise RuntimeError("cloudinary package not installed. Run: pip install cloudinary")
        
        cloudinary.config(
            cloud_name=self.cloudinary_cloud_name,
            api_key=self.cloudinary_api_key,
            api_secret=self.cloudinary_api_secret,
        )
        
        session_id = meta.get("session_id", "unknown")
        folder = f"photobooth/{session_id}"
        
        result = cloudinary.uploader.upload(
            file_path,
            folder=folder,
            resource_type="auto",  # auto-detect image/video
            overwrite=False,
        )
        
        return CloudUploadResult(public_url=result["secure_url"])

    def _upload_imgur(self, file_path: str, meta: dict[str, Any]) -> CloudUploadResult:
        """Upload to Imgur (anonymous, no auth required for small files)."""
        headers = {"Authorization": f"Client-ID {self.imgur_client_id}"}
        
        with open(file_path, "rb") as f:
            files = {"image": f}
            response = requests.post(
                "https://api.imgur.com/3/image",
                headers=headers,
                files=files,
                timeout=30,
            )
        
        response.raise_for_status()
        data = response.json()
        
        if not data.get("success"):
            raise RuntimeError(f"Imgur upload failed: {data.get('data', {}).get('error', 'Unknown error')}")
        
        return CloudUploadResult(public_url=data["data"]["link"])

    def send_email(self, to_email: str, subject: str, body: str, attachment_path: str) -> None:
        raise RuntimeError("send_email not configured")

    def crm_sync(self, lead: dict[str, Any], session_meta: dict[str, Any]) -> None:
        raise RuntimeError("crm_sync not configured")



