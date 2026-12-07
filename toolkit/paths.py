"""Canonical path resolvers supporting both self-contained repo assets and external C:\\MediaMCNA stores."""

from pathlib import Path
import sys
from typing import Optional


REPO_DIR = Path(__file__).resolve().parent.parent
BUNDLED_VIDEO_ENGINE = REPO_DIR / "engines" / "video"
BUNDLED_CAROUSEL_ENGINE = REPO_DIR / "engines" / "carousel"

EXTERNAL_VIDEO_ROOT = Path(r"C:\MediaMCNA\Video")
EXTERNAL_VIDEO_ENGINE = EXTERNAL_VIDEO_ROOT / "_engine"
EXTERNAL_CAROUSEL_ROOT = Path(r"C:\MediaMCNA\Carousel")
EXTERNAL_CAROUSEL_ENGINE = EXTERNAL_CAROUSEL_ROOT / "engine" / "_engine"


def ensure_repo_on_path() -> None:
    repo_str = str(REPO_DIR)
    if repo_str not in sys.path:
        sys.path.insert(0, repo_str)


def resolve_video_engine() -> Path:
    if (BUNDLED_VIDEO_ENGINE / "mcna_chrome.py").exists() and (BUNDLED_VIDEO_ENGINE / "PJS.ttf").exists():
        return BUNDLED_VIDEO_ENGINE
    if EXTERNAL_VIDEO_ENGINE.exists():
        return EXTERNAL_VIDEO_ENGINE
    raise FileNotFoundError("Video engine not found in engines/video or C:\\MediaMCNA\\Video\\_engine")


def resolve_carousel_engine() -> Path:
    if (BUNDLED_CAROUSEL_ENGINE / "layouts.py").exists() and (BUNDLED_CAROUSEL_ENGINE / "assets").exists():
        return BUNDLED_CAROUSEL_ENGINE
    if EXTERNAL_CAROUSEL_ENGINE.exists():
        return EXTERNAL_CAROUSEL_ENGINE
    raise FileNotFoundError("Carousel engine not found in engines/carousel or C:\\MediaMCNA\\Carousel\\engine\\_engine")


def resolve_prerendered_mp4(cap_name: str, extra_dir: Optional[Path] = None) -> Optional[Path]:
    filename = f"MCNA_{cap_name}_1080x1920.mp4"
    candidates = []
    if extra_dir:
        candidates.append(Path(extra_dir) / filename)
    candidates.extend([
        EXTERNAL_VIDEO_ENGINE / "out" / filename,
        BUNDLED_VIDEO_ENGINE / "out" / filename,
    ])
    for cand in candidates:
        if cand.exists() and cand.stat().st_size > 0:
            return cand
    return None
