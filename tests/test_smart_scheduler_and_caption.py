"""
Unit tests for caption reading, cover detection, trending BGM, and scheduling.
"""

from datetime import datetime
import json
from pathlib import Path
import shutil
import unittest
from PIL import Image

from core.database import init_db, SessionLocal, PostJob
from core.folder_watcher import FolderWatcher


class TestSmartFeatures(unittest.TestCase):
    def setUp(self):
        self.base_dir = Path(__file__).resolve().parent.parent
        self.test_dir = self.base_dir / "input" / "videos" / "test_smart_post"
        self.test_dir.mkdir(parents=True, exist_ok=True)
        init_db()

        # 1. Create dummy video file
        dummy_v = self.test_dir / "clip.mp4"
        with open(dummy_v, "wb") as f:
            f.write(b"0" * 1024)

        # 2. Create cover image with custom name 'bia_thumbnail.jpg'
        cover = Image.new("RGB", (720, 1280), (220, 38, 38))
        cover.save(self.test_dir / "bia_thumbnail.jpg")

        # 3. Create caption file 'noidung.txt' in Vietnamese with hashtags
        caption_content = (
            "Bí kíp làm giàu tuổi 20 cực kỳ đơn giản\n\n"
            "Hãy bắt đầu quản lý tài chính cá nhân ngay từ hôm nay để đạt tự do tài chính sớm nhé các bạn!\n"
            "#taichinh #kinhdoanh #khoinghiep #fyp #trending"
        )
        (self.test_dir / "noidung.txt").write_text(caption_content, encoding="utf-8")

        # 4. Create schedule file 'schedule.txt' with relative offset
        (self.test_dir / "schedule.txt").write_text("+45m", encoding="utf-8")

    def tearDown(self):
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_smart_metadata_cover_and_schedule(self):
        watcher = FolderWatcher()
        meta = watcher._parse_metadata(self.test_dir, default_title="Fallback Title")

        # 1. Test Title from line 1 of noidung.txt
        self.assertEqual(meta["title"], "Bí kíp làm giàu tuổi 20 cực kỳ đơn giản")

        # 2. Test Description full text
        self.assertIn("Hãy bắt đầu quản lý tài chính cá nhân", meta["description"])

        # 3. Test Hashtags auto-extracted
        self.assertIn("#taichinh", meta["tags"])
        self.assertIn("#kinhdoanh", meta["tags"])
        self.assertIn("#khoinghiep", meta["tags"])

        # 4. Test Schedule from schedule.txt (+45m)
        self.assertIsNotNone(meta["scheduled_at"])
        delta_seconds = (meta["scheduled_at"] - datetime.now()).total_seconds()
        # Should be around 45 minutes (2700s)
        self.assertAlmostEqual(delta_seconds, 2700, delta=60)

        # 5. Test Cover detection
        cover_found = watcher._detect_cover_image(self.test_dir)
        self.assertIsNotNone(cover_found)
        self.assertIn("bia_thumbnail.jpg", cover_found)

    def test_markdown_caption_and_natural_sort(self):
        mcna_dir = self.base_dir / "input" / "carousels" / "test_mcna_carousel"
        mcna_dir.mkdir(parents=True, exist_ok=True)
        try:
            # Create 1.png to 8.png plus 10.png
            for i in range(1, 11):
                Image.new("RGB", (100, 100), (i * 10, i * 10, i * 10)).save(mcna_dir / f"{i}.png")

            # Create caption.md with markdown header and hashtags
            md_content = (
                "# Webhook lag 1 giây, khách nhận liền 2 email giống hệt? 😱\n\n"
                "AI Agent tự động trả lời email nhưng webhook retry...\n"
                "#MCNA #AIAutomation #AIAgent #LearnOnTikTok"
            )
            (mcna_dir / "caption.md").write_text(md_content, encoding="utf-8")

            watcher = FolderWatcher()
            meta = watcher._parse_metadata(mcna_dir, default_title="Fallback")

            # Title strips '#' and takes first line
            self.assertEqual(meta["title"], "Webhook lag 1 giây, khách nhận liền 2 email giống hệt? 😱")
            self.assertIn("#MCNA", meta["tags"])
            self.assertIn("#LearnOnTikTok", meta["tags"])

            # Cover detection should pick 1.png
            cover = watcher._detect_cover_image(mcna_dir)
            self.assertIsNotNone(cover)
            self.assertTrue(cover.endswith("1.png"))

            # Natural sort test
            from core.folder_watcher import natural_sort_key
            sorted_files = [f.name for f in sorted(mcna_dir.iterdir(), key=natural_sort_key) if f.suffix == ".png"]
            self.assertEqual(sorted_files, ["1.png", "2.png", "3.png", "4.png", "5.png", "6.png", "7.png", "8.png", "9.png", "10.png"])

        finally:
            if mcna_dir.exists():
                shutil.rmtree(mcna_dir, ignore_errors=True)

    def test_platform_specific_markdown_captions(self):
        from core.publisher import Publisher
        plat_dir = self.base_dir / "input" / "videos" / "test_plat_captions"
        plat_dir.mkdir(parents=True, exist_ok=True)
        try:
            (plat_dir / "caption_starschema_tiktok.md").write_text("# TikTok Star Schema\nBí kíp SQL ngắn gọn #TikTokViral", encoding="utf-8")
            (plat_dir / "caption_starschema_youtube.md").write_text("# YouTube Shorts Schema\nGiải thích chi tiết Star Schema #Shorts #Data", encoding="utf-8")
            (plat_dir / "caption_starschema_facebook.md").write_text("# Facebook Reels Schema\nXem ngay video trực quan #Reels", encoding="utf-8")

            pub = Publisher()
            tt_title, tt_desc, tt_tags = pub._get_platform_content(str(plat_dir), "tiktok", "Def Title", "Def Desc", ["#default"])
            self.assertEqual(tt_title, "TikTok Star Schema")
            self.assertIn("#TikTokViral", tt_tags)

            yt_title, yt_desc, yt_tags = pub._get_platform_content(str(plat_dir), "youtube", "Def Title", "Def Desc", ["#default"])
            self.assertEqual(yt_title, "YouTube Shorts Schema")
            self.assertIn("#Shorts", yt_tags)

            fb_title, fb_desc, fb_tags = pub._get_platform_content(str(plat_dir), "facebook", "Def Title", "Def Desc", ["#default"])
            self.assertEqual(fb_title, "Facebook Reels Schema")
            self.assertIn("#Reels", fb_tags)
        finally:
            if plat_dir.exists():
                shutil.rmtree(plat_dir, ignore_errors=True)

    def test_trending_audio_for_carousel(self):
        carousel_dir = self.base_dir / "input" / "carousels" / "test_carousel_trend"
        carousel_dir.mkdir(parents=True, exist_ok=True)
        try:
            # 2 images
            Image.new("RGB", (720, 1280), (100, 100, 200)).save(carousel_dir / "01.jpg")
            Image.new("RGB", (720, 1280), (150, 100, 200)).save(carousel_dir / "02.jpg")

            watcher = FolderWatcher()
            # Detect audio when no local audio is provided
            audio = watcher._detect_audio_file(carousel_dir, require_trending=True)
            self.assertIsNotNone(audio, "Should automatically pick a trending track from trending music library")
            self.assertIn("trending", audio.lower())
        finally:
            if carousel_dir.exists():
                shutil.rmtree(carousel_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()

