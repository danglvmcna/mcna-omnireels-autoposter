"""Register and sequentially schedule weekly Video + Carousel packages safely (NEVER Post Now)."""

import argparse
from datetime import datetime
import json
from pathlib import Path
import sys
import time
from typing import List, Tuple

_REPO_DIR = str(Path(__file__).resolve().parent.parent)
if _REPO_DIR not in sys.path:
    sys.path.insert(0, _REPO_DIR)

from toolkit.paths import EXTERNAL_CAROUSEL_ROOT, EXTERNAL_VIDEO_ROOT, ensure_repo_on_path
from toolkit.validators import validate_schedule_time

ensure_repo_on_path()
from core.database import PlatformPublishLog, PostJob, SessionLocal, init_db
from core.folder_watcher import FolderWatcher
from core.publisher import Publisher


def register_manifest_jobs(
    manifest_path: Path,
    video_root_override: str | None = None,
    carousel_root_override: str | None = None,
    min_lead_minutes: int = 25,
) -> List[Tuple[int, str, str, datetime]]:
    init_db()
    watcher = FolderWatcher()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    video_root = Path(video_root_override or manifest.get("video_out_dir") or EXTERNAL_VIDEO_ROOT).resolve()
    carousel_root = Path(carousel_root_override or manifest.get("carousel_out_dir") or EXTERNAL_CAROUSEL_ROOT).resolve()

    registered: List[Tuple[int, str, str, datetime]] = []

    for it in manifest.get("items", []):
        d_str = it["date"]
        v_dt = datetime.strptime(f"{d_str} {it.get('video_time', '11:30:00')}", "%Y-%m-%d %H:%M:%S")
        c_dt = datetime.strptime(f"{d_str} {it.get('carousel_time', '18:30:00')}", "%Y-%m-%d %H:%M:%S")

        for kind, folder_p, sched_dt, platforms in (
            ("video", video_root / it["video_folder"], v_dt, ["youtube", "tiktok", "facebook", "facebook_2"]),
            ("carousel", carousel_root / it["carousel_folder"], c_dt, ["tiktok"]),
        ):
            ok, msg = validate_schedule_time(sched_dt, min_lead_minutes=min_lead_minutes)
            if not ok:
                raise RuntimeError(f"SAFETY GUARD BLOCKED [{kind} {folder_p.name}]: {msg}")

            if not folder_p.exists():
                raise FileNotFoundError(f"Package folder missing: {folder_p}")

            job = watcher.scan_single_folder(str(folder_p))
            if not job:
                raise RuntimeError(f"FolderWatcher failed to create/find job for {folder_p}")

            with SessionLocal() as db:
                db_j = db.query(PostJob).filter(PostJob.id == job.id).first()
                if db_j:
                    db_j.target_platforms = json.dumps(platforms)
                    if db_j.status != "completed":
                        db_j.status = "scheduled"
                    db_j.scheduled_at = sched_dt
                    db.commit()
                    registered.append((db_j.id, kind, db_j.title, sched_dt))

    return registered


def clear_failed_logs(job_ids: List[int]) -> int:
    removed = 0
    with SessionLocal() as db:
        for j_id in job_ids:
            j = db.query(PostJob).filter(PostJob.id == j_id).first()
            if not j or j.status == "completed":
                continue
            failed_logs = db.query(PlatformPublishLog).filter(
                PlatformPublishLog.job_id == j_id,
                PlatformPublishLog.status != "success",
            ).all()
            for fl in failed_logs:
                db.delete(fl)
                removed += 1
            j.status = "scheduled"
        db.commit()
    return removed


def publish_sequential(job_ids: List[int], min_lead_minutes: int = 20, delay_seconds: int = 5) -> None:
    init_db()
    publisher = Publisher()

    for idx, j_id in enumerate(job_ids, 1):
        with SessionLocal() as db:
            j = db.query(PostJob).filter(PostJob.id == j_id).first()
            if not j:
                print(f"[{idx}/{len(job_ids)}] Job #{j_id} missing, skipping.")
                continue
            if j.status == "completed":
                print(f"[{idx}/{len(job_ids)}] Job #{j_id} already completed, skipping.")
                continue
            if not j.scheduled_at:
                raise RuntimeError(f"SAFETY GUARD: Job #{j_id} has scheduled_at=None! Refusing to Post Now.")
            ok, msg = validate_schedule_time(j.scheduled_at, min_lead_minutes=min_lead_minutes)
            if not ok:
                raise RuntimeError(f"SAFETY GUARD for Job #{j_id}: {msg}")
            title = j.title
            sched_at = j.scheduled_at
            m_type = j.media_type

        print(f"\n[{idx}/{len(job_ids)}] >>> Publishing Job #{j_id} ({m_type.upper()}) | Sched: {sched_at} | {title[:45]}")
        success = publisher.publish_job(j_id)
        print(f"  --> Job #{j_id} finished: Success={success}")
        if idx < len(job_ids):
            time.sleep(delay_seconds)

    print("\n=== SUMMARY OF JOBS & PLATFORM LOGS ===")
    with SessionLocal() as db:
        for j_id in job_ids:
            j = db.query(PostJob).filter(PostJob.id == j_id).first()
            if not j:
                continue
            logs = db.query(PlatformPublishLog).filter(PlatformPublishLog.job_id == j_id).all()
            log_str = ", ".join(f"{l.platform}:{l.status}" for l in logs)
            print(f"Job #{j.id:03d} | {j.media_type:8s} | {j.status:14s} | {j.scheduled_at} | [{log_str}]")


def main():
    parser = argparse.ArgumentParser(description="Register & schedule weekly jobs sequentially")
    parser.add_argument("--manifest", help="Weekly manifest JSON file to register/publish")
    parser.add_argument("--job-ids", nargs="+", type=int, help="Explicit Job IDs to publish/retry")
    parser.add_argument("--video-out", help="Override video parent folder")
    parser.add_argument("--carousel-out", help="Override carousel parent folder")
    parser.add_argument("--register-only", action="store_true", help="Only scan/register into DB without publishing")
    parser.add_argument("--retry-failed", action="store_true", help="Delete failed platform logs before re-running")
    parser.add_argument("--min-lead-minutes", type=int, default=25, help="Minimum future lead-time buffer in minutes")
    parser.add_argument("--dry-run", action="store_true", help="Validate manifest schedule lead times without mutating DB")
    args = parser.parse_args()

    if not args.manifest and not args.job_ids:
        raise SystemExit("Provide either --manifest or --job-ids")

    job_ids: List[int] = list(args.job_ids or [])

    if args.manifest:
        manifest_path = Path(args.manifest)
        if args.dry_run:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            for it in manifest.get("items", []):
                d_str = it["date"]
                for k, t_key in (("video", "video_time"), ("carousel", "carousel_time")):
                    dt = datetime.strptime(f"{d_str} {it[t_key]}", "%Y-%m-%d %H:%M:%S")
                    ok, msg = validate_schedule_time(dt, min_lead_minutes=args.min_lead_minutes)
                    print(f"[DRY-RUN] {d_str} {k:8s} {dt}: {'OK' if ok else 'BLOCKED'} ({msg})")
            return

        reg = register_manifest_jobs(
            manifest_path,
            video_root_override=args.video_out,
            carousel_root_override=args.carousel_out,
            min_lead_minutes=args.min_lead_minutes,
        )
        print(f"Registered/Verified {len(reg)} jobs:")
        for j_id, kind, title, dt in reg:
            print(f" - Job #{j_id:03d} | {kind:8s} | {dt} | {title[:50]}")
            if j_id not in job_ids:
                job_ids.append(j_id)

    if args.register_only:
        return

    if args.retry_failed and job_ids:
        removed = clear_failed_logs(job_ids)
        print(f"Cleared {removed} non-success PlatformPublishLog entries for safe retry.")

    publish_sequential(job_ids, min_lead_minutes=max(15, args.min_lead_minutes - 5))


if __name__ == "__main__":
    main()
