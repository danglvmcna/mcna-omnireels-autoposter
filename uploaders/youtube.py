"""
YouTube Shorts Uploader.
Supports:
1. YouTube Data API v3 (Resumable upload, category, tags, privacy, custom thumbnail).
2. Playwright browser upload fallback.
"""

from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
from typing import Optional, Dict, Any, List

from uploaders.base import BaseUploader, UploadResult

logger = logging.getLogger("uploader.youtube")
logger.setLevel(logging.INFO)


class YouTubeShortsUploader(BaseUploader):
    def __init__(self, config: Dict[str, Any]):
        super().__init__("youtube", config)
        self.client_secrets_file = config.get("client_secrets_file", "config/client_secret.json")
        self.token_file = config.get("token_file", "data/sessions/youtube_token.json")
        self.default_category = config.get("default_category_id", "22")

    def is_configured(self) -> bool:
        """Check if OAuth client secrets, active token, or browser cookies exist."""
        from uploaders.browser_manager import BrowserManager
        secrets_p = Path(self.client_secrets_file)
        token_p = Path(self.token_file)
        cookies_p = BrowserManager.get_cookies_path("youtube")
        profile_p = BrowserManager.get_profile_dir("youtube")
        return secrets_p.exists() or token_p.exists() or cookies_p.exists() or (profile_p.exists() and any(profile_p.iterdir()))

    def get_authenticated_service(self):
        """Builds YouTube service using Google OAuth2 credentials."""
        try:
            from google.oauth2.credentials import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
            from google.auth.transport.requests import Request
            from googleapiclient.discovery import build
        except ImportError:
            raise RuntimeError("Cần cài đặt: google-api-python-client google-auth-oauthlib google-auth-httplib2")

        SCOPES = [
            "https://www.googleapis.com/auth/youtube.upload",
            "https://www.googleapis.com/auth/youtube"
        ]

        creds = None
        token_path = Path(self.token_file)
        token_path.parent.mkdir(parents=True, exist_ok=True)

        if token_path.exists():
            try:
                creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
            except Exception as e:
                logger.warning(f"Lỗi đọc file token YouTube: {e}")

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception as e:
                    logger.warning(f"Lỗi refresh token: {e}")
                    creds = None

            if not creds:
                if not Path(self.client_secrets_file).exists():
                    raise FileNotFoundError(
                        f"Không tìm thấy file cấu hình OAuth {self.client_secrets_file}! "
                        "Vui lòng tải credentials client_secret.json từ Google Cloud Console."
                    )
                flow = InstalledAppFlow.from_client_secrets_file(self.client_secrets_file, SCOPES)
                creds = flow.run_local_server(port=8088, prompt="consent")

            with open(token_path, "w", encoding="utf-8") as token_f:
                token_f.write(creds.to_json())

        return build("youtube", "v3", credentials=creds)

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
                platform="youtube",
                success=False,
                error_message=f"File video không tồn tại: {video_path}"
            )

        if not self.is_configured():
            return UploadResult(
                platform="youtube",
                success=False,
                error_message="Chưa cấu hình tài khoản YouTube! Vui lòng nạp cookies: python cli.py import-cookies --platform youtube --file <file.json> hoặc chạy python cli.py login --platform youtube"
            )

        if not is_carousel and video_path:
            video_path = self.prepare_video_with_cover(video_path, cover_path)

        # Ensure #Shorts is in title or description to trigger YouTube Shorts indexing
        yt_title = title.strip()
        if "#Shorts" not in yt_title and "#shorts" not in yt_title:
            if len(yt_title) <= 90:
                yt_title = f"{yt_title} #Shorts"

        yt_description = description or title
        if "#Shorts" not in yt_description and "#shorts" not in yt_description:
            yt_description = f"{yt_description}\n\n#Shorts #Short #Reels"

        # Sanitize characters forbidden by YouTube (such as angle brackets < >)
        yt_title = yt_title.replace("<", "").replace(">", "")
        yt_description = yt_description.replace("<", "").replace(">", "")

        yt_tags = list(set([t.replace("#", "") for t in tags] + ["Shorts", "Short", "Reels"]))

        # Decide between API vs Browser Automation
        token_p = Path(self.token_file)
        secrets_p = Path(self.client_secrets_file)
        auth_mode = self.config.get("auth_mode", "auto")

        if auth_mode == "oauth2" and (token_p.exists() or secrets_p.exists()):
            return self._upload_via_api(video_path, yt_title, yt_description, yt_tags, cover_path, scheduled_at=scheduled_at)
        elif (token_p.exists() or secrets_p.exists()) and not BrowserManager.get_cookies_path("youtube").exists():
            return self._upload_via_api(video_path, yt_title, yt_description, yt_tags, cover_path, scheduled_at=scheduled_at)
        else:
            return self._upload_via_browser(video_path, yt_title, yt_description, yt_tags, cover_path, scheduled_at=scheduled_at)

    def _upload_via_api(
        self,
        video_path: str,
        title: str,
        description: str,
        tags: List[str],
        cover_path: Optional[str] = None,
        scheduled_at: Optional[Any] = None
    ) -> UploadResult:
        """Upload via official YouTube Data API v3."""
        try:
            from googleapiclient.http import MediaFileUpload
            from datetime import datetime

            youtube = self.get_authenticated_service()

            status_dict = {
                "privacyStatus": self.config.get("privacy", "public"),
                "selfDeclaredMadeForKids": False
            }
            if scheduled_at and isinstance(scheduled_at, datetime) and scheduled_at > datetime.now():
                status_dict["privacyStatus"] = "private"
                status_dict["publishAt"] = scheduled_at.strftime("%Y-%m-%dT%H:%M:%SZ")
                logger.info(f"Đặt lịch API YouTube: {status_dict['publishAt']}")

            body = {
                "snippet": {
                    "title": title[:100],
                    "description": description[:5000],
                    "tags": tags[:30],
                    "categoryId": str(self.default_category)
                },
                "status": status_dict
            }

            media = MediaFileUpload(
                video_path,
                chunksize=1024 * 1024 * 4,
                resumable=True,
                mimetype="video/mp4"
            )

            request = youtube.videos().insert(
                part="snippet,status",
                body=body,
                media_body=media
            )

            logger.info(f"Bắt đầu tải video lên YouTube Shorts qua API: {title}")
            response = None
            while response is None:
                status, response = request.next_chunk()
                if status:
                    logger.info(f"YouTube Upload API: {int(status.progress() * 100)}%")

            video_id = response.get("id")
            post_url = f"https://www.youtube.com/shorts/{video_id}"
            logger.info(f"Tải lên YouTube Shorts thành công! ID: {video_id} -> {post_url}")

            # Upload custom thumbnail if cover_path exists
            if cover_path and os.path.exists(cover_path):
                try:
                    logger.info(f"Đang đặt ảnh thumbnail YouTube: {cover_path}")
                    thumb_media = MediaFileUpload(cover_path, mimetype="image/jpeg")
                    youtube.thumbnails().set(
                        videoId=video_id,
                        media_body=thumb_media
                    ).execute()
                    logger.info("Đặt thumbnail YouTube thành công.")
                except Exception as te:
                    logger.warning(f"Không thể đặt thumbnail tùy chỉnh (kênh chưa xác minh SĐT?): {te}")

            return UploadResult(
                platform="youtube",
                success=True,
                post_id=video_id,
                post_url=post_url,
                raw_response=response
            )

        except Exception as e:
            logger.error(f"Lỗi khi upload lên YouTube Shorts qua API: {e}", exc_info=True)
            return UploadResult(
                platform="youtube",
                success=False,
                error_message=str(e)
            )

    def _upload_via_browser(
        self,
        video_path: str,
        title: str,
        description: str,
        tags: List[str],
        cover_path: Optional[str] = None,
        scheduled_at: Optional[Any] = None
    ) -> UploadResult:
        """Automated upload to YouTube Studio Web via Playwright."""
        from uploaders.browser_manager import BrowserManager
        import time

        if not BrowserManager.is_playwright_installed():
            return UploadResult(
                platform="youtube",
                success=False,
                error_message="Playwright chưa được cài đặt. Chạy: pip install playwright && playwright install chromium"
            )

        from playwright.sync_api import sync_playwright

        profile_dir = BrowserManager.get_profile_dir("youtube")
        cookies = BrowserManager.load_cookies("youtube")

        logger.info(f"Bắt đầu Playwright upload YouTube Shorts: {title[:50]}...")

        try:
            with sync_playwright() as p:
                browser_args = [
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox"
                ]

                context = p.chromium.launch_persistent_context(
                    user_data_dir=str(profile_dir),
                    headless=False,
                    channel="chrome",
                    args=browser_args,
                    viewport={"width": 1280, "height": 800}
                )

                if cookies:
                    try:
                        context.add_cookies(cookies)
                        logger.info(f"Đã nạp {len(cookies)} cookies vào context YouTube.")
                    except Exception as e:
                        logger.warning(f"Lỗi khi nạp cookies YouTube: {e}")

                page = context.pages[0] if context.pages else context.new_page()

                # Open YouTube Studio
                channel_id = self.config.get("channel_id", "").strip()
                if channel_id:
                    studio_url = f"https://studio.youtube.com/channel/{channel_id}?approve_browser_access=true"
                else:
                    studio_url = "https://studio.youtube.com/?approve_browser_access=true"
                logger.info(f"Đang mở YouTube Studio cho kênh: {studio_url}")
                page.goto(studio_url, wait_until="domcontentloaded", timeout=45000)
                time.sleep(3)

                # Check if unsupported browser prompt appears, click bypass link if present
                bypass_btn = page.locator('a:has-text("CHUYỂN THẲNG"), a:has-text("CHUYỂN"), a:has-text("CONTINUE")').first
                if bypass_btn.is_visible():
                    logger.info("Phát hiện banner xác nhận Studio, đang click chuyển tiếp...")
                    bypass_btn.click()
                    time.sleep(3)

                # Check if redirected to login
                current_url = page.url.lower()
                if "accounts.google.com" in current_url or "signin" in current_url or "servicelogin" in current_url:
                    context.close()
                    return UploadResult(
                        platform="youtube",
                        success=False,
                        error_message="Phiên đăng nhập YouTube chưa có hoặc đã hết hạn! Vui lòng chạy lệnh: python cli.py login --platform youtube hoặc dán cookies."
                    )

                # Look for Create button / Upload button
                logger.info("Đang tìm nút Tạo / Tải lên trong YouTube Studio...")
                create_btn = page.locator('button:has-text("Tạo"), button:has-text("Create"), [aria-label*="Tạo"], [aria-label*="Create"], #create-icon').first
                dash_upload = page.locator('#upload-icon, [aria-label*="Tải video lên"], [aria-label*="Upload videos"], button:has-text("Tải video lên"), #upload-button').first
                
                upload_item_clicked = False
                try:
                    create_btn.wait_for(state="visible", timeout=12000)
                    create_btn.click()
                    time.sleep(1)
                    upload_item = page.locator(':text("Tải video lên"), :text("Upload videos"), #text-item-0, tp-yt-paper-item:has-text("Upload"), tp-yt-paper-item:has-text("Tải video")').first
                    upload_item.wait_for(state="visible", timeout=5000)
                    upload_item.click()
                    upload_item_clicked = True
                    logger.info("Đã click Tạo -> Tải video lên.")
                except Exception as ex_c:
                    logger.warning(f"Không thể click Create qua menu ({ex_c}), thử nút Upload trực tiếp...")
                    try:
                        dash_upload.wait_for(state="visible", timeout=5000)
                        dash_upload.click()
                        upload_item_clicked = True
                        logger.info("Đã click nút Upload trực tiếp.")
                    except Exception as ex_d:
                        logger.warning(f"Không thể click dash_upload: {ex_d}")

                time.sleep(2)

                # Set input file
                file_input = page.locator('input[type="file"]')
                if not file_input.count():
                    page.wait_for_selector('input[type="file"]', state="attached", timeout=25000)
                
                logger.info(f"Đang đưa file video vào YouTube: {video_path}")
                page.set_input_files('input[type="file"]', video_path)

                # Wait for title textarea to appear
                logger.info("Chờ giao diện điền thông tin video...")
                page.wait_for_selector('#title-textarea #textbox, ytcp-social-suggestions-textbox[aria-label*="title"] #textbox, [aria-label*="Tiêu đề"] #textbox', timeout=30000)
                time.sleep(2)

                # 1. Fill Title
                title_box = page.locator('#title-textarea #textbox, ytcp-social-suggestions-textbox[aria-label*="title"] #textbox, [aria-label*="Tiêu đề"] #textbox').first
                if title_box.is_visible():
                    title_box.click()
                    page.keyboard.press("Control+A")
                    page.keyboard.press("Backspace")
                    time.sleep(0.3)
                    page.keyboard.insert_text(title[:100])
                    time.sleep(0.3)
                    page.evaluate("""(newTitle) => {
                        const el = document.querySelector('#title-textarea #textbox, ytcp-social-suggestions-textbox[aria-label*="title"] #textbox, [aria-label*="Tiêu đề"] #textbox');
                        if (el) {
                            el.innerText = newTitle;
                            el.dispatchEvent(new Event('input', { bubbles: true }));
                            el.dispatchEvent(new Event('change', { bubbles: true }));
                            el.dispatchEvent(new Event('blur', { bubbles: true }));
                        }
                    }""", title[:100])
                    logger.info(f"Đã điền tiêu đề: {title[:60]}")

                # 2. Fill Description
                desc_box = page.locator('#description-textarea #textbox, ytcp-social-suggestions-textbox[aria-label*="description"] #textbox, [aria-label*="Mô tả"] #textbox').first
                if desc_box.is_visible():
                    desc_box.click()
                    page.keyboard.press("Control+A")
                    page.keyboard.press("Backspace")
                    time.sleep(0.5)
                    desc_box.fill(description[:4500])
                    logger.info("Đã điền mô tả.")

                # 2.1 Nạp ảnh bìa Thumbnail / Cover nếu có
                if cover_path and os.path.exists(cover_path):
                    try:
                        logger.info(f"Đang kiểm tra và nạp ảnh bìa (thumbnail): {cover_path}")
                        thumb_input = page.locator('input#file-loader, ytcp-thumbnails-compact input[type="file"], input[type="file"][accept*="image"]').first
                        if thumb_input.count() > 0:
                            thumb_input.set_input_files(cover_path)
                            logger.info("Đã nạp file thumbnail vào YouTube Studio thành công.")
                            time.sleep(2)
                        else:
                            thumb_btn = page.locator('#select-button, [aria-label*="Tải hình thu nhỏ"], [aria-label*="Upload thumbnail"]').first
                            if thumb_btn.is_visible():
                                thumb_btn.click()
                                time.sleep(1)
                                page.locator('input[type="file"][accept*="image"]').first.set_input_files(cover_path)
                                logger.info("Đã nạp file thumbnail qua nút chọn ảnh.")
                                time.sleep(2)
                    except Exception as te:
                        logger.warning(f"Lưu ý về thumbnail YouTube Shorts: {te}")

                # 3. Handle 'Made for Kids' (Select 'Not made for kids') - use JS to bypass overlay interception
                try:
                    page.evaluate("""() => {
                        const radios = document.querySelectorAll('tp-yt-paper-radio-button, [role="radio"]');
                        for (const r of radios) {
                            const name = r.getAttribute('name') || '';
                            if (name.includes('NOT_MFK') || name === 'VIDEO_MADE_FOR_KIDS_NOT_MFK') {
                                r.click();
                                break;
                            }
                        }
                    }""")
                    logger.info("Đã chọn 'Không dành cho trẻ em' qua JS.")
                except Exception as e:
                    logger.warning(f"Không thể chọn Made for kids: {e}")

                time.sleep(1)

                # 4. Step through Next buttons - scoped inside ytcp-uploads-dialog to avoid matching tab buttons
                logger.info("Đang bấm Next qua các bước cài đặt...")
                for step in range(3):
                    try:
                        clicked = page.evaluate("""() => {
                            // Try scoped next button inside upload dialog first
                            const dialog = document.querySelector('ytcp-uploads-dialog');
                            if (dialog) {
                                const nextBtn = dialog.querySelector('#next-button button, ytcp-button#next-button button');
                                if (nextBtn && !nextBtn.disabled) {
                                    nextBtn.click();
                                    return true;
                                }
                            }
                            // Fallback: find by text
                            const allBtns = document.querySelectorAll('ytcp-button button, button');
                            for (const b of allBtns) {
                                const txt = b.innerText.trim();
                                if ((txt === 'Next' || txt === 'Tiếp theo' || txt === 'Tiếp') && !b.disabled) {
                                    const rect = b.getBoundingClientRect();
                                    if (rect.width > 0 && rect.height > 0) {
                                        b.click();
                                        return true;
                                    }
                                }
                            }
                            return false;
                        }""")
                        if clicked:
                            logger.info(f"Đã click Next (bước {step+1})")
                        time.sleep(2)
                    except Exception as e:
                        logger.warning(f"Lỗi click Next bước {step+1}: {e}")

                # 5. Visibility step: Select Public or Native Schedule
                is_scheduling = False
                if scheduled_at and isinstance(scheduled_at, datetime):
                    now_val = datetime.now(scheduled_at.tzinfo) if scheduled_at.tzinfo else datetime.now()
                    is_scheduling = scheduled_at > now_val

                if is_scheduling:
                    logger.info(f"Đang thực hiện LÊN LỊCH TRỰC TIẾP trên YouTube Shorts lúc {scheduled_at.strftime('%d/%m/%Y %H:%M')}...")
                    # Click Lên lịch container/accordion
                    page.evaluate("""() => {
                        const dialog = document.querySelector('ytcp-uploads-dialog');
                        if (!dialog) return;
                        const all = Array.from(dialog.querySelectorAll('#second-container, [name="SCHEDULE"], ytcp-visibility-scheduler, tp-yt-paper-radio-button, div'));
                        for (const el of all) {
                            const txt = (el.innerText || '').trim();
                            if (txt === 'Lên lịch' || txt === 'Schedule' || el.id === 'second-container') {
                                el.click();
                                return;
                            }
                        }
                    }""")
                    time.sleep(2)

                    # 1. Set Time
                    time_str = scheduled_at.strftime("%H:%M")
                    try:
                        time_input = page.locator('ytcp-uploads-dialog ytcp-time-of-day-picker input, ytcp-uploads-dialog input.tp-yt-paper-input').last
                        if time_input.is_visible():
                            time_input.click()
                            time_input.press("Control+A")
                            time_input.fill(time_str)
                            time_input.press("Enter")
                            time.sleep(1)
                            logger.info(f"Đã đặt giờ phát sóng YouTube: {time_str}")
                    except Exception as te:
                        logger.warning(f"Lỗi nhập giờ phát YouTube: {te}")

                    # 2. Set Date
                    try:
                        date_trigger = page.locator('ytcp-uploads-dialog #datepicker-trigger').first
                        if date_trigger.is_visible():
                            cur_txt = date_trigger.inner_text().strip()
                            target_d_str = f"{scheduled_at.day} thg {scheduled_at.month}"
                            if target_d_str not in cur_txt:
                                date_trigger.click(force=True)
                                time.sleep(1)
                                target_day = str(scheduled_at.day)
                                clicked_day = page.evaluate("""(targetDay) => {
                                    const days = Array.from(document.querySelectorAll('ytcp-date-picker .calendar-day:not(.disabled)'));
                                    for (const d of days) {
                                        if (d.innerText.trim() === targetDay) {
                                            d.click();
                                            return true;
                                        }
                                    }
                                    return false;
                                }""", target_day)
                                if not clicked_day:
                                    day_el = page.locator(f'ytcp-date-picker .calendar-day:not(.disabled):text-is("{target_day}")').first
                                    if day_el.is_visible():
                                        day_el.click(force=True)
                                time.sleep(1)
                            logger.info(f"Đã xác nhận ngày phát YouTube: {scheduled_at.strftime('%d/%m/%Y')}")
                    except Exception as de:
                        logger.warning(f"Lỗi chọn ngày phát YouTube: {de}")

                    time.sleep(2)
                else:
                    logger.info("Đang chọn chế độ Công khai (Public)...")
                    try:
                        page.evaluate("""() => {
                            const dialog = document.querySelector('ytcp-uploads-dialog');
                            const container = dialog || document;
                            const radios = container.querySelectorAll('tp-yt-paper-radio-button, [role="radio"]');
                            for (const r of radios) {
                                const name = r.getAttribute('name') || '';
                                const txt = (r.innerText || '').toLowerCase();
                                if (name === 'PUBLIC' || txt.includes('công khai') || txt.includes('public')) {
                                    r.click();
                                    break;
                                }
                            }
                        }""")
                        time.sleep(1.5)
                        logger.info("Đã chọn Public.")
                    except Exception as e:
                        logger.warning(f"Không thể chọn Public: {e}")

                # Capture real video URL from dialog
                post_url = "https://www.youtube.com"
                video_id = None
                try:
                    video_id = page.evaluate("""() => {
                        const dialog = document.querySelector('ytcp-uploads-dialog');
                        return dialog ? dialog.getAttribute('video-id') : null;
                    }""")
                    if video_id:
                        post_url = f"https://www.youtube.com/shorts/{video_id}"
                        logger.info(f"Video ID: {video_id} -> {post_url}")
                except Exception:
                    pass

                # 6. Click Publish / Schedule / Done via JS
                btn_action_name = "Lên lịch (Schedule)" if is_scheduling else "Xuất bản (Publish)"
                logger.info(f"Đang bấm nút {btn_action_name}...")
                try:
                    # Dismiss any check popup ('Đã hiểu' / 'Got it')
                    page.evaluate("""() => {
                        for (const b of document.querySelectorAll('button')) {
                            const txt = (b.innerText || '').trim();
                            if (txt === 'Đã hiểu' || txt === 'Got it' || txt === 'Bỏ qua') {
                                b.click();
                            }
                        }
                    }""")
                    time.sleep(1)

                    page.evaluate("""() => {
                        const dialog = document.querySelector('ytcp-uploads-dialog');
                        if (dialog) {
                            const doneBtn = dialog.querySelector('#done-button button');
                            if (doneBtn && !doneBtn.disabled) { doneBtn.click(); return; }
                        }
                        // Fallback by text
                        const allBtns = document.querySelectorAll('ytcp-button button, button');
                        for (const b of allBtns) {
                            const txt = (b.innerText || '').trim();
                            if ((txt === 'Publish' || txt === 'Xuất bản' || txt === 'Save' || txt === 'Lưu' || txt === 'Lên lịch' || txt === 'Schedule') && !b.disabled) {
                                b.click(); return;
                            }
                        }
                    }""")
                    time.sleep(2)

                    # Check if 'Đã hiểu' / 'Got it' popup appeared after clicking Schedule
                    page.evaluate("""() => {
                        for (const b of document.querySelectorAll('button')) {
                            const txt = (b.innerText || '').trim();
                            if (txt === 'Đã hiểu' || txt === 'Got it' || txt === 'Bỏ qua') {
                                b.click();
                            }
                        }
                    }""")
                    time.sleep(4)
                    try:
                        page.screenshot(path="yt_after_schedule.png")
                    except Exception:
                        pass
                    logger.info(f"Đã bấm nút {btn_action_name} trên YouTube. Đang chờ xử lý...")
                    
                    # Close share / processing dialog if shown
                    page.evaluate("""() => {
                        const dialogs = document.querySelectorAll('ytcp-video-share-dialog, ytcp-uploads-still-processing-dialog, [role="dialog"]');
                        for (const d of dialogs) {
                            const closeBtn = d.querySelector('#close-button button, button[aria-label="Đóng"], ytcp-button#close-button button');
                            if (closeBtn) { closeBtn.click(); break; }
                            for (const b of d.querySelectorAll('button')) {
                                if ((b.innerText || '').includes('Đóng') || (b.innerText || '').includes('Close')) {
                                    b.click(); break;
                                }
                            }
                        }
                    }""")
                    time.sleep(2)
                except Exception as e:
                    logger.warning(f"Lỗi click nút hoàn tất: {e}")

                # Verification pass: If immediate publish and video_id exists, ensure it is set to Public on edit page
                if not is_scheduling and video_id:
                    try:
                        logger.info(f"Đang kiểm tra và xác nhận trạng thái Công khai trên trang chi tiết: {video_id}...")
                        page.goto(f"https://studio.youtube.com/video/{video_id}/edit", wait_until="domcontentloaded", timeout=30000)
                        time.sleep(4)
                        bypass_b = page.locator('a:has-text("CHUYỂN THẲNG"), a:has-text("CHUYỂN")').first
                        if bypass_b.is_visible(timeout=2000):
                            bypass_b.click()
                            time.sleep(3)
                        
                        # Handle potential draft state if YouTube didn't finalize in upload dialog
                        draft_btn = page.locator('#action-1 button, button:has-text("Chỉnh sửa bản nháp")').first
                        if draft_btn.is_visible(timeout=3000):
                            logger.info("Video còn ở dạng bản nháp, đang hoàn thiện xuất bản qua wizard...")
                            draft_btn.click()
                            time.sleep(2)
                            page.evaluate('''() => {
                                const radios = document.querySelectorAll('tp-yt-paper-radio-button, [role="radio"]');
                                for (const r of radios) {
                                    if (r.getAttribute('name') === 'VIDEO_MADE_FOR_KIDS_NOT_MFK' || (r.innerText || '').includes('Không, đây không phải')) {
                                        r.click(); break;
                                    }
                                }
                            }''')
                            time.sleep(1)
                            for _ in range(3):
                                page.evaluate('''() => {
                                    const nextBtn = document.querySelector('#next-button button, ytcp-button#next-button button');
                                    if (nextBtn && !nextBtn.disabled) nextBtn.click();
                                }''')
                                time.sleep(1.5)
                            page.evaluate('''() => {
                                const radios = document.querySelectorAll('tp-yt-paper-radio-button, [role="radio"]');
                                for (const r of radios) {
                                    if (r.getAttribute('name') === 'PUBLIC' || (r.innerText || '').toLowerCase().includes('công khai')) {
                                        r.click(); break;
                                    }
                                }
                            }''')
                            time.sleep(1.5)
                            page.evaluate('''() => {
                                const btn = document.querySelector('#done-button button, #save-button button');
                                if (btn && !btn.disabled) btn.click();
                            }''')
                            time.sleep(4)
                            page.goto(f"https://studio.youtube.com/video/{video_id}/edit", wait_until="domcontentloaded", timeout=30000)
                            time.sleep(3)

                        vis_box = page.locator('ytcp-video-metadata-visibility').first
                        if vis_box.is_visible(timeout=5000):
                            cur_vis = vis_box.inner_text().strip()
                            if "Công khai" not in cur_vis:
                                logger.info(f"Video chưa ở chế độ Công khai (hiện tại: {cur_vis}). Đang đổi sang Công khai...")
                                vis_box.click()
                                time.sleep(1.5)
                                pub_r = page.locator('tp-yt-paper-radio-button[name="PUBLIC"]').first
                                if pub_r.is_visible(timeout=3000):
                                    pub_r.click()
                                time.sleep(1)
                                done_b = page.locator('#save-button button, button:has-text("Xong")').first
                                if done_b.is_visible(timeout=3000):
                                    done_b.click()
                                time.sleep(1.5)
                                save_b = page.locator('#save button, button:has-text("Lưu")').first
                                if save_b.is_visible(timeout=3000):
                                    save_b.click()
                                time.sleep(4)
                                cur_vis = vis_box.inner_text().strip()

                            if "Công khai" in cur_vis:
                                logger.info(f"XÁC NHẬN THÀNH CÔNG: Video {video_id} đã ở chế độ Công khai (Public).")
                            else:
                                logger.warning(f"CẢNH BÁO: Chưa thể xác nhận trạng thái Công khai cho {video_id} (hiện tại: {cur_vis})")
                    except Exception as ve:
                        logger.warning(f"Lỗi trong bước kiểm tra trạng thái: {ve}")

                # Save updated cookies
                try:
                    updated_cookies = context.cookies()
                    if updated_cookies:
                        BrowserManager.save_cookies("youtube", updated_cookies)
                except Exception:
                    pass

                context.close()
                logger.info(f"Xuất bản YouTube Shorts thành công! URL: {post_url}")
                return UploadResult(
                    platform="youtube",
                    success=True,
                    post_url=post_url
                )

        except Exception as e:
            try:
                page.screenshot(path="yt_upload_error.png")
            except Exception:
                pass
            logger.error(f"Lỗi khi upload YouTube Shorts qua trình duyệt: {e}", exc_info=True)
            return UploadResult(
                platform="youtube",
                success=False,
                error_message=str(e)
            )
