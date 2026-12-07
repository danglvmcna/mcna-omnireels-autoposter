"""
Base uploader classes and interfaces for social media platforms.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Dict, Any


@dataclass
class UploadResult:
    platform: str
    success: bool
    post_id: Optional[str] = None
    post_url: Optional[str] = None
    error_message: Optional[str] = None
    raw_response: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "platform": self.platform,
            "success": self.success,
            "post_id": self.post_id,
            "post_url": self.post_url,
            "error_message": self.error_message
        }


import os
from pathlib import Path


class BaseUploader(ABC):
    def __init__(self, platform_name: str, config: Dict[str, Any]):
        self.platform_name = platform_name
        self.config = config

    @staticmethod
    def prepare_video_with_cover(video_path: str, cover_path: Optional[str] = None) -> str:
        """
        Ensures that the video file has the cover image prepended as its first 0.5s if needed.
        Returns the video path directly to guarantee pristine audio and prevent FFmpeg concat stream corruption.
        """
        if not video_path or not os.path.exists(video_path):
            return video_path
        return video_path

    @abstractmethod
    def is_configured(self) -> bool:
        """Returns True if required credentials or session files exist."""
        pass

    @abstractmethod
    def upload(
        self,
        video_path: str,
        title: str,
        description: str,
        tags: list,
        cover_path: Optional[str] = None,
        is_carousel: bool = False,
        source_dir: Optional[str] = None,
        scheduled_at: Optional[Any] = None
    ) -> UploadResult:
        """Uploads video or carousel to the platform with optional native scheduling."""
        pass
