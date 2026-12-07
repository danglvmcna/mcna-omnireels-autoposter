"""
Facebook Reels Uploader.
Supports:
1. Meta Graph API (Official Reels Publishing API for Pages).
2. Playwright browser automation directly on Facebook Pages (ensures posting to Page, not personal profile).
"""

import json
import logging
import os
from pathlib import Path
import time
from typing import Optional, Dict, Any, List
import requests

from uploaders.base import BaseUploader, UploadResult

logger = logging.getLogger("uploader.facebook")
logger.setLevel(logging.INFO)


class FacebookReelsUploader(BaseUploader):
    def __init__(self, config: Dict[str, Any], platform_name: str = "facebook"):
        super().__init__(platform_name, config)
        self.platform_name = platform_name
        self.page_id = config.get("page_id", "").strip()
        self.page_url = config.get("page_url", "").strip()
        self.page_name = config.get("page_name", "").strip()
        self.access_token = config.get("page_access_token", "").strip()
        self.asset_id = config.get("asset_id", "").strip()
        self.cookies_file = config.get("cookies_file")
        self.browser_profile = config.get("browser_profile")
        self.api_version = "v19.0"

    def is_configured(self) -> bool:
        from uploaders.browser_manager import BrowserManager
        has_api = bool(self.page_id and self.access_token)
        cookies_p = Path(self.cookies_file) if self.cookies_file else BrowserManager.get_cookies_path(self.platform_name)
        profile_p = Path(self.browser_profile) if self.browser_profile else BrowserManager.get_profile_dir(self.platform_name)
        has_browser = cookies_p.exists() or (profile_p.exists() and any(profile_p.iterdir()))
        return has_api or has_browser

    def upload(
        self,
        video_path: str,
        title: str,
        description: str,
        tags: List[str],
        cover_path: Optional[str] = None,
        is_carousel: bool = False,
        source_dir: Optional[str] = None,
        scheduled_at: Optional[Any] = None
    ) -> UploadResult:
        if not os.path.exists(video_path):
            return UploadResult(
                platform=self.platform_name,
                success=False,
                error_message=f"File video không tồn tại: {video_path}"
            )

        if not self.is_configured():
            return UploadResult(
                platform=self.platform_name,
                success=False,
                error_message=f"Chưa cấu hình tài khoản Facebook ({self.platform_name})!"
            )

        if not is_carousel and video_path:
            video_path = self.prepare_video_with_cover(video_path, cover_path)

        auth_mode = self.config.get("auth_mode", "auto")
        if auth_mode == "graph_api" and (self.page_id and self.access_token):
            return self._upload_via_api(video_path, title, description, tags, cover_path, scheduled_at=scheduled_at)
        elif bool(self.page_id and self.access_token):
            return self._upload_via_api(video_path, title, description, tags, cover_path, scheduled_at=scheduled_at)
        else:
            return self._upload_via_browser(video_path, title, description, tags, cover_path, scheduled_at=scheduled_at)

    def _upload_via_api(
        self,
        video_path: str,
        title: str,
        description: str,
        tags: List[str],
        cover_path: Optional[str] = None,
        scheduled_at: Optional[Any] = None
    ) -> UploadResult:
        """Upload via Meta Graph API v19.0 for Facebook Pages."""
        try:
            caption = description or title
            if tags:
                tag_str = " ".join([t if t.startswith("#") else f"#{t}" for t in tags])
                if tag_str not in caption:
                    caption = f"{caption}\n\n{tag_str}"

            file_size = os.path.getsize(video_path)

            # PHASE 1: Initialize Reels Upload Session
            start_url = f"https://graph.facebook.com/{self.api_version}/{self.page_id}/video_reels"
            start_payload = {"upload_phase": "start", "access_token": self.access_token}
            res_start = requests.post(start_url, data=start_payload, timeout=30)
            data_start = res_start.json()

            if "video_id" not in data_start or "upload_url" not in data_start:
                err_msg = data_start.get("error", {}).get("message", res_start.text)
                return UploadResult(platform=self.platform_name, success=False,
                                    error_message=f"Facebook Phase 1 Thất bại: {err_msg}")

            video_id = data_start["video_id"]
            upload_url = data_start["upload_url"]
            logger.info(f"Facebook Reel Session: ID={video_id}")

            # PHASE 2: Upload Video Binary
            headers = {
                "Authorization": f"OAuth {self.access_token}",
                "offset": "0",
                "file_size": str(file_size),
                "Content-Type": "application/octet-stream"
            }
            with open(video_path, "rb") as vf:
                upload_res = requests.post(upload_url, headers=headers, data=vf, timeout=300)

            if upload_res.status_code not in (200, 201):
                return UploadResult(platform=self.platform_name, success=False,
                                    error_message=f"Facebook Phase 2 Thất bại: {upload_res.text}")

            # PHASE 3: Finish and Publish / Schedule
            finish_payload = {
                "upload_phase": "finish",
                "access_token": self.access_token,
                "video_id": video_id,
                "description": caption
            }
            from datetime import datetime
            if scheduled_at and isinstance(scheduled_at, datetime) and scheduled_at > datetime.now():
                finish_payload["video_state"] = "SCHEDULED"
                finish_payload["scheduled_publish_time"] = int(scheduled_at.timestamp())
            else:
                finish_payload["video_state"] = "PUBLISHED"

            res_finish = requests.post(start_url, data=finish_payload, timeout=60)
            data_finish = res_finish.json()

            if not data_finish.get("success", False):
                err_msg = data_finish.get("error", {}).get("message", res_finish.text)
                return UploadResult(platform=self.platform_name, success=False,
                                    error_message=f"Facebook Phase 3 Thất bại: {err_msg}")

            post_url = f"https://www.facebook.com/reel/{video_id}"
            logger.info(f"Xuất bản Facebook Reel thành công! URL: {post_url}")
            return UploadResult(platform=self.platform_name, success=True,
                                post_id=video_id, post_url=post_url)

        except Exception as e:
            logger.error(f"Lỗi upload Facebook API: {e}", exc_info=True)
            return UploadResult(platform=self.platform_name, success=False, error_message=str(e))

    def _upload_via_browser(
        self,
        video_path: str,
        title: str,
        description: str,
        tags: List[str],
        cover_path: Optional[str] = None,
        scheduled_at: Optional[Any] = None
    ) -> UploadResult:
        """Upload to Facebook Page Reels via Meta Business Suite reels_composer with optional Native Schedule."""
        from uploaders.browser_manager import BrowserManager

        if not BrowserManager.is_playwright_installed():
            return UploadResult(platform=self.platform_name, success=False,
                                error_message="Playwright chưa cài đặt.")

        from playwright.sync_api import sync_playwright

        profile_dir = Path(self.browser_profile) if self.browser_profile else BrowserManager.get_profile_dir(self.platform_name)
        cookies = None
        cookies_p = Path(self.cookies_file) if self.cookies_file else BrowserManager.get_cookies_path(self.platform_name)
        if cookies_p.exists():
            try:
                with open(cookies_p, "r", encoding="utf-8") as f:
                    cookies = BrowserManager.normalize_cookies(json.load(f))
            except Exception as e:
                logger.warning(f"Lỗi nạp cookies {cookies_p}: {e}")
        if not cookies:
            cookies = BrowserManager.load_cookies(self.platform_name)

        import re
        caption = description or title
        # Clean leading markdown headers e.g. '# Title' -> 'Title'
        caption = re.sub(r"^#+\s*", "", caption.strip())
        if tags:
            tag_str = " ".join([t if t.startswith("#") else f"#{t}" for t in tags])
            if tag_str not in caption:
                caption = f"{caption}\n\n{tag_str}"

        target_url = f"https://business.facebook.com/latest/reels_composer?asset_id={self.asset_id}" if self.asset_id else "https://business.facebook.com/latest/reels_composer"
        logger.info(f"Upload Facebook Reel qua Meta Business Suite cho '{self.page_name}': {target_url}")

        try:
            with sync_playwright() as p:
                context = p.chromium.launch_persistent_context(
                    user_data_dir=str(profile_dir),
                    headless=True,
                    channel="chrome",
                    args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
                    permissions=["clipboard-read", "clipboard-write"],
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
                    viewport={"width": 1400, "height": 900}
                )

                if cookies:
                    try:
                        context.add_cookies(cookies)
                        logger.info(f"Đã nạp {len(cookies)} cookies.")
                    except Exception as e:
                        logger.warning(f"Lỗi nạp cookies: {e}")

                page = context.pages[0] if context.pages else context.new_page()

                logger.info(f"Đang mở trang Meta Reels Composer: {target_url}")
                page.goto(target_url, wait_until="domcontentloaded", timeout=45000)
                time.sleep(6)

                if "login" in page.url.lower():
                    context.close()
                    return UploadResult(platform=self.platform_name, success=False,
                                        error_message="Phiên đăng nhập Facebook hết hạn! Vui lòng làm mới phiên bằng lệnh: python cli.py login --platform facebook")

                # Step 1: Chọn video qua nút 'Thêm video'
                logger.info("Đang tìm nút 'Thêm video'...")
                add_vid_btn = page.locator('div[role="button"]:has-text("Thêm video"), div[role="button"]:has-text("Add video"), button:has-text("Thêm video")').first
                if not add_vid_btn.is_visible(timeout=10000):
                    context.close()
                    return UploadResult(platform=self.platform_name, success=False,
                                        error_message="Không tìm thấy nút 'Thêm video' trên Meta Reels Composer!")

                with page.expect_file_chooser() as fc_info:
                    add_vid_btn.click()
                file_chooser = fc_info.value
                file_chooser.set_files(video_path)
                logger.info(f"Đã chọn file video: {video_path}, đang chờ render preview...")
                time.sleep(8)

                # Step 2: Điền Caption vào textbox
                logger.info("Đang điền nội dung caption Reel...")
                cap_box = page.locator('div[role="textbox"]').first
                if cap_box.is_visible(timeout=5000):
                    cap_box.click()
                    time.sleep(0.5)
                    page.evaluate('(text) => navigator.clipboard.writeText(text)', caption)
                    page.keyboard.press("Control+V")
                    time.sleep(1)
                    logger.info("Đã paste caption qua clipboard.")

                # Step 3: Bấm 'Tiếp' (Bước 1 -> Bước 2: Chỉnh sửa)
                logger.info("Bấm Tiếp (Bước 1 -> 2)...")
                page.locator('div[role="button"]:has-text("Tiếp"), button:has-text("Tiếp")').last.click()
                time.sleep(4)

                # Step 4: Bấm 'Tiếp' (Bước 2 -> Bước 3: Chia sẻ / Lên lịch)
                logger.info("Bấm Tiếp (Bước 2 -> 3)...")
                page.locator('div[role="button"]:has-text("Tiếp"), button:has-text("Tiếp")').last.click()
                time.sleep(4)

                # Step 5: Cuộn khung điều khiển lên đầu để lộ phần Lựa chọn lịch đăng
                page.evaluate("() => document.querySelectorAll('*').forEach(el => { if (el.scrollTop > 0) el.scrollTop = 0; })")
                time.sleep(1)

                from datetime import datetime
                is_scheduling = False
                if scheduled_at and isinstance(scheduled_at, datetime):
                    now_val = datetime.now(scheduled_at.tzinfo) if scheduled_at.tzinfo else datetime.now()
                    is_scheduling = scheduled_at > now_val

                if is_scheduling:
                    logger.info(f"Kích hoạt cấu hình Lên lịch đăng: {scheduled_at.strftime('%d/%m/%Y %H:%M')}...")
                    # Click tab 'Lên lịch'
                    page.evaluate("""() => {
                        const els = Array.from(document.querySelectorAll('*'));
                        const target = els.find(e => e.innerText && e.innerText.trim() === 'Lên lịch' && e.children.length === 0);
                        if (target) target.click();
                    }""")
                    time.sleep(2)

                    # Chọn Ngày
                    target_day = scheduled_at.day
                    target_month = scheduled_at.month
                    target_year = scheduled_at.year
                    MONTH_NAMES = {1: "January", 2: "February", 3: "March", 4: "April", 5: "May", 6: "June", 7: "July", 8: "August", 9: "September", 10: "October", 11: "November", 12: "December"}
                    target_month_en = MONTH_NAMES.get(target_month, "")
                    months_forward = (target_year - now_val.year) * 12 + (target_month - now_val.month)

                    date_inputs = page.locator('input[placeholder="dd/mm/yyyy"]').all()
                    for idx, d_inp in enumerate(date_inputs):
                        d_inp.click(force=True)
                        time.sleep(1)

                        if months_forward > 0:
                            for _ in range(months_forward):
                                next_month_btn = page.locator('div[role="button"]:has-text("Tháng tới"), [data-testid="ContextualLayerRoot"] :text("Tháng tới")').first
                                if next_month_btn.is_visible(timeout=2000):
                                    logger.info("Chuyển tháng trên lịch Facebook sang Tháng tới...")
                                    next_month_btn.click(force=True)
                                    time.sleep(1)

                        day_btn = page.locator(f'div[role="button"][aria-label*="{target_day} {target_month_en} {target_year}"], div[role="button"][aria-label*="{target_day} Tháng {target_month} {target_year}"]').first
                        if day_btn.is_visible(timeout=2000):
                            day_btn.click(force=True)
                            logger.info(f"Đã chọn ngày {target_day} trên lịch cho trường {idx}")
                        else:
                            d_inp.click(force=True)
                            page.keyboard.press("Control+A")
                            page.keyboard.press("Backspace")
                            page.keyboard.type(scheduled_at.strftime("%d/%m/%Y"), delay=50)
                            page.keyboard.press("Enter")
                            logger.info(f"Đã gõ trực tiếp ngày {scheduled_at.strftime('%d/%m/%Y')} cho trường {idx}")
                        time.sleep(1)

                    # Đặt Giờ và Phút
                    hour_inputs = page.locator('input[aria-label="giờ"]').all()
                    for idx, h in enumerate(hour_inputs):
                        h.click(force=True)
                        page.keyboard.press("Control+A")
                        page.keyboard.type(f"{scheduled_at.hour:02d}")
                        time.sleep(0.5)

                    min_inputs = page.locator('input[aria-label="phút"]').all()
                    for idx, m in enumerate(min_inputs):
                        m.click(force=True)
                        page.keyboard.press("Control+A")
                        page.keyboard.type(f"{scheduled_at.minute:02d}")
                        time.sleep(0.5)
                    logger.info(f"Đã thiết lập giờ đăng: {scheduled_at.strftime('%H:%M')}")

                    # Click ra ngoài để kích hoạt validation enable nút Lên lịch
                    try:
                        page.keyboard.press("Escape")
                        time.sleep(0.5)
                        page.locator('text="Lựa chọn lịch đăng"').first.click(force=True)
                        time.sleep(1)
                    except Exception:
                        pass

                # Step 6: Bấm nút hành động cuối cùng ('Lên lịch' hoặc 'Chia sẻ')
                btn_name = "Lên lịch" if is_scheduling else "Chia sẻ"
                logger.info(f"Đang click nút xuất bản '{btn_name}'...")
                final_btn = page.locator(f'div[role="button"]:has-text("{btn_name}"), button:has-text("{btn_name}")').last
                for _ in range(10):
                    if final_btn.get_attribute("aria-disabled") != "true":
                        break
                    time.sleep(0.5)
                final_btn.click()

                # Step 7: Chờ xác nhận thành công
                logger.info("Chờ hoàn tất đăng/lên lịch...")
                time.sleep(10)
                for _ in range(6):
                    if "reels_composer" not in page.url or page.locator('text="đã được lên lịch", text="scheduled", text="Đã lên lịch đăng thước phim", text="Đã xuất bản"').count() > 0:
                        logger.info("Meta Business Suite xác nhận thành công!")
                        break
                    time.sleep(3)

                # Lưu cookies mới
                try:
                    updated = context.cookies()
                    if updated:
                        BrowserManager.save_cookies(self.platform_name, updated)
                except Exception:
                    pass

                context.close()
                return UploadResult(
                    platform=self.platform_name,
                    success=True,
                    post_url=f"https://business.facebook.com/latest/posts/scheduled_posts?asset_id={self.asset_id}" if self.asset_id else target_url
                )

        except Exception as e:
            logger.error(f"Lỗi upload Facebook Page Reel ({self.platform_name}): {e}", exc_info=True)
            return UploadResult(
                platform=self.platform_name,
                success=False,
                error_message=str(e)
            )
