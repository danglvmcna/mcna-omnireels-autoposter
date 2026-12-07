"""
Automated unit and integration tests for OmniReels AutoPoster media processing engine.
"""

import os
from pathlib import Path
import shutil
import unittest
from PIL import Image, ImageDraw

from core.database import init_db, SessionLocal, PostJob
from core.media_processor import MediaProcessor
from core.folder_watcher import FolderWatcher


class TestMediaPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_dir = Path(__file__).resolve().parent / "test_scratch"
        cls.test_dir.mkdir(parents=True, exist_ok=True)
        cls.proc = MediaProcessor()
        init_db()

        # Generate sample images
        cls.img1 = cls.test_dir / "slide1.jpg"
        cls.img2 = cls.test_dir / "slide2.jpg"
        cls.cover = cls.test_dir / "cover.jpg"

        cls._create_dummy_image(cls.img1, "SLIDE 1", (720, 1280), (34, 197, 94))
        cls._create_dummy_image(cls.img2, "SLIDE 2", (800, 600), (59, 130, 246))
        cls._create_dummy_image(cls.cover, "COVER CARD", (1080, 1920), (236, 72, 153))

        # Generate 3-second sample audio wav using ffmpeg
        cls.audio = cls.test_dir / "test_bgm.wav"
        cls.proc.run_ffmpeg([
            "-f", "lavfi",
            "-i", "sine=frequency=440:duration=3",
            str(cls.audio)
        ])

    @classmethod
    def tearDownClass(cls):
        if cls.test_dir.exists():
            shutil.rmtree(cls.test_dir, ignore_errors=True)

    @staticmethod
    def _create_dummy_image(path: Path, text: str, size=(720, 1280), bg_color=(50, 50, 50)):
        img = Image.new("RGB", size, bg_color)
        draw = ImageDraw.Draw(img)
        draw.text((size[0] // 3, size[1] // 2), text, fill=(255, 255, 255))
        img.save(path)

    def test_01_ffmpeg_detection(self):
        exe = self.proc.ensure_ffmpeg()
        self.assertTrue(os.path.exists(exe), f"FFmpeg exe should exist: {exe}")

    def test_02_normalize_vertical_image(self):
        out_img = str(self.test_dir / "norm.jpg")
        self.proc.normalize_image_to_vertical(str(self.img2), out_img, (1080, 1920), blur_background=True)
        self.assertTrue(os.path.exists(out_img))
        with Image.open(out_img) as im:
            self.assertEqual(im.size, (1080, 1920))

    def test_03_generate_carousel_video(self):
        out_video = str(self.test_dir / "carousel_result.mp4")
        self.proc.generate_carousel_video(
            image_paths=[str(self.img1), str(self.img2)],
            audio_path=str(self.audio),
            cover_path=str(self.cover),
            output_path=out_video,
            duration_per_slide=2.0
        )
        self.assertTrue(os.path.exists(out_video))
        info = self.proc.get_media_info(out_video)
        self.assertTrue(info["has_video"], "Output should contain video stream")
        self.assertTrue(info["has_audio"], "Output should contain audio stream")
        # 3 slides (cover + 2 slides) * 2.0s = 6.0s
        self.assertAlmostEqual(info["duration"], 6.0, delta=1.0)
        self.assertEqual(info["width"], 1080)
        self.assertEqual(info["height"], 1920)

    def test_04_prepend_cover_frame(self):
        base_video = str(self.test_dir / "carousel_result.mp4")
        out_covered = str(self.test_dir / "video_with_cover.mp4")
        self.proc.prepend_cover_frame(
            video_path=base_video,
            cover_path=str(self.cover),
            output_path=out_covered,
            duration=0.5
        )
        self.assertTrue(os.path.exists(out_covered))
        info = self.proc.get_media_info(out_covered)
        self.assertTrue(info["has_video"])

    def test_05_mix_background_music(self):
        base_video = str(self.test_dir / "carousel_result.mp4")
        out_mixed = str(self.test_dir / "video_mixed.mp4")
        self.proc.mix_background_music(
            video_path=base_video,
            bgm_path=str(self.audio),
            output_path=out_mixed,
            bgm_volume=0.3
        )
        self.assertTrue(os.path.exists(out_mixed))
        info = self.proc.get_media_info(out_mixed)
        self.assertTrue(info["has_audio"])


if __name__ == "__main__":
    unittest.main()
