# CLAUDE.md — MCNA OmniReels AutoPoster & Weekly Content Pipeline

This repository is the complete automation codebase, brand media toolkit, and multi-platform scheduling system for **MCNA Technology School** and **Data Analytics Vietnam (DAV)**.

## 1. Non-Negotiable Safety Guardrails

1. **STRICTLY SCHEDULE ONLY — NEVER POST NOW:**
   - All weekly posts MUST stay in each platform's **Scheduled** queue (`status="scheduled"` with a valid future `scheduled_at`).
   - Standard weekly cadence (GMT+7):
     - **Video Shorts (`9:16` `1080x1920`):** `11:30:00` daily (Mon -> Sun) across `youtube`, `tiktok`, `facebook` (DAV), `facebook_2` (MCNA + Instagram).
     - **Photo Carousel (`3:4` `1080x1440`, 8 slides):** `18:30:00` daily (Mon -> Sun) on `tiktok` ONLY (native Photo Carousel + trending sound).
   - **Lead-Time Buffer Rule:** Whenever running inside the current day after `11:30` or close to `18:30`, push today's scheduled timestamp forward by at least **+35 to +60 minutes** (TikTok requires `>= 15m` advance schedule; Meta Business Suite requires `>= 20m`). `toolkit/publish_week.py` enforces a 25-minute minimum guard automatically.
2. **SEQUENTIAL PLAYWRIGHT EXECUTION (`max_concurrent_uploads = 1`):**
   - Persistent Chromium user data directories in `data/sessions/*_profile` cannot be locked by two browser instances at once. Always publish or audit sequentially, one job / one platform at a time.
3. **PRESERVE EXTERNAL SOURCE FOLDERS:**
   - Production media in `C:\MediaMCNA\Video` and `C:\MediaMCNA\Carousel` is outside `input/` and MUST remain intact after upload (`Publisher._archive_job()` skips external paths automatically).
4. **PROVE IT WORKS (LIVE VISUAL AUDIT REQUIRED):**
   - Never assume DB `status=completed` means live platform success. Always run `toolkit/verify_platforms.py` and visually inspect the captured PNG screenshots (`TikTok Studio`, `YouTube Studio Shorts`, `Meta Business Suite DAV & MCNA`) before reporting completion.
5. **IDEMPOTENT RETRIES ONLY:**
   - If a job ends in `partial_failed`, NEVER duplicate already-succeeded platforms. Use `python toolkit/publish_week.py --job-ids <id> --retry-failed` (or remove only non-`success` `PlatformPublishLog` rows) so `Publisher.publish_job()` skips platforms already marked `success`.
6. **WINDOWS POWERSHELL RULE:**
   - Avoid multi-line inline `python -c "..."` commands containing nested quotes or regex brackets; write `.py` scripts or call `toolkit/*.py` CLI entrypoints directly.

---

## 2. Repository & Resource Architecture

```text
sharp-mendeleev/
├── CLAUDE.md                          # Master instructions for Claude Code
├── .claude/
│   ├── skills/                        # Modular workflows & design specs
│   │   ├── mcna-weekly-pipeline/SKILL.md
│   │   ├── mcna-carousel-design/SKILL.md
│   │   ├── mcna-video-shorts/SKILL.md
│   │   └── platform-audit-analytics/SKILL.md
│   └── commands/                      # Slash commands (/weekly-run, /verify-schedules, /audit-views, /preflight)
├── config/
│   ├── accounts.json                  # Active account metadata & asset IDs
│   ├── accounts.example.json          # Sanitized template for fresh setups
│   ├── settings.json                  # Schedule slots, retry policy, defaults
│   └── settings.example.json
├── core/
│   ├── database.py                    # SQLAlchemy models (PostJob, PlatformPublishLog, SystemSetting)
│   ├── folder_watcher.py              # FolderWatcher scan, metadata/schedule parser, dedup
│   ├── publisher.py                   # Publisher multi-platform orchestrator & platform caption matching
│   ├── cover_generator.py             # 1080x1920 infographic cover PNG renderer via Playwright
│   └── media_processor.py             # FFmpeg stream inspect (use ffmpeg -i, NOT ffprobe), audio/video utils
├── uploaders/
│   ├── base.py                        # BaseUploader & UploadResult
│   ├── browser_manager.py             # Persistent Chrome profiles + cookies in data/sessions/
│   ├── youtube.py                     # YouTubeShortsUploader (thumbnail + #Shorts + Schedule)
│   ├── facebook.py                    # FacebookReelsUploader (Meta Business Suite DAV & MCNA/IG)
│   └── tiktok.py                      # TikTokUploader (Video + native Photo Carousel + sound + Next month picker)
├── engines/                           # Self-contained bundled MCNA engines & brand assets
│   ├── video/                         # mcna_chrome.py, render.py, PJS.ttf, JBM.ttf, icons/, scene_*.py, topics.md
│   └── carousel/                      # layouts.py, helpers.py, icons.py, STYLE_GUIDE.md, assets/fonts/Inter-*.ttf
├── input/audio_library/trending/      # Royalty-free / trending MP3 BGM bank
├── toolkit/                           # Standardized parameterized CLI toolkit
│   ├── preflight_check.py             # Environment, fonts, engines, FFmpeg, DB & session readiness check
│   ├── build_week.py                  # Manifest -> 7 Video + 7 Carousel packages + validation
│   ├── publish_week.py                # DB registration + safe sequential scheduling + idempotent retry
│   ├── verify_platforms.py            # Live Playwright screenshots across TikTok, YouTube, FB DAV, FB MCNA
│   ├── audit_views.py                 # Live cross-platform view/engagement aggregator
│   ├── sync_engines.py                # Sync updates from C:\MediaMCNA\... into engines/
│   ├── export_bundle.py               # Build portable ZIP archive (excluding secrets/cookies)
│   └── templates/week_manifest.example.json
├── tests/                             # Unit & integration tests
├── cli.py                             # OmniReels CLI (scan, publish, login, import-cookies, status)
└── main.py                            # FastAPI Web Dashboard (http://127.0.0.1:8000)
```

---

## 3. Standard Commands for Claude

Always run preflight before starting a weekly batch:
```powershell
python toolkit/preflight_check.py
```

Weekly end-to-end execution loop:
1. Create a weekly manifest JSON from `toolkit/templates/week_manifest.example.json` (e.g. `scratch/week_<dates>.json`).
2. Build & validate all Video + Carousel assets:
   ```powershell
   python toolkit/build_week.py --manifest scratch/week_<dates>.json --render-if-missing
   ```
3. Visually inspect sample `cover.png` and `1.png` slides to confirm zero text overflow.
4. Dry-run schedule safety check, then register & publish sequentially:
   ```powershell
   python toolkit/publish_week.py --manifest scratch/week_<dates>.json --dry-run
   python toolkit/publish_week.py --manifest scratch/week_<dates>.json
   ```
5. Retry any partial failures safely without duplicating already-succeeded platforms:
   ```powershell
   python toolkit/publish_week.py --job-ids <failed_ids> --retry-failed
   ```
6. Capture live creator studio proofs across all 4 destinations & inspect PNG screenshots:
   ```powershell
   python toolkit/verify_platforms.py --out-dir scratch/audit_proofs
   ```
7. Optional views & analytics audit:
   ```powershell
   python toolkit/audit_views.py --out-dir scratch/analytics
   ```

---

## 4. Platform-Specific Engineering Knowledge

- **TikTok DatePicker Month Rollover:** `uploaders/tiktok.py` checks `.DatePicker__titleMonth` and clicks `button.DatePicker__nav[aria-label="Next month"]` when scheduling across a month boundary (e.g. Nov 30 -> Dec 1-6). Minutes are rounded down to multiples of 5.
- **TikTok Schedule Modal Confirmation:** Wait for/confirm modal (`Continue to post?`) and require URL redirect (`/content` or `/manage`) or confirmation body text before returning `success=True`.
- **YouTube Studio Bypass:** Navigate with `?approve_browser_access=true` and click `CHUYỂN THẲNG` / `CONTINUE` if Chrome warning interstitial appears.
- **Meta Business Suite Dual Channels:** `facebook` (`asset_id=105146938044782`, DAV) and `facebook_2` (`asset_id=446782928512759`, MCNA + IG `nguyen.son.71`) use Playwright on `https://business.facebook.com/latest/reels_composer?asset_id={asset_id}`.
- **FFmpeg Metadata:** `imageio_ffmpeg` ships `ffmpeg` only (no `ffprobe`). Always inspect media via `MediaProcessor().get_media_info()` or `ffmpeg -i <file>`.
