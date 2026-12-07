---
name: mcna-video-shorts
description: Standards and engine guide for producing 9:16 (1080x1920) schematic MCNA Shorts videos and Playwright infographic covers.
---

# MCNA Schematic Shorts & Cover Generation Guide

- **Engine path:** `engines/video/` (`mcna_chrome.py`, `render.py`, `scene_*.py`, `PJS.ttf`, `JBM.ttf`, `logo-mcna.png`, `cover_portrait_upscaled.png`, `icons/*.png`).
- **Pre-rendered library (if present on host):** `C:\MediaMCNA\Video\_engine\out\MCNA_<Capname>_1080x1920.mp4`.

## 1. Schematic Video Specs (`mcna_chrome.py`)
- Resolution: `1080 x 1920` (`9:16`), supersampled `SS=2`, `30 FPS`, H.264 (`libx264`, `-crf 19`, `yuv420p`, `+faststart`) + synthesized ambient + SFX AAC 48kHz (`build_sfx`).
- Layout zones (`W=1080, H=1920`):
  - Header & Brand Chrome: Logo + `MCNA TECHNOLOGY SCHOOL` + Handle (`#LeVietDang    ·    #DA`) + Big Title + Query Pill (`PILL`).
  - Scene Body: `GRID_TOP = 440` to `BODY_BOT = 1330`. Keep bars labels concise so text never overlaps bar fill (`draw_bars` starts bar at `x=302`).
  - Counter Box: `CNT_CY = 1462` showing shrinking metric between naive approach vs optimal architecture (e.g., `2000 -> 50`, `8 -> 0`).
  - Footer Tagline & Brand Line: `y=1806` & `y=1858`.
- Authoring a new scene (`engines/video/scene_<slug>.py`):
  1. Follow `topics.md` rules: visually self-explanatory without voiceover, has one crisp shrinking metric, fits MCNA niche.
  2. Preview key frames first: `python engines/video/render.py scene_<slug> --preview` and visually inspect `out/prev_*.png`.
  3. Full render: `python engines/video/render.py scene_<slug>`.

## 2. Video Cover Card (`core/cover_generator.py`)
- Generates `1080x1920` PNG infographic cover comparing `left_col` (Legacy / Slow / Error) vs `right_col` (Optimal / Fast), center savings badge, code snippet block, quote card with teacher portrait (`cover_portrait_upscaled.png`), and 3 takeaway pills.
- Saved both as `cover.png` (auto-detected by `FolderWatcher` and uploaded as YouTube custom thumbnail) and `cover_<slug>.png`.
- Do NOT prepend cover frames via FFmpeg re-encode (`BaseUploader.prepare_video_with_cover()` preserves original MP4 stream directly).
