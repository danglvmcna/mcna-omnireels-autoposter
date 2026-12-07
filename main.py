"""
Main entry point for OmniReels AutoPoster.
Launches the Web Dashboard and background Folder Watcher & Scheduler.
"""

import logging
import os
from pathlib import Path
import sys
import uvicorn

from core.database import init_db

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger("main")


def ensure_directories():
    base = Path(__file__).resolve().parent
    dirs = [
        base / "config",
        base / "data" / "rendered",
        base / "data" / "sessions",
        base / "data" / "uploads",
        base / "input" / "videos",
        base / "input" / "carousels",
        base / "input" / "audio_library",
        base / "processed",
        base / "failed"
    ]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
    logger.info("Đã khởi tạo đầy đủ cấu trúc thư mục.")


def main():
    ensure_directories()
    init_db()

    print("\n" + "=" * 70)
    print("      🚀 OMNIREELS AUTOPOSTER - HỆ THỐNG ĐĂNG VIDEO ĐA NỀN TẢNG")
    print("=" * 70)
    print(" • TikTok (Video & Photo Carousel có BGM + Cover)")
    print(" • YouTube Shorts (API v3 Resumable + Custom Thumbnail)")
    print(" • Facebook Reels (Meta Graph API)")
    print("-" * 70)
    print(" 🌐 Web Dashboard: http://127.0.0.1:8000")
    print(" 📂 Thư mục video:  input/videos/")
    print(" 📂 Thư mục carousel: input/carousels/")
    print(" 📂 Kho nhạc nền:   input/audio_library/")
    print("=" * 70 + "\n")

    uvicorn.run("web.app:app", host="127.0.0.1", port=8000, reload=False)


if __name__ == "__main__":
    main()
