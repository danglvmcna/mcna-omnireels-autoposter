"""Validation helpers for schedules, media streams, covers, and carousel slides."""

from datetime import datetime
import json
from pathlib import Path
import sys
from typing import List, Optional, Tuple
from PIL import Image

_REPO_DIR = str(Path(__file__).resolve().parent.parent)
if _REPO_DIR not in sys.path:
    sys.path.insert(0, _REPO_DIR)

from toolkit.paths import ensure_repo_on_path

ensure_repo_on_path()
from core.media_processor import MediaProcessor


def validate_schedule_time(
    scheduled_at: datetime,
    now: Optional[datetime] = None,
    min_lead_minutes: int = 25,
) -> Tuple[bool, str]:
    """Ensures scheduled_at is safely in the future to prevent immediate posting or platform rejection."""
    ref_now = now or datetime.now(scheduled_at.tzinfo)
    delta_minutes = (scheduled_at - ref_now).total_seconds() / 60.0
    if delta_minutes <= 0:
        return False, f"Scheduled time {scheduled_at} is in the past relative to {ref_now}"
    if delta_minutes < min_lead_minutes:
        return (
            False,
            f"Lead time {delta_minutes:.1f}m is below safe buffer ({min_lead_minutes}m required for TikTok >=15m & Meta >=20m)",
        )
    return True, f"Valid schedule (+{delta_minutes:.0f}m lead time)"


def validate_video_package(folder: Path, cap_name: str, check_mp4_streams: bool = True) -> List[str]:
    """Validates a produced video folder and returns a list of errors (empty means valid)."""
    errors: List[str] = []
    folder = Path(folder)
    if not folder.is_dir():
        return [f"Missing video folder: {folder}"]

    cover = folder / "cover.png"
    if not cover.exists():
        errors.append(f"Missing cover.png in {folder}")
    else:
        with Image.open(cover) as im:
            if im.size != (1080, 1920):
                errors.append(f"cover.png size mismatch in {folder}: {im.size}, expected (1080, 1920)")

    for req in ("meta.json", "caption.md", "schedule.txt"):
        p = folder / req
        if not p.exists() or p.stat().st_size == 0:
            errors.append(f"Missing or empty {req} in {folder}")

    mp4 = folder / f"MCNA_{cap_name}_1080x1920.mp4"
    if not mp4.exists() or mp4.stat().st_size == 0:
        errors.append(f"Missing MP4 {mp4.name} in {folder}")
    elif check_mp4_streams:
        try:
            info = MediaProcessor().get_media_info(str(mp4))
            if not info.get("has_video"):
                errors.append(f"MP4 has no video stream: {mp4}")
            if (info.get("width"), info.get("height")) != (1080, 1920):
                errors.append(f"MP4 resolution {info.get('width')}x{info.get('height')} != 1080x1920: {mp4}")
            if info.get("duration", 0.0) < 10.0:
                errors.append(f"MP4 duration too short ({info.get('duration')}s): {mp4}")
        except Exception as exc:
            errors.append(f"FFmpeg inspection failed for {mp4}: {exc}")

    return errors


def validate_carousel_package(folder: Path, expected_slides: int = 8) -> List[str]:
    """Validates a generated 3:4 photo carousel folder and returns any errors."""
    errors: List[str] = []
    folder = Path(folder)
    if not folder.is_dir():
        return [f"Missing carousel folder: {folder}"]

    for idx in range(1, expected_slides + 1):
        slide = folder / f"{idx}.png"
        if not slide.exists() or slide.stat().st_size == 0:
            errors.append(f"Missing slide {idx}.png in {folder}")
        else:
            with Image.open(slide) as im:
                if im.size != (1080, 1440):
                    errors.append(f"Slide {idx}.png size {im.size} != expected (1080, 1440) in {folder}")

    for req in ("caption.txt", "meta.json"):
        p = folder / req
        if not p.exists() or p.stat().st_size == 0:
            errors.append(f"Missing or empty {req} in {folder}")

    meta_p = folder / "meta.json"
    if meta_p.exists():
        try:
            meta = json.loads(meta_p.read_text(encoding="utf-8"))
            if not meta.get("title"):
                errors.append(f"meta.json missing 'title' in {folder}")
        except Exception as exc:
            errors.append(f"Invalid meta.json in {folder}: {exc}")

    return errors
