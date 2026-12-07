"""
Publisher orchestrator: Coordinates multi-platform publishing for PostJob instances.
"""

from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import re
import shutil
from typing import Dict, Any, List, Optional, Tuple

from core.database import SessionLocal, PostJob, PlatformPublishLog
from uploaders.base import BaseUploader, UploadResult
from uploaders.youtube import YouTubeShortsUploader
from uploaders.facebook import FacebookReelsUploader
from uploaders.tiktok import TikTokUploader

logger = logging.getLogger("publisher")
logger.setLevel(logging.INFO)


class Publisher:
    def __init__(self, accounts_config_path: str = "config/accounts.json", settings_path: str = "config/settings.json"):
        self.base_dir = Path(__file__).resolve().parent.parent
        self.accounts_config_path = self.base_dir / accounts_config_path
        self.settings_path = self.base_dir / settings_path
        self.load_configs()
        self.init_uploaders()

    def load_configs(self):
        if self.accounts_config_path.exists():
            with open(self.accounts_config_path, "r", encoding="utf-8") as f:
                self.accounts_config = json.load(f)
        else:
            self.accounts_config = {}

        if self.settings_path.exists():
            with open(self.settings_path, "r", encoding="utf-8") as f:
                self.settings = json.load(f)
        else:
            self.settings = {}

    def init_uploaders(self):
        self.uploaders: Dict[str, BaseUploader] = {
            "tiktok": TikTokUploader(self.accounts_config.get("tiktok", {})),
            "youtube": YouTubeShortsUploader(self.accounts_config.get("youtube", {})),
            "facebook": FacebookReelsUploader(self.accounts_config.get("facebook", {}), platform_name="facebook"),
            "facebook_2": FacebookReelsUploader(self.accounts_config.get("facebook_2", {}), platform_name="facebook_2")
        }

    def reload(self):
        self.load_configs()
        self.init_uploaders()

    def _get_platform_content(
        self,
        source_path: Optional[str],
        platform: str,
        default_title: str,
        default_desc: str,
        default_tags: List[str]
    ) -> Tuple[str, str, List[str]]:
        """
        Retrieves platform-tailored caption, title, and tags from source directory if present.
        E.g. caption_*_tiktok.md, caption_facebook.md, caption_youtube.md, etc.
        """
        if not source_path or not os.path.isdir(source_path):
            return default_title, default_desc, default_tags

        p = Path(source_path)
        p_name = "facebook" if "facebook" in platform.lower() else platform.lower()

        candidates = []
        for f in p.iterdir():
            if f.is_file() and f.suffix.lower() in [".md", ".txt"]:
                s = f.stem.lower()
                if p_name in s:
                    candidates.append(f)
                elif p_name == "facebook" and ("fb" in s or "reels" in s):
                    candidates.append(f)
                elif p_name == "youtube" and ("shorts" in s or "yt" in s):
                    candidates.append(f)

        if candidates:
            # Sort: give highest priority to files containing 'caption'
            candidates.sort(key=lambda x: 0 if "caption" in x.name.lower() else 1)
            target_f = candidates[0]
            try:
                content = target_f.read_text(encoding="utf-8", errors="ignore").strip()
                if content:
                    lines = [line.strip() for line in content.splitlines() if line.strip()]
                    title = re.sub(r"^#+\s*", "", lines[0]).strip()[:100] if lines else default_title
                    desc = content
                    extracted_tags = re.findall(r"#[A-Za-z0-9_À-ỹ]+", content)
                    tags = list(dict.fromkeys(default_tags + extracted_tags)) if extracted_tags else default_tags
                    logger.info(f"Đã tìm thấy caption chuyên biệt cho {platform.upper()}: {target_f.name}")
                    return title, desc, tags
            except Exception as e:
                logger.warning(f"Lỗi đọc file caption chuyên biệt {target_f.name}: {e}")

        return default_title, default_desc, default_tags

    def publish_job(self, job_id: int) -> bool:
        """Executes upload of a specific job across its target platforms."""
        db = SessionLocal()
        job: PostJob = db.query(PostJob).filter(PostJob.id == job_id).first()

        if not job:
            logger.error(f"Job ID {job_id} không tìm thấy!")
            db.close()
            return False

        if job.status == "processing":
            logger.info(f"Job #{job.id} đang được xử lý bởi tiến trình khác.")
            db.close()
            return False

        job.status = "processing"
        job.updated_at = datetime.now(timezone.utc)
        db.commit()

        raw_targets = json.loads(job.target_platforms) if job.target_platforms else ["tiktok", "youtube", "facebook", "facebook_2"]
        if job.media_type == "carousel":
            # Carousel is native photo slide format, strictly for TikTok
            target_platforms = [p for p in raw_targets if p == "tiktok"]
            if not target_platforms:
                target_platforms = ["tiktok"]
        else:
            target_platforms = raw_targets
            # Ensure that if facebook is targeted, both facebook channels are included
            if "facebook" in target_platforms and "facebook_2" not in target_platforms:
                target_platforms.append("facebook_2")
        tags = json.loads(job.tags) if job.tags else []

        overall_success = True
        has_failure = False

        try:
            for platform in target_platforms:
                uploader = self.uploaders.get(platform)
                if not uploader:
                    logger.warning(f"Không có uploader cho nền tảng: {platform}")
                    continue

                # Bỏ qua nếu nền tảng này đã được xuất bản/lên lịch thành công trước đó (tránh trùng lặp khi retry)
                existing_success = db.query(PlatformPublishLog).filter(
                    PlatformPublishLog.job_id == job.id,
                    PlatformPublishLog.platform == platform,
                    PlatformPublishLog.status == "success"
                ).first()
                if existing_success:
                    logger.info(f"Nền tảng {platform.upper()} đã đăng/lên lịch thành công trước đó ({existing_success.post_url}). Bỏ qua.")
                    continue

                # Automatically extract platform-tailored caption/tags from folder if available
                plat_title, plat_desc, plat_tags = self._get_platform_content(
                    source_path=job.source_path,
                    platform=platform,
                    default_title=job.title,
                    default_desc=job.description,
                    default_tags=tags
                )

                logger.info(f"Đang đăng Job #{job.id} ('{plat_title}') lên {platform.upper()}...")

                try:
                    res: UploadResult = uploader.upload(
                        video_path=job.video_path,
                        title=plat_title,
                        description=plat_desc,
                        tags=plat_tags,
                        cover_path=job.cover_path,
                        is_carousel=(job.media_type == "carousel"),
                        source_dir=job.source_path,
                        scheduled_at=job.scheduled_at
                    )
                except Exception as ex:
                    res = UploadResult(
                        platform=platform,
                        success=False,
                        error_message=f"Ngoại lệ uploader: {str(ex)}"
                    )

                # Record log in DB
                log_entry = PlatformPublishLog(
                    job_id=job.id,
                    platform=platform,
                    status="success" if res.success else "failed",
                    post_id=res.post_id,
                    post_url=res.post_url,
                    response_data=json.dumps(res.raw_response, ensure_ascii=False) if res.raw_response else None,
                    published_at=datetime.now(timezone.utc) if res.success else None,
                    error_log=res.error_message
                )
                db.add(log_entry)
                db.commit()

                if not res.success:
                    overall_success = False
                    has_failure = True
                    logger.error(f"Đăng lên {platform} thất bại: {res.error_message}")
                else:
                    logger.info(f"Đăng lên {platform} THÀNH CÔNG! Post URL: {res.post_url}")

            # Update final job status
            if overall_success:
                job.status = "completed"
                self._archive_job(job)
            elif has_failure:
                # If at least one succeeded and one failed: partial_failed; if all failed: failed
                any_success = db.query(PlatformPublishLog).filter(
                    PlatformPublishLog.job_id == job.id,
                    PlatformPublishLog.status == "success"
                ).first()
                job.status = "partial_failed" if any_success else "failed"
            else:
                job.status = "completed"

            job.updated_at = datetime.now(timezone.utc)
            db.commit()

        except Exception as e:
            logger.error(f"Lỗi không mong muốn trong khi xuất bản Job #{job.id}: {e}", exc_info=True)
            job.status = "failed"
            job.error_message = str(e)
            job.updated_at = datetime.now(timezone.utc)
            db.commit()
            overall_success = False

        finally:
            db.close()

        return overall_success

    def _archive_job(self, job: PostJob):
        """Moves source folder/file to processed/ archive."""
        auto_archive = self.settings.get("general", {}).get("auto_archive_success", True)
        if not auto_archive:
            return

        archive_dir = self.base_dir / self.settings.get("general", {}).get("archive_folder", "processed")
        archive_dir.mkdir(parents=True, exist_ok=True)

        source_p = Path(job.source_path)
        if source_p.exists():
            # Only move if source is inside the workspace's input directory
            try:
                source_p.resolve().relative_to((self.base_dir / "input").resolve())
            except ValueError:
                logger.info(f"Thư mục nguồn bên ngoài ({source_p}) được giữ nguyên vẹn, không di chuyển.")
                return

            target_dest = archive_dir / source_p.name
            # If target already exists, append timestamp
            if target_dest.exists():
                target_dest = archive_dir / f"{source_p.stem}_{int(datetime.now().timestamp())}{source_p.suffix}"
            try:
                shutil.move(str(source_p), str(target_dest))
                logger.info(f"Đã chuyển nguồn {source_p.name} vào kho lưu trữ: {target_dest}")
            except Exception as e:
                logger.warning(f"Không thể di chuyển nguồn vào archive: {e}")
