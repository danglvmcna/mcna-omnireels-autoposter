"""Build weekly MCNA Video Shorts (9:16) and Photo Carousel (3:4, 8 slides) packages from a JSON manifest."""

import argparse
import importlib
import json
from pathlib import Path
import shutil
import sys
from typing import Any, Dict, List

_REPO_DIR = str(Path(__file__).resolve().parent.parent)
if _REPO_DIR not in sys.path:
    sys.path.insert(0, _REPO_DIR)

from toolkit.paths import (
    EXTERNAL_CAROUSEL_ROOT,
    EXTERNAL_VIDEO_ROOT,
    ensure_repo_on_path,
    resolve_carousel_engine,
    resolve_prerendered_mp4,
    resolve_video_engine,
)
from toolkit.validators import validate_carousel_package, validate_video_package

ensure_repo_on_path()


def _load_carousel_engine():
    car_dir = str(resolve_carousel_engine())
    if car_dir not in sys.path:
        sys.path.insert(0, car_dir)
    import layouts  # type: ignore

    tok_map = {
        "KEYWORD": layouts.TOK_KEYWORD,
        "STRING": layouts.TOK_STRING,
        "NUMBER": layouts.TOK_NUMBER,
        "COMMENT": layouts.TOK_COMMENT,
        "PLAIN": layouts.TOK_PLAIN,
        "FUNC": layouts.TOK_FUNC,
    }
    return layouts, tok_map


def _render_carousel_slide(layouts: Any, tok_map: Dict[str, Any], index: int, total: int, out_dir: str, slide: Dict[str, Any]) -> None:
    layout = slide["layout"]
    if layout == "cover":
        layouts.render_cover(
            index,
            total,
            out_dir,
            slide["eyebrow"],
            slide["headline_lines"],
            slide["subtext"],
            hero_glyph=slide.get("hero_glyph", "code"),
            journey_steps=[tuple(s) for s in slide["journey_steps"]] if slide.get("journey_steps") else None,
            swipe_hint=slide.get("swipe_hint", "Vuốt để bắt đầu"),
            hl_size=slide.get("hl_size"),
        )
    elif layout == "list":
        layouts.render_list(
            index,
            total,
            out_dir,
            slide["eyebrow"],
            slide["headline_lines"],
            [tuple(it) for it in slide["items"]],
            icon_variant=slide.get("icon_variant", "grad"),
            hl_size=slide.get("hl_size", 50),
        )
    elif layout == "grid":
        layouts.render_grid(
            index,
            total,
            out_dir,
            slide["eyebrow"],
            slide["headline_lines"],
            [tuple(it) for it in slide["items"]],
            hl_size=slide.get("hl_size", 48),
        )
    elif layout == "definition":
        layouts.render_definition(
            index,
            total,
            out_dir,
            slide["eyebrow"],
            slide["headline_lines"],
            slide["body_text"],
            glyph=slide.get("glyph", "cpu"),
            icon_variant=slide.get("icon_variant", "grad"),
            hl_size=slide.get("hl_size", 38),
            icon_size=slide.get("icon_size", 220),
            body_size=slide.get("body_size", 27),
        )
    elif layout == "process":
        steps = [tuple(s) for s in slide["steps"]]
        if len(steps) > 3:
            raise ValueError(f"render_process supports max 3 steps on 3:4 canvas (got {len(steps)})")
        layouts.render_process(
            index,
            total,
            out_dir,
            slide["eyebrow"],
            slide["headline_lines"],
            steps,
            hl_size=slide.get("hl_size", 46),
            icon_size=slide.get("icon_size", 105),
        )
    elif layout == "code_example":
        code_tokens = [[(tok_text, tok_map.get(tok_kind, tok_map["PLAIN"])) for tok_text, tok_kind in line] for line in slide["code_tokens"]]
        explains = [tuple(ex) for ex in slide["explains"]]
        if len(explains) > 2:
            raise ValueError(f"render_code_example supports max 2 explains rows on 3:4 canvas (got {len(explains)})")
        layouts.render_code_example(
            index,
            total,
            out_dir,
            slide["eyebrow"],
            slide["headline_lines"],
            code_tokens,
            explains,
            hl_size=slide.get("hl_size", 48),
            code_font_size=slide.get("code_font_size", 26),
        )
    elif layout == "closing":
        layouts.render_closing(
            index,
            total,
            out_dir,
            slide["eyebrow"],
            slide["points"],
            slide["headline_lines"],
            slide["subtext"],
            btn_text=slide.get("btn_text", "Liên hệ tư vấn miễn phí"),
            contact=slide.get("contact", "mcna.vn   |   0939.866.825"),
        )
    else:
        raise ValueError(f"Unknown carousel layout: {layout}")


def build_video_item(item: Dict[str, Any], video_root: Path, cover_gen: Any, prerendered_dir: Path | None, render_missing: bool) -> List[str]:
    slug = item["slug"]
    cap_name = item["cap_name"]
    folder = video_root / item["video_folder"]
    folder.mkdir(parents=True, exist_ok=True)
    v_spec = item["video"]
    date_str = f"{item['date']} {item.get('video_time', '11:30:00')}"

    # 1. Cover 1080x1920
    cover_path = folder / "cover.png"
    cover_gen.generate(v_spec["cover"], str(cover_path))
    shutil.copyfile(cover_path, folder / f"cover_{slug}.png")

    # 2. Metadata & Caption & Schedule
    (folder / f"meta_{slug}.md").write_text(v_spec["meta"], encoding="utf-8")
    (folder / "meta.json").write_text(
        json.dumps({"title": v_spec["title"], "date": date_str, "slug": slug}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (folder / f"caption_{slug}.md").write_text(v_spec["caption"], encoding="utf-8")
    (folder / "caption.md").write_text(v_spec["caption"], encoding="utf-8")
    (folder / "schedule.txt").write_text(date_str, encoding="utf-8")

    # 3. Video MP4
    dest_mp4 = folder / f"MCNA_{cap_name}_1080x1920.mp4"
    src_mp4 = resolve_prerendered_mp4(cap_name, extra_dir=prerendered_dir)
    if src_mp4:
        shutil.copyfile(src_mp4, dest_mp4)
    elif render_missing:
        vid_eng_dir = str(resolve_video_engine())
        if vid_eng_dir not in sys.path:
            sys.path.insert(0, vid_eng_dir)
        import mcna_chrome as C  # type: ignore

        sc = importlib.import_module(f"scene_{slug}")
        out_dir = Path(vid_eng_dir) / "out"
        out_dir.mkdir(parents=True, exist_ok=True)
        wav = str(out_dir / f"{slug}.wav")
        try:
            C.build_sfx(sc, wav)
        except Exception:
            wav = None
        C.render(sc, str(dest_mp4), wav)
    else:
        return [f"Pre-rendered MP4 not found for {cap_name} (pass --render-if-missing to render from scene_{slug}.py)"]

    return validate_video_package(folder, cap_name, check_mp4_streams=True)


def build_carousel_item(item: Dict[str, Any], carousel_root: Path, layouts: Any, tok_map: Dict[str, Any]) -> List[str]:
    folder = carousel_root / item["carousel_folder"]
    folder.mkdir(parents=True, exist_ok=True)
    c_spec = item["carousel"]
    slides = c_spec["slides"]
    total = len(slides)
    date_str = f"{item['date']} {item.get('carousel_time', '18:30:00')}"

    for idx, slide in enumerate(slides, 1):
        _render_carousel_slide(layouts, tok_map, idx, total, str(folder), slide)

    (folder / "caption.txt").write_text(c_spec["caption"], encoding="utf-8")
    (folder / "meta.json").write_text(
        json.dumps({"title": c_spec["title"], "date": date_str, "slides": total}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return validate_carousel_package(folder, expected_slides=total)


def main():
    parser = argparse.ArgumentParser(description="Build weekly Video + Carousel packages from JSON manifest")
    parser.add_argument("--manifest", required=True, help="Path to weekly JSON manifest")
    parser.add_argument("--only", choices=["all", "video", "carousel"], default="all")
    parser.add_argument("--video-out", help="Override video output parent directory")
    parser.add_argument("--carousel-out", help="Override carousel output parent directory")
    parser.add_argument("--prerendered-dir", help="Optional extra directory containing pre-rendered MP4 files")
    parser.add_argument("--render-if-missing", action="store_true", help="Render scene_<slug>.py if MP4 not in out/")
    parser.add_argument("--dry-run", action="store_true", help="Validate manifest structure without rendering")
    args = parser.parse_args()

    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    items = manifest.get("items", [])
    if not items:
        raise SystemExit("Manifest has no items.")

    video_root = Path(args.video_out or manifest.get("video_out_dir") or EXTERNAL_VIDEO_ROOT).resolve()
    carousel_root = Path(args.carousel_out or manifest.get("carousel_out_dir") or EXTERNAL_CAROUSEL_ROOT).resolve()
    prerendered_dir = Path(args.prerendered_dir) if args.prerendered_dir else None

    if args.dry_run:
        print(f"[DRY-RUN] Manifest week={manifest.get('week_name')} items={len(items)}")
        for it in items:
            print(f" - {it['date']} | Video: {video_root / it['video_folder']} ({it['video_time']}) | Carousel: {carousel_root / it['carousel_folder']} ({it['carousel_time']})")
        return

    all_errors: List[str] = []

    if args.only in ("all", "video"):
        from core.cover_generator import CoverGenerator

        cover_gen = CoverGenerator()
        for idx, it in enumerate(items, 1):
            print(f"[Video {idx}/{len(items)}] Building {it['video_folder']} ({it['slug']})...")
            errs = build_video_item(it, video_root, cover_gen, prerendered_dir, args.render_if_missing)
            if errs:
                all_errors.extend(errs)
                print(f"  [ERROR] {errs}")
            else:
                print(f"  [OK] Validated {video_root / it['video_folder']}")

    if args.only in ("all", "carousel"):
        layouts, tok_map = _load_carousel_engine()
        for idx, it in enumerate(items, 1):
            print(f"[Carousel {idx}/{len(items)}] Building {it['carousel_folder']} ({len(it['carousel']['slides'])} slides)...")
            errs = build_carousel_item(it, carousel_root, layouts, tok_map)
            if errs:
                all_errors.extend(errs)
                print(f"  [ERROR] {errs}")
            else:
                print(f"  [OK] Validated {carousel_root / it['carousel_folder']}")

    if all_errors:
        print("\n=== BUILD COMPLETED WITH VALIDATION ERRORS ===")
        for e in all_errors:
            print(f" - {e}")
        sys.exit(1)

    print(f"\n=== ALL PACKAGES BUILT & VALIDATED SUCCESSFULLY ({len(items)} days) ===")


if __name__ == "__main__":
    main()
