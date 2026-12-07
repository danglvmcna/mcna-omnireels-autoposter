"""Preflight diagnostic check for MCNA OmniReels dependencies, engines, configs, and sessions."""

import argparse
import importlib
import json
from pathlib import Path
import sys

_REPO_DIR = str(Path(__file__).resolve().parent.parent)
if _REPO_DIR not in sys.path:
    sys.path.insert(0, _REPO_DIR)

from toolkit.paths import (
    BUNDLED_CAROUSEL_ENGINE,
    BUNDLED_VIDEO_ENGINE,
    REPO_DIR,
    ensure_repo_on_path,
    resolve_carousel_engine,
    resolve_video_engine,
)

ensure_repo_on_path()


def run_preflight() -> dict:
    checks = []

    def add_check(name: str, ok: bool, detail: str):
        checks.append({"name": name, "ok": ok, "detail": detail})

    # 1. Core Python dependencies
    for mod in ("PIL", "playwright", "sqlalchemy", "fastapi", "imageio_ffmpeg", "numpy", "requests"):
        try:
            importlib.import_module(mod)
            add_check(f"python:{mod}", True, "installed")
        except Exception as exc:
            add_check(f"python:{mod}", False, str(exc))

    # 2. FFmpeg binary
    try:
        from core.media_processor import MediaProcessor

        ff = MediaProcessor().ensure_ffmpeg()
        add_check("ffmpeg", True, ff)
    except Exception as exc:
        add_check("ffmpeg", False, str(exc))

    # 3. Video engine & assets
    try:
        v_eng = resolve_video_engine()
        req_v = ["mcna_chrome.py", "render.py", "PJS.ttf", "JBM.ttf", "logo-mcna.png", "cover_portrait_upscaled.png", "topics.md"]
        missing_v = [f for f in req_v if not (v_eng / f).exists()]
        scene_count = len(list(v_eng.glob("scene_*.py")))
        add_check(
            "engine:video",
            len(missing_v) == 0 and scene_count > 0,
            f"dir={v_eng}, scenes={scene_count}, missing={missing_v}",
        )
    except Exception as exc:
        add_check("engine:video", False, str(exc))

    # 4. Carousel engine & assets
    try:
        c_eng = resolve_carousel_engine()
        req_c = ["helpers.py", "icons.py", "layouts.py", "STYLE_GUIDE.md", "assets/logo-mcna.png", "assets/fonts/Inter-900.ttf"]
        missing_c = [f for f in req_c if not (c_eng / f).exists()]
        add_check(
            "engine:carousel",
            len(missing_c) == 0,
            f"dir={c_eng}, missing={missing_c}",
        )
    except Exception as exc:
        add_check("engine:carousel", False, str(exc))

    # 5. CoverGenerator resolution
    try:
        from core.cover_generator import CoverGenerator

        cg = CoverGenerator()
        add_check("cover_generator", cg.engine_dir.exists(), f"using {cg.engine_dir}")
    except Exception as exc:
        add_check("cover_generator", False, str(exc))

    # 6. Bundled repo copy status
    add_check(
        "repo_bundled_engines",
        BUNDLED_VIDEO_ENGINE.exists() and BUNDLED_CAROUSEL_ENGINE.exists(),
        f"video={BUNDLED_VIDEO_ENGINE.exists()}, carousel={BUNDLED_CAROUSEL_ENGINE.exists()}",
    )

    # 7. Trending audio library
    audio_dir = REPO_DIR / "input" / "audio_library" / "trending"
    tracks = list(audio_dir.glob("*.mp3")) if audio_dir.exists() else []
    add_check("audio_library:trending", len(tracks) > 0, f"{len(tracks)} mp3 tracks")

    # 8. Configs & session profiles
    acc_p = REPO_DIR / "config" / "accounts.json"
    set_p = REPO_DIR / "config" / "settings.json"
    add_check("config:files", acc_p.exists() and set_p.exists(), f"accounts={acc_p.exists()}, settings={set_p.exists()}")

    if acc_p.exists():
        try:
            acc = json.loads(acc_p.read_text(encoding="utf-8"))
            from uploaders.browser_manager import BrowserManager

            for plat in ("tiktok", "youtube", "facebook", "facebook_2"):
                enabled = acc.get(plat, {}).get("enabled", False)
                prof = BrowserManager.get_profile_dir(plat)
                ck = BrowserManager.get_cookies_path(plat)
                has_sess = ck.exists() or (prof.exists() and any(prof.iterdir()))
                add_check(
                    f"session:{plat}",
                    bool(enabled and has_sess),
                    f"enabled={enabled}, cookies={ck.exists()}, profile={prof.exists()}",
                )
        except Exception as exc:
            add_check("session:scan", False, str(exc))

    # 9. Database
    db_p = REPO_DIR / "data" / "autoposter.db"
    if db_p.exists():
        try:
            from core.database import PostJob, SessionLocal

            with SessionLocal() as db:
                total = db.query(PostJob).count()
                latest = db.query(PostJob).order_by(PostJob.id.desc()).first()
                add_check("database:sqlite", True, f"jobs={total}, max_id={latest.id if latest else 0}")
        except Exception as exc:
            add_check("database:sqlite", False, str(exc))
    else:
        add_check("database:sqlite", False, f"Missing {db_p} (will be created by init_db)")

    passed = sum(1 for c in checks if c["ok"])
    return {"passed": passed, "total": len(checks), "all_ok": passed == len(checks), "checks": checks}


def main():
    parser = argparse.ArgumentParser(description="Preflight diagnostics for MCNA AutoPoster")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    args = parser.parse_args()

    res = run_preflight()
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"=== MCNA PREFLIGHT CHECK ({res['passed']}/{res['total']} PASSED) ===")
        for c in res["checks"]:
            status = "PASS" if c["ok"] else "WARN/FAIL"
            print(f" [{status:9s}] {c['name']:26s} -> {c['detail']}")

    if not res["all_ok"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
