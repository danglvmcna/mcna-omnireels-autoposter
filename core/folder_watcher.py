"""
Folder Watcher & Job Queue Manager.
Scans configured input directories for video & carousel packages,
extracts captions & metadata from files, detects cover cards & trending BGM,
and registers jobs with smart auto-scheduling into SQLite database.
"""

from datetime import datetime, timedelta, timezone
import json
import logging
import os
from pathlib import Path
import random
import re
import shutil
import time
from typing import List, Optional, Dict, Any, Tuple

from core.database import SessionLocal, PostJob, init_db
from core.media_processor import MediaProcessor

logger = logging.getLogger("folder_watcher")
logger.setLevel(logging.INFO)

VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".webm"}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"}

CAPTION_CANDIDATES = [
    "caption.md", "caption.txt",
    "content.md", "content.txt",
    "noidung.md", "noidung.txt",
    "mota.md", "mota.txt",
    "description.md", "description.txt",
    "title.md", "title.txt",
    "tieude.md", "tieude.txt",
    "post.md", "post.txt",
    "status.md", "status.txt"
]

COVER_PATTERNS = [
    "cover", "thumb", "thumbnail", "bia", "anhbia",
    "poster", "avatar", "916", "00", "01", "first"
]

SCHEDULE_CANDIDATES = [
    "schedule.txt", "lich.txt", "time.txt", "datetime.txt", "schedule.md", "lich.md"
]


def natural_sort_key(p: Path) -> List[Any]:
    """Helper for natural alphanumeric sorting so 1.png, 2.png, ..., 10.png sort in order."""
    return [int(text) if text.isdigit() else text.lower() for text in re.split(r'(\d+)', p.name)]


class FolderWatcher:
    def __init__(self, config_path: str = "config/settings.json"):
        self.config_path = Path(config_path)
        self.load_config()
        self.media_proc = MediaProcessor()
        self.base_dir = Path(__file__).resolve().parent.parent
        self.rendered_dir = self.base_dir / "data" / "rendered"
        self.rendered_dir.mkdir(parents=True, exist_ok=True)
        init_db()

    def load_config(self):
        if self.config_path.exists():
            with open(self.config_path, "r", encoding="utf-8") as f:
                self.config = json.load(f)
        else:
            self.config = {
                "watch_folders": [
                    {"path": "input/videos", "type": "video", "enabled": True},
                    {"path": "input/carousels", "type": "carousel", "enabled": True}
                ],
                "scheduling": {
                    "auto_schedule_batch": True,
                    "mode": "interval",
                    "interval_minutes": 60,
                    "prime_times": ["11:30", "17:30", "19:30", "21:30"],
                    "start_delay_minutes": 5
                },
                "trending_audio": {
                    "auto_trending_carousel": True,
                    "trending_folder": "input/audio_library/trending",
                    "fallback_folder": "input/audio_library"
                },
                "defaults": {
                    "platforms": ["tiktok", "youtube", "facebook"],
                    "tags": ["#shorts", "#reels", "#fyp", "#viral", "#trending"],
                    "carousel_seconds_per_image": 3.0,
                    "bgm_volume": 0.25,
                    "keep_original_audio": True,
                    "cover_as_first_frame": True,
                    "cover_frame_duration": 0.5
                }
            }

    def scan_all(self) -> List[PostJob]:
        """Runs a full scan across all enabled watch folders and registers new jobs."""
        new_jobs = []
        watch_folders = self.config.get("watch_folders", [])
        for wf in watch_folders:
            if not wf.get("enabled", True):
                continue
            wf_path = Path(wf.get("path"))
            folder_path = wf_path if wf_path.is_absolute() else (self.base_dir / wf_path)
            folder_type = wf.get("type", "video")
            folder_path.mkdir(parents=True, exist_ok=True)

            logger.info(f"Scanning folder: {folder_path} (Type: {folder_type})")
            if folder_type in ("auto", "mixed", "all"):
                jobs = self.scan_parent_folder(str(folder_path))
            elif folder_type == "carousel":
                jobs = self._scan_carousel_folder(folder_path)
            else:
                jobs = self._scan_video_folder(folder_path)
            new_jobs.extend(jobs)

        return new_jobs

    def scan_parent_folder(self, parent_dir: str, publish_now: bool = False) -> List[PostJob]:
        """
        Traverses a large parent directory containing multiple post subfolders.
        Automatically detects whether each subfolder is a video post or a carousel post.
        Auto-calculates schedule slots so posts are staggered spaced out.
        """
        p = Path(parent_dir).resolve()
        if not p.exists() or not p.is_dir():
            raise ValueError(f"Thư mục lớn không tồn tại: {parent_dir}")

        created_jobs = []
        logger.info(f"Quét thư mục lớn: {p}")

        subdirs = sorted([s for s in p.iterdir() if s.is_dir() and not s.name.startswith((".", "$"))], key=natural_sort_key)

        queued_count = 0
        for sub in subdirs:
            try:
                # Pass batch index so schedule can be auto-spread
                job = self.scan_single_folder(str(sub), batch_index=queued_count)
                if job:
                    created_jobs.append(job)
                    queued_count += 1
            except Exception as e:
                logger.debug(f"Bỏ qua thư mục {sub.name}: {e}")

        # Also check standalone video files in parent_dir
        try:
            standalone_jobs = self._scan_video_folder(p)
            for sj in standalone_jobs:
                if sj not in created_jobs:
                    created_jobs.append(sj)
        except Exception:
            pass

        return created_jobs

    def scan_single_folder(self, folder_path: str, batch_index: int = 0) -> Optional[PostJob]:
        """Scans a specific single folder (video or carousel) and queues it immediately."""
        p = Path(folder_path).resolve()
        if not p.exists() or not p.is_dir():
            raise ValueError(f"Thư mục không tồn tại: {folder_path}")

        db = SessionLocal()
        try:
            # 0. Deduplication check: Avoid re-processing if already completed or queued
            existing = db.query(PostJob).filter(
                PostJob.source_path == str(p),
                PostJob.status.in_(["completed", "scheduled", "processing", "pending"])
            ).first()
            if existing:
                logger.info(f"Thư mục '{p.name}' đã tồn tại trong hệ thống (Job #{existing.id}, Status: {existing.status}). Bỏ qua để tránh trùng lặp.")
                return existing

            # 1. Detect media type
            v_files = sorted([f for f in p.iterdir() if f.is_file() and f.suffix.lower() in VIDEO_EXTS], key=lambda f: 0 if "_with_cover" in f.name else 1)
            media_type = "video" if v_files else "carousel"

            # 2. Parse metadata & caption from files with media_type
            meta = self._parse_metadata(p, default_title=p.name.replace("_", " ").replace("-", " "), batch_index=batch_index, media_type=media_type, db=db)

            # 3. Create Video Job if video exists
            if v_files:
                target_v = v_files[0]
                cover_path = self._detect_cover_image(p)
                audio_path = self._detect_audio_file(p, require_trending=False)
                return self._create_video_job(db, str(p), str(target_v), cover_path, audio_path, meta)

            # 3. Check if folder contains images (Carousel)
            all_imgs = sorted([
                f for f in p.iterdir() if f.is_file() and f.suffix.lower() in IMAGE_EXTS
            ], key=natural_sort_key)

            if all_imgs:
                cover_path = self._detect_cover_image(p)
                slide_imgs = [str(f) for f in all_imgs]

                # Auto trending audio for TikTok Carousel
                audio_path = self._detect_audio_file(p, require_trending=True)
                return self._create_carousel_job(db, str(p), slide_imgs, cover_path, audio_path, meta)

            raise ValueError(f"Thư mục không chứa file video hoặc ảnh hợp lệ: {folder_path}")

        finally:
            db.close()

    def _is_file_ready(self, file_path: Path) -> bool:
        """Ensure file is fully copied and not locked by another process."""
        try:
            initial_size = file_path.stat().st_size
            time.sleep(0.5)
            return file_path.stat().st_size == initial_size
        except Exception:
            return False

    def _detect_cover_image(self, folder: Path) -> Optional[str]:
        """Auto-detect cover/thumbnail image using comprehensive patterns."""
        if not folder.is_dir():
            return None

        imgs = sorted(
            [f for f in folder.iterdir() if f.is_file() and f.suffix.lower() in IMAGE_EXTS],
            key=natural_sort_key
        )
        if not imgs:
            return None

        # Priority 1: Matches explicit cover/thumb keywords
        for img in imgs:
            stem_lower = img.stem.lower()
            if any(pattern in stem_lower for pattern in ["cover", "thumb", "thumbnail", "bia", "anhbia"]):
                return str(img)

        # Priority 2: Matches vertical 916, poster, avatar
        for img in imgs:
            stem_lower = img.stem.lower()
            if any(pattern in stem_lower for pattern in ["916", "poster", "avatar"]):
                return str(img)

        # Priority 3: Matches first slide naming (1, 01, 00, first, slide_1)
        for img in imgs:
            stem_lower = img.stem.lower()
            if stem_lower in ("1", "01", "00", "first", "slide_1", "slide_01", "slide1"):
                return str(img)

        # Priority 4: Return first image in natural numerical order
        return str(imgs[0])

    def _detect_audio_file(self, folder: Path, require_trending: bool = False) -> Optional[str]:
        """
        Auto-detect background music.
        If require_trending=True and no local audio is found,
        automatically picks a trending sound from the trending music bank!
        """
        if folder.is_dir():
            local_audios = [f for f in folder.iterdir() if f.is_file() and f.suffix.lower() in AUDIO_EXTS]
            if local_audios:
                return str(local_audios[0])

        if not require_trending:
            return None

        # If carousel requires trending audio or local audio missing:
        trending_dir = self.base_dir / self.config.get("trending_audio", {}).get("trending_folder", "input/audio_library/trending")
        if trending_dir.exists():
            t_audios = [f for f in trending_dir.iterdir() if f.is_file() and f.suffix.lower() in AUDIO_EXTS]
            if t_audios:
                # Pick randomly or round-robin
                chosen = random.choice(t_audios)
                logger.info(f"Đã tự động chọn nhạc trending cho carousel: {chosen.name}")
                return str(chosen)

        # Fallback to shared audio library
        library_dir = self.base_dir / self.config.get("trending_audio", {}).get("fallback_folder", "input/audio_library")
        if library_dir.exists():
            lib_audios = [f for f in library_dir.iterdir() if f.is_file() and f.suffix.lower() in AUDIO_EXTS]
            if lib_audios:
                chosen = random.choice(lib_audios)
                logger.info(f"Đã chọn nhạc từ thư viện chung: {chosen.name}")
                return str(chosen)

        return None

    def _parse_metadata(self, folder_or_file: Path, default_title: str, batch_index: int = 0, media_type: str = "carousel", db: Optional[Any] = None) -> Dict[str, Any]:
        """
        Extract title, description, hashtags, and schedule time from:
        - Text files (caption.txt, noidung.txt, mota.txt, title.txt, content.txt, etc.)
        - JSON files (meta.json, metadata.json)
        - Schedule files (schedule.txt, lich.txt, time.txt)
        - Auto-spread scheduling algorithm if enabled.
        """
        default_platforms = ["tiktok"] if media_type == "carousel" else self.config.get("defaults", {}).get("platforms", ["tiktok", "youtube", "facebook", "facebook_2"])
        meta = {
            "title": default_title,
            "description": default_title,
            "tags": self.config.get("defaults", {}).get("tags", ["#shorts", "#reels", "#fyp", "#trending"]),
            "platforms": default_platforms,
            "scheduled_at": None
        }

        # 1. Check for text/markdown caption files
        if folder_or_file.is_dir():
            caption_candidates = [folder_or_file / name for name in CAPTION_CANDIDATES]

            # Prioritize any files starting with 'caption' (e.g. caption_cache.md, caption_hnsw.md)
            for f in sorted(folder_or_file.iterdir()):
                if f.is_file() and f.suffix.lower() in [".md", ".txt"]:
                    f_name_lower = f.name.lower()
                    if f_name_lower.startswith("caption") and f not in caption_candidates:
                        caption_candidates.insert(0, f)

            # Include other .md and .txt files in folder (excluding metadata/logs)
            skip_prefixes = ("meta", "topic", "queue", "runlog", "style", "schedule", "lich", "time")
            for f in sorted(folder_or_file.iterdir()):
                if f.is_file() and f.suffix.lower() in [".md", ".txt"]:
                    f_name_lower = f.name.lower()
                    if not f_name_lower.startswith(skip_prefixes) and f not in caption_candidates:
                        caption_candidates.append(f)

            for cf in caption_candidates:
                if cf.exists():
                    txt = self._read_text_file(cf)
                    if txt:
                        lines = [line.strip() for line in txt.splitlines() if line.strip()]
                        if lines:
                            first_line = re.sub(r"^#+\s*", "", lines[0]).strip()
                            meta["title"] = first_line[:100]
                            meta["description"] = txt
                        break

            # 2. Check for schedule files (schedule.txt, lich.txt, schedule.md, etc.)
            for sf_name in SCHEDULE_CANDIDATES:
                sf = folder_or_file / sf_name
                if sf.exists():
                    s_txt = self._read_text_file(sf)
                    if s_txt:
                        sched_dt = self._parse_schedule_string(s_txt)
                        if sched_dt:
                            meta["scheduled_at"] = sched_dt
                            logger.info(f"Đã đặt lịch đăng từ file {sf_name}: {sched_dt.isoformat()}")
                            break

            # 3. Check for meta.json or metadata.json
            for mj_name in ["meta.json", "metadata.json", "info.json"]:
                mj = folder_or_file / mj_name
                if mj.exists():
                    try:
                        with open(mj, "r", encoding="utf-8") as f:
                            data = json.load(f)
                        if data.get("title"):
                            meta["title"] = data["title"]
                        if data.get("description"):
                            meta["description"] = data["description"]
                        if isinstance(data.get("tags"), list):
                            meta["tags"] = data["tags"]
                        if isinstance(data.get("platforms"), list):
                            meta["platforms"] = data["platforms"]
                        if data.get("scheduled_at"):
                            parsed = self._parse_schedule_string(str(data["scheduled_at"]))
                            if parsed:
                                meta["scheduled_at"] = parsed
                    except Exception as e:
                        logger.warning(f"Lỗi đọc {mj}: {e}")

        # 4. Extract all hashtags from description (#shorts, #xuhuong, etc.)
        tags_in_desc = re.findall(r"#[A-Za-z0-9_À-ỹ]+", meta["description"])
        if tags_in_desc:
            combined = list(dict.fromkeys(meta["tags"] + tags_in_desc))
            meta["tags"] = combined

        # 5. If no schedule was explicitly provided, apply Auto-Schedule Staggering
        if not meta["scheduled_at"]:
            sched_cfg = self.config.get("scheduling", {})
            if sched_cfg.get("auto_schedule_batch", True) and batch_index >= 0:
                meta["scheduled_at"] = self._compute_auto_schedule(batch_index=batch_index, media_type=media_type, db=db)

        return meta

    def _read_text_file(self, file_path: Path) -> str:
        """Reads text file with automatic encoding fallback (utf-8, utf-8-sig, cp1258, latin-1)."""
        encodings = ["utf-8", "utf-8-sig", "cp1258", "latin-1"]
        for enc in encodings:
            try:
                return file_path.read_text(encoding=enc).strip()
            except Exception:
                continue
        return ""

    def _parse_schedule_string(self, s: str, now: Optional[datetime] = None) -> Optional[datetime]:
        """Parses schedule string: +30m, +2h, 19:30, 2026-09-30 18:00, etc."""
        if not now:
            now = datetime.now()
        s = s.strip()

        # Relative offset: +30m, +2h, +1d
        m_rel = re.match(r"^\+(\d+)\s*(m|h|d|min|minute|hour|day)s?$", s, re.I)
        if m_rel:
            val = int(m_rel.group(1))
            unit = m_rel.group(2).lower()
            if unit in ("m", "min", "minute"):
                return now + timedelta(minutes=val)
            elif unit in ("h", "hour"):
                return now + timedelta(hours=val)
            elif unit in ("d", "day"):
                return now + timedelta(days=val)

        # Time of day only: HH:MM
        m_time = re.match(r"^(\d{1,2}):(\d{2})$", s)
        if m_time:
            h, m = int(m_time.group(1)), int(m_time.group(2))
            cand = now.replace(hour=h, minute=m, second=0, microsecond=0)
            if cand <= now:
                cand += timedelta(days=1)
            return cand

        # ISO or common datetime strings
        for fmt in ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M", "%Y/%m/%d %H:%M"]:
            try:
                return datetime.strptime(s, fmt)
            except Exception:
                continue

        try:
            return datetime.fromisoformat(s)
        except Exception:
            return None

    def _compute_auto_schedule(self, batch_index: int = 0, media_type: str = "carousel", db: Optional[Any] = None) -> datetime:
        """
        Computes scheduled time for posts:
        - Mode 'daily_fixed_slots': Carousel -> 18:30 every day, Video -> 11:30 every day.
          Consecutive posts in batch are staggered across consecutive days.
          Guarantees each day has at most 1 video and 1 carousel.
          If today already has a post (or slot has passed), automatically finds the next available free calendar day.
        - Mode 'prime_time': Consecutive slots from prime_times list.
        - Mode 'interval': Spaces posts by interval_minutes.
        """
        now = datetime.now()
        sched_cfg = self.config.get("scheduling", {})
        mode = sched_cfg.get("mode", "daily_fixed_slots")
        start_delay = sched_cfg.get("start_delay_minutes", 5)

        if mode == "daily_fixed_slots":
            # Carousel defaults to 18:30, Video defaults to 11:30
            if media_type == "carousel":
                time_str = sched_cfg.get("carousel_time", "18:30")
            else:
                time_str = sched_cfg.get("video_time", "11:30")

            try:
                h, m = map(int, time_str.split(":"))
            except Exception:
                h, m = (18, 30) if media_type == "carousel" else (11, 30)

            close_db_after = False
            if db is None:
                db = SessionLocal()
                close_db_after = True

            try:
                # Query DB for all occupied dates for this media_type (jobs that completed or are scheduled)
                occupied_dates = set()
                jobs = db.query(PostJob.scheduled_at).filter(
                    PostJob.media_type == media_type,
                    PostJob.scheduled_at != None,
                    PostJob.status.in_(["completed", "scheduled", "processing", "pending"])
                ).all()
                for (s_at,) in jobs:
                    if s_at:
                        occupied_dates.add(s_at.date())

                today_slot = now.replace(hour=h, minute=m, second=0, microsecond=0)
                # If today's slot is already past or within next 5 minutes, today is unusable
                can_use_today = today_slot > (now + timedelta(minutes=5))
                cur_date = now.date() if can_use_today else (now.date() + timedelta(days=1))

                # Find the (batch_index)-th free date
                free_slots_found = 0
                while True:
                    if cur_date not in occupied_dates:
                        if free_slots_found == batch_index:
                            target_dt = datetime(cur_date.year, cur_date.month, cur_date.day, h, m, 0)
                            logger.info(f"Auto-Schedule [{media_type.upper()}]: Đã xếp lịch lúc {target_dt.strftime('%Y-%m-%d %H:%M:%S')} (Slot {time_str} ngày {target_dt.strftime('%d/%m/%Y')})")
                            return target_dt
                        free_slots_found += 1
                    cur_date += timedelta(days=1)
            finally:
                if close_db_after:
                    db.close()

        elif mode == "prime_time":
            prime_times = sched_cfg.get("prime_times", ["11:30", "17:30", "19:30", "21:30"])
            candidates = []
            for day in range(14):
                d = (now + timedelta(minutes=start_delay)).date() + timedelta(days=day)
                for pt in prime_times:
                    try:
                        h, m = map(int, pt.split(":"))
                        slot = datetime(d.year, d.month, d.day, h, m)
                        if slot > now + timedelta(minutes=start_delay):
                            candidates.append(slot)
                    except Exception:
                        pass
            if candidates and batch_index < len(candidates):
                return candidates[batch_index]

        # Default Interval Mode: each post is delayed by (batch_index * interval_minutes)
        interval_min = sched_cfg.get("interval_minutes", 60)
        return now + timedelta(minutes=start_delay + (batch_index * interval_min))

    def _scan_video_folder(self, root_dir: Path) -> List[PostJob]:
        """Scans for video subfolders or standalone video files."""
        created_jobs = []
        db = SessionLocal()
        queued_count = 0

        try:
            for item in sorted(root_dir.iterdir(), key=natural_sort_key):
                if item.is_dir() and not item.name.startswith("."):
                    v_files = [f for f in item.iterdir() if f.is_file() and f.suffix.lower() in VIDEO_EXTS]
                    if not v_files:
                        continue

                    target_v = v_files[0]
                    if not self._is_file_ready(target_v):
                        continue

                    existing = db.query(PostJob).filter(PostJob.source_path == str(item)).first()
                    if existing:
                        continue

                    cover_path = self._detect_cover_image(item)
                    audio_path = self._detect_audio_file(item, require_trending=False)
                    folder_name_clean = item.name.replace("_", " ").replace("-", " ")
                    meta = self._parse_metadata(item, default_title=folder_name_clean, batch_index=queued_count, media_type="video", db=db)

                    job = self._create_video_job(
                        db=db,
                        source_path=str(item),
                        raw_video_path=str(target_v),
                        cover_path=cover_path,
                        audio_path=audio_path,
                        meta=meta
                    )
                    if job:
                        created_jobs.append(job)
                        queued_count += 1

                elif item.is_file() and item.suffix.lower() in VIDEO_EXTS:
                    if not self._is_file_ready(item):
                        continue

                    existing = db.query(PostJob).filter(PostJob.source_path == str(item)).first()
                    if existing:
                        continue

                    # Check sibling cover image
                    cover_path = None
                    for ext in [".jpg", ".png", ".jpeg"]:
                        sib_cover = item.with_suffix(ext)
                        if sib_cover.exists():
                            cover_path = str(sib_cover)
                            break

                    title_clean = item.stem.replace("_", " ").replace("-", " ")
                    meta = self._parse_metadata(item, default_title=title_clean, batch_index=queued_count, media_type="video", db=db)

                    job = self._create_video_job(
                        db=db,
                        source_path=str(item),
                        raw_video_path=str(item),
                        cover_path=cover_path,
                        audio_path=None,
                        meta=meta
                    )
                    if job:
                        created_jobs.append(job)
                        queued_count += 1

        finally:
            db.close()

        return created_jobs

    def _scan_carousel_folder(self, root_dir: Path) -> List[PostJob]:
        """Scans for TikTok Carousel folders (sequence of images + cover + audio)."""
        created_jobs = []
        db = SessionLocal()
        queued_count = 0

        try:
            for item in sorted(root_dir.iterdir(), key=natural_sort_key):
                if not item.is_dir() or item.name.startswith("."):
                    continue

                all_imgs = sorted([
                    f for f in item.iterdir() if f.is_file() and f.suffix.lower() in IMAGE_EXTS
                ], key=natural_sort_key)

                if len(all_imgs) < 2:
                    continue

                existing = db.query(PostJob).filter(PostJob.source_path == str(item)).first()
                if existing:
                    continue

                cover_path = self._detect_cover_image(item)
                slide_imgs = [str(f) for f in all_imgs]

                # Auto trending audio for TikTok Carousel
                audio_path = self._detect_audio_file(item, require_trending=True)

                folder_name_clean = item.name.replace("_", " ").replace("-", " ")
                meta = self._parse_metadata(item, default_title=folder_name_clean, batch_index=queued_count, media_type="carousel", db=db)

                job = self._create_carousel_job(
                    db=db,
                    source_path=str(item),
                    slide_images=slide_imgs,
                    cover_path=cover_path,
                    audio_path=audio_path,
                    meta=meta
                )
                if job:
                    created_jobs.append(job)
                    queued_count += 1

        finally:
            db.close()

        return created_jobs

    def _create_video_job(
        self,
        db,
        source_path: str,
        raw_video_path: str,
        cover_path: Optional[str],
        audio_path: Optional[str],
        meta: Dict[str, Any]
    ) -> Optional[PostJob]:
        """Preprocesses video (BGM mix, cover insertion) and registers DB job."""
        job_uuid = f"vid_{int(time.time())}_{os.urandom(3).hex()}"
        out_video = str(self.rendered_dir / f"{job_uuid}.mp4")

        logger.info(f"Processing Video Job: {meta['title']} ({job_uuid})")

        current_v = raw_video_path

        # Step 1: Mix BGM if provided
        if audio_path and os.path.exists(audio_path):
            try:
                bgm_out = str(self.rendered_dir / f"bgm_{job_uuid}.mp4")
                self.media_proc.mix_background_music(
                    video_path=current_v,
                    bgm_path=audio_path,
                    output_path=bgm_out,
                    bgm_volume=self.config.get("defaults", {}).get("bgm_volume", 0.25),
                    keep_original=self.config.get("defaults", {}).get("keep_original_audio", True)
                )
                current_v = bgm_out
            except Exception as e:
                logger.error(f"Failed mixing BGM: {e}")

        # Step 2: Insert Cover frame if requested
        if "_with_cover" in Path(current_v).stem:
            logger.info("Video already has cover prepended. Skipping redundant re-encode.")
            shutil.copy2(current_v, out_video)
        elif cover_path and os.path.exists(cover_path) and self.config.get("defaults", {}).get("cover_as_first_frame", True):
            try:
                self.media_proc.prepend_cover_frame(
                    video_path=current_v,
                    cover_path=cover_path,
                    output_path=out_video,
                    duration=self.config.get("defaults", {}).get("cover_frame_duration", 0.5)
                )
            except Exception as e:
                logger.error(f"Failed prepending cover frame: {e}. Falling back to copy.")
                shutil.copy2(current_v, out_video)
        else:
            if current_v != out_video:
                shutil.copy2(current_v, out_video)

        # Step 3: If cover_path is missing, extract thumbnail from first frame
        if not cover_path or not os.path.exists(cover_path):
            cover_path = str(self.rendered_dir / f"{job_uuid}_thumb.jpg")
            try:
                self.media_proc.extract_cover_thumbnail(out_video, cover_path, 0.0)
            except Exception:
                cover_path = None

        new_job = PostJob(
            job_uuid=job_uuid,
            title=meta["title"],
            description=meta["description"],
            tags=json.dumps(meta["tags"], ensure_ascii=False),
            media_type="video",
            source_path=source_path,
            video_path=out_video,
            cover_path=cover_path,
            audio_path=audio_path,
            target_platforms=json.dumps(meta["platforms"], ensure_ascii=False),
            status="pending" if not meta["scheduled_at"] else "scheduled",
            scheduled_at=meta["scheduled_at"]
        )

        db.add(new_job)
        db.commit()
        db.refresh(new_job)
        sched_note = f" (Đã lập lịch lúc: {new_job.scheduled_at})" if new_job.scheduled_at else ""
        logger.info(f"Registered Video Job #{new_job.id}: {new_job.title}{sched_note}")
        return new_job

    def _create_carousel_job(
        self,
        db,
        source_path: str,
        slide_images: List[str],
        cover_path: Optional[str],
        audio_path: Optional[str],
        meta: Dict[str, Any]
    ) -> Optional[PostJob]:
        """
        Renders a TikTok carousel (photos + BGM + cover) into a ready-to-post 9:16 vertical video,
        so it can be posted to TikTok (photo or video), YouTube Shorts, and Facebook Reels.
        """
        job_uuid = f"car_{int(time.time())}_{os.urandom(3).hex()}"
        out_video = str(self.rendered_dir / f"{job_uuid}.mp4")

        logger.info(f"Processing Carousel Job: {meta['title']} with {len(slide_images)} slides and audio: {audio_path}")

        try:
            self.media_proc.generate_carousel_video(
                image_paths=slide_images,
                audio_path=audio_path,
                cover_path=cover_path,
                output_path=out_video,
                duration_per_slide=self.config.get("defaults", {}).get("carousel_seconds_per_image", 3.0),
                target_resolution=tuple(self.config.get("defaults", {}).get("carousel_resolution", [1080, 1920]))
            )
        except Exception as e:
            logger.error(f"Failed generating carousel video for {source_path}: {e}")
            return None

        new_job = PostJob(
            job_uuid=job_uuid,
            title=meta["title"],
            description=meta["description"],
            tags=json.dumps(meta["tags"], ensure_ascii=False),
            media_type="carousel",
            source_path=source_path,
            video_path=out_video,
            cover_path=cover_path,
            audio_path=audio_path,
            target_platforms=json.dumps(meta["platforms"], ensure_ascii=False),
            status="pending" if not meta["scheduled_at"] else "scheduled",
            scheduled_at=meta["scheduled_at"]
        )

        db.add(new_job)
        db.commit()
        db.refresh(new_job)
        sched_note = f" (Đã lập lịch lúc: {new_job.scheduled_at})" if new_job.scheduled_at else ""
        logger.info(f"Registered Carousel Job #{new_job.id}: {new_job.title}{sched_note}")
        return new_job
