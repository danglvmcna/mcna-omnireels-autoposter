"""
Continuous background runner and scheduler.
Monitors input folders and processes queue at configured intervals.
"""

from datetime import datetime, timezone
import logging
import threading
import time
from typing import Optional

from core.database import SessionLocal, PostJob
from core.folder_watcher import FolderWatcher
from core.publisher import Publisher

logger = logging.getLogger("scheduler")
logger.setLevel(logging.INFO)


class AutoPosterScheduler:
    def __init__(self):
        self.watcher = FolderWatcher()
        self.publisher = Publisher()
        self.is_running = False
        self._thread: Optional[threading.Thread] = None

    def start(self):
        """Starts background loop in a separate daemon thread."""
        if self.is_running:
            logger.info("Scheduler đang chạy.")
            return

        self.is_running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        logger.info("AutoPoster Scheduler đã khởi động nền thành công!")

    def stop(self):
        """Stops background loop."""
        self.is_running = False
        logger.info("AutoPoster Scheduler đã dừng.")

    def run_one_cycle(self):
        """Executes a single scan and dispatch cycle immediately."""
        try:
            # 1. Scan folders for new videos & carousels
            new_jobs = self.watcher.scan_all()
            if new_jobs:
                logger.info(f"Đã phát hiện và nạp {len(new_jobs)} bài đăng mới vào hàng đợi.")

            # 2. Process ready jobs
            db = SessionLocal()
            try:
                now = datetime.now()
                ready_jobs = db.query(PostJob).filter(
                    (PostJob.status == "pending") |
                    ((PostJob.status == "scheduled") & (PostJob.scheduled_at <= now))
                ).order_by(PostJob.created_at.asc()).all()

                for job in ready_jobs:
                    logger.info(f"Tiến hành xuất bản Job #{job.id}: {job.title}")
                    self.publisher.publish_job(job.id)

            finally:
                db.close()

        except Exception as e:
            logger.error(f"Lỗi trong chu kỳ scheduler: {e}", exc_info=True)

    def _run_loop(self):
        while self.is_running:
            interval = self.watcher.config.get("general", {}).get("scan_interval_seconds", 30)
            self.run_one_cycle()

            # Sleep in small slices to respond to stop signal quickly
            for _ in range(int(interval * 2)):
                if not self.is_running:
                    break
                time.sleep(0.5)


# Global singleton instance
scheduler_instance = AutoPosterScheduler()
