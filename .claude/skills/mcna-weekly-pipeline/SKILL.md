---
name: mcna-weekly-pipeline
description: End-to-end weekly production, packaging, DB registration, scheduled multi-platform publishing, live verification, and audit report workflow for MCNA Media (Mon-Sun, 14 posts).
---

# MCNA Weekly Content Pipeline SOP

## Phase 1: Preflight & Grounding
1. Run `python toolkit/preflight_check.py`. Confirm FFmpeg, Pillow, Playwright, bundled `engines/`, SQLite DB (`data/autoposter.db`), and all 4 browser profiles pass.
2. Check current local date/time (`Get-Date`), last folders under `C:\MediaMCNA\Video` & `C:\MediaMCNA\Carousel`, and available scenes in `engines/video/topics.md` / `engines/video/scene_*.py`.
3. Select 7 distinct curriculum topics (1 per day, Mon -> Sun) aligned with MCNA niche: Data Engineering, SQL, Python, AI Agents, RAG, System Design.

## Phase 2: Weekly Manifest Creation
1. Copy `toolkit/templates/week_manifest.example.json` into a scratch manifest (e.g. `scratch/week_<MMDD>_<MMDD>.json`).
2. Assign daily schedules (GMT+7):
   - **Videos:** `11:30:00` daily (`YYYY-MM-DD 11:30:00`).
   - **Carousels:** `18:30:00` daily (`YYYY-MM-DD 18:30:00`).
   - **Same-Day Lead-Time Buffer:** If generating/scheduling on the current calendar day after `11:00` (or close to `18:30`), move today's slots forward so there is always `>= 35` minutes lead time (e.g. `now + 45m` for Video, `now + 75m` for Carousel).

## Phase 3: Build & Validate Assets
```powershell
python toolkit/build_week.py --manifest scratch/week_<MMDD>_<MMDD>.json --render-if-missing
```
- Confirms Video MP4 (`1080x1920`, `30fps`, `has_video`), Video `cover.png` (`1080x1920`), `meta.json`, `caption.md`, `schedule.txt`.
- Confirms 8 Carousel slides (`1.png`–`8.png`, `1080x1440`), `caption.txt`, `meta.json`.
- Always visually open sample `1.png` and `cover.png` PNGs to verify zero typography clipping/overflow.

## Phase 4: Dry-Run, Register & Sequential Schedule Publish
```powershell
python toolkit/publish_week.py --manifest scratch/week_<MMDD>_<MMDD>.json --dry-run
python toolkit/publish_week.py --manifest scratch/week_<MMDD>_<MMDD>.json
```
- **Target matrix:**
  - Video -> `["youtube", "tiktok", "facebook", "facebook_2"]` (4 channels: YouTube Shorts, TikTok Studio Video, Meta DAV Reels, Meta MCNA Reels + IG).
  - Carousel -> `["tiktok"]` (Native TikTok Photo Carousel + trending sound).
- Wait for sequential completion. If any job ends in `partial_failed`, inspect logs/error screenshot, fix root cause, and retry ONLY failed platforms:
  ```powershell
  python toolkit/publish_week.py --job-ids <ids> --retry-failed
  ```

## Phase 5: Live Visual Platform Audit (`Prove It Works`)
```powershell
python toolkit/verify_platforms.py --out-dir scratch/audit_proofs
```
Inspect every generated screenshot directly before declaring victory:
1. `proof_tiktok_p1.png` & `proof_tiktok_p2.png`: Confirm all 14 posts show green/blue scheduled clock badges and exact `11:30 AM` / `6:30 PM (GMT+7)` timestamps across month boundaries.
2. `proof_youtube_shorts.png`: Confirm all 7 Shorts show `Đã lên lịch` (`Scheduled`) with custom `cover.png` thumbnails and `—` restrictions.
3. `proof_fb_dav_scheduled.png` & `proof_fb_mcna_scheduled.png`: Confirm all 7 Reels appear in Meta Business Suite `Đã lên lịch` tab (and MCNA synced with Instagram `nguyen.son.71`).

## Phase 6: Acceptance Report
Summarize: 14-row job status table (`#ID`, format, topic, scheduled time, targets, status), embedded proof screenshot links, and clickable `file:///` paths to produced packages.
