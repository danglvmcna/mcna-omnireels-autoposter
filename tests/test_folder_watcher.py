"""
Unit tests for FolderWatcher and Job Queue lifecycle.
"""

import json
from pathlib import Path
import shutil
import unittest
from PIL import Image

from core.database import init_db, SessionLocal, PostJob
from core.folder_watcher import FolderWatcher
from core.media_processor import MediaProcessor


class TestFolderWatcher(unittest.TestCase):
    def setUp(self):
        self.base_dir = Path(__file__).resolve().parent.parent
        self.test_carousel_dir = self.base_dir / "input" / "carousels" / "test_tour_vietnam"
        self.test_carousel_dir.mkdir(parents=True, exist_ok=True)
        init_db()

        # Create dummy images
        for i in range(1, 4):
            img = Image.new("RGB", (720, 1280), (i * 40, 100, 150))
            img.save(self.test_carousel_dir / f"slide_{i}.jpg")

        # Create cover
        cover = Image.new("RGB", (1080, 1920), (200, 50, 80))
        cover.save(self.test_carousel_dir / "cover.jpg")

        # Create dummy audio
        proc = MediaProcessor()
        proc.run_ffmpeg([
            "-f", "lavfi",
            "-i", "sine=frequency=500:duration=4",
            str(self.test_carousel_dir / "music.wav")
        ])

        # Create metadata.json
        meta = {
            "title": "Du Lịch Việt Nam Đẹp Nhất 2026",
            "description": "Khám phá các địa điểm du lịch tuyệt đẹp tại Việt Nam #dulich #vietnam #travel",
            "tags": ["#dulich", "#vietnam", "#fyp", "#shorts"],
            "platforms": ["tiktok", "youtube", "facebook"]
        }
        with open(self.test_carousel_dir / "meta.json", "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False)

    def tearDown(self):
        if self.test_carousel_dir.exists():
            shutil.rmtree(self.test_carousel_dir, ignore_errors=True)

    def test_scan_and_queue_carousel(self):
        watcher = FolderWatcher()
        jobs = watcher.scan_all()
        self.assertTrue(len(jobs) >= 1)

        db = SessionLocal()
        try:
            job = db.query(PostJob).filter(PostJob.title == "Du Lịch Việt Nam Đẹp Nhất 2026").first()
            self.assertIsNotNone(job)
            self.assertEqual(job.media_type, "carousel")
            self.assertTrue(Path(job.video_path).exists(), f"Rendered video should exist: {job.video_path}")
            self.assertTrue(Path(job.cover_path).exists(), f"Cover path should exist: {job.cover_path}")
            self.assertEqual(job.status, "pending")
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
