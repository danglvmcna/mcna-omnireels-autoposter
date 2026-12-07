"""Integration and negative tests for the packaged MCNA toolkit (engines, covers, carousels, validators)."""

from datetime import datetime, timedelta
import json
from pathlib import Path
import shutil
import unittest

from toolkit.build_week import build_carousel_item, build_video_item, _load_carousel_engine
from toolkit.paths import REPO_DIR, resolve_carousel_engine, resolve_video_engine
from toolkit.preflight_check import run_preflight
from toolkit.validators import validate_schedule_time


class TestPackagedToolkit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = REPO_DIR / "tests" / "test_scratch_toolkit"
        cls.scratch.mkdir(parents=True, exist_ok=True)
        cls.manifest_path = REPO_DIR / "toolkit" / "templates" / "week_manifest.example.json"
        cls.manifest = json.loads(cls.manifest_path.read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        if cls.scratch.exists():
            shutil.rmtree(cls.scratch, ignore_errors=True)

    def test_01_bundled_engines_and_preflight(self):
        v_dir = resolve_video_engine()
        c_dir = resolve_carousel_engine()
        self.assertTrue((v_dir / "mcna_chrome.py").exists())
        self.assertTrue((v_dir / "PJS.ttf").exists())
        self.assertTrue((c_dir / "layouts.py").exists())
        self.assertTrue((c_dir / "assets" / "fonts" / "Inter-900.ttf").exists())

        pre = run_preflight()
        self.assertTrue(pre["all_ok"], f"Preflight failed: {pre['checks']}")

    def test_02_schedule_guard_negative_testing(self):
        now = datetime(2026, 12, 7, 10, 0, 0)
        ok_past, _ = validate_schedule_time(now - timedelta(minutes=5), now=now)
        self.assertFalse(ok_past, "Past timestamps must be blocked")

        ok_too_soon, _ = validate_schedule_time(now + timedelta(minutes=10), now=now, min_lead_minutes=25)
        self.assertFalse(ok_too_soon, "Lead times < 25m must be blocked")

        ok_valid, _ = validate_schedule_time(now + timedelta(minutes=30), now=now, min_lead_minutes=25)
        self.assertTrue(ok_valid, "Lead time >= 25m should pass")

    def test_03_build_carousel_from_manifest(self):
        layouts, tok_map = _load_carousel_engine()
        item = self.manifest["items"][0]
        car_root = self.scratch / "carousel_out"
        errors = build_carousel_item(item, car_root, layouts, tok_map)
        self.assertEqual(errors, [], f"Carousel build/validation errors: {errors}")

    def test_04_build_video_package_from_manifest(self):
        from core.cover_generator import CoverGenerator

        item = self.manifest["items"][0]
        vid_root = self.scratch / "video_out"
        cg = CoverGenerator()
        self.assertEqual(cg.engine_dir, REPO_DIR / "engines" / "video")
        errors = build_video_item(item, vid_root, cg, prerendered_dir=None, render_missing=True)
        self.assertEqual(errors, [], f"Video build/validation errors: {errors}")


if __name__ == "__main__":
    unittest.main()
