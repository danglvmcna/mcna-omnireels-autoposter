---
name: platform-audit-analytics
description: Live creator studio verification and cross-platform view aggregation workflow for TikTok Studio, YouTube Shorts, and Meta Business Suite (DAV & MCNA).
---

# Live Platform Audit & Analytics Workflow

## 1. Live Queue & Schedule Audit
Never rely solely on SQLite logs after running `publish_week.py`:
```powershell
python toolkit/verify_platforms.py --out-dir scratch/audit_proofs
```
Inspect every PNG in `scratch/audit_proofs/`:
- **TikTok Studio (`proof_tiktok_p1.png`, `p2.png`):** Verify green/blue schedule icon (`Dec X, 11:30 AM / 6:30 PM (GMT+7) Saigon`), zero `Drafts` leftovers, zero unintended immediate `Published` items for future dates.
- **YouTube Shorts (`proof_youtube_shorts.png`):** Verify Visibility column = `Đã lên lịch`, custom infographic thumbnails visible, copyright/restrictions = `—`.
- **Facebook DAV (`asset_id=105146938044782`):** Verify Reels in `Đã lên lịch` tab with exact `11:30` times.
- **Facebook MCNA + IG (`asset_id=446782928512759`):** Verify paired Facebook + Instagram (`nguyen.son.71`) entries in `Đã lên lịch` tab.

## 2. Idempotent Retry Pattern
If one platform failed while others succeeded (`PostJob.status == "partial_failed"`):
1. Diagnose root cause from error message or `tiktok_schedule_last_result.png` / `tiktok_carousel_scheduled_proof.png`.
2. Fix uploader/selector bug if UI changed.
3. Run:
   ```powershell
   python toolkit/publish_week.py --job-ids <ids> --retry-failed
   ```
   This deletes ONLY non-`success` `PlatformPublishLog` rows so `Publisher` skips already-scheduled platforms without double-posting.

## 3. Cross-Platform Views & Engagement Aggregation
```powershell
python toolkit/audit_views.py --out-dir scratch/analytics
```
Collects live rows from TikTok Studio Content, YouTube Studio Shorts, and Meta Business Suite `published_posts` (DAV + MCNA) into `views_snapshot.json` and `views_snapshot.md`.
