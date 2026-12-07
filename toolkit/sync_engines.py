"""Synchronize Video & Carousel engines and brand assets between C:\\MediaMCNA and bundled engines/."""

import argparse
from pathlib import Path
import shutil


REPO_DIR = Path(__file__).resolve().parent.parent
DEFAULT_VIDEO_SRC = Path(r"C:\MediaMCNA\Video\_engine")
DEFAULT_CAROUSEL_SRC = Path(r"C:\MediaMCNA\Carousel\engine\_engine")


def sync_engines(video_src: Path = DEFAULT_VIDEO_SRC, carousel_src: Path = DEFAULT_CAROUSEL_SRC) -> dict:
    vid_dst = REPO_DIR / "engines" / "video"
    car_dst = REPO_DIR / "engines" / "carousel"
    vid_dst.mkdir(parents=True, exist_ok=True)
    car_dst.mkdir(parents=True, exist_ok=True)

    copied_video = 0
    if video_src.exists():
        vid_files = [
            "mcna_chrome.py",
            "render.py",
            "tts_normalizer.py",
            "PJS.ttf",
            "JBM.ttf",
            "logo-mcna.png",
            "cover_portrait_upscaled.png",
            "cover_form_reference.png",
            "topics.md",
            "runlog.md",
            "chrome.sha256",
        ]
        for fname in vid_files:
            src = video_src / fname
            if src.exists():
                shutil.copy2(src, vid_dst / fname)
                copied_video += 1

        for sc in sorted(video_src.glob("scene_*.py")):
            shutil.copy2(sc, vid_dst / sc.name)
            copied_video += 1

        icons_src = video_src / "icons"
        if icons_src.exists():
            icons_dst = vid_dst / "icons"
            icons_dst.mkdir(parents=True, exist_ok=True)
            for ic in icons_src.glob("*.png"):
                shutil.copy2(ic, icons_dst / ic.name)
                copied_video += 1

    copied_carousel = 0
    if carousel_src.exists():
        car_files = [
            "helpers.py",
            "icons.py",
            "layouts.py",
            "layouts_dark.py",
            "STYLE_GUIDE.md",
            "topics.json",
            "topic_log.md",
        ]
        for fname in car_files:
            src = carousel_src / fname
            if src.exists():
                shutil.copy2(src, car_dst / fname)
                copied_carousel += 1

        assets_src = carousel_src / "assets"
        if assets_src.exists():
            assets_dst = car_dst / "assets"
            shutil.copytree(assets_src, assets_dst, dirs_exist_ok=True)
            copied_carousel += sum(1 for p in assets_dst.rglob("*") if p.is_file())

    vid_bytes = sum(p.stat().st_size for p in vid_dst.rglob("*") if p.is_file())
    car_bytes = sum(p.stat().st_size for p in car_dst.rglob("*") if p.is_file())
    return {
        "video_files": copied_video,
        "video_mb": round(vid_bytes / (1024 * 1024), 2),
        "carousel_files": copied_carousel,
        "carousel_mb": round(car_bytes / (1024 * 1024), 2),
    }


def main():
    parser = argparse.ArgumentParser(description="Sync MCNA engines & brand assets into repo engines/")
    parser.add_argument("--video-src", default=str(DEFAULT_VIDEO_SRC))
    parser.add_argument("--carousel-src", default=str(DEFAULT_CAROUSEL_SRC))
    args = parser.parse_args()

    res = sync_engines(Path(args.video_src), Path(args.carousel_src))
    print(f"Synced engines/video: {res['video_files']} files ({res['video_mb']} MB)")
    print(f"Synced engines/carousel: {res['carousel_files']} files ({res['carousel_mb']} MB)")


if __name__ == "__main__":
    main()
