"""
TikTok Uploader.
Supports:
1. Playwright Web Automation (TikTok Studio Web with saved cookies/profile).
2. Official TikTok Content Posting API v2.
Handles both Videos and Photo Carousels with Cover & BGM.
"""

import json
import logging
import os
from pathlib import Path
import random
import re
import time
from typing import Optional, Dict, Any, List
import requests

from uploaders.base import BaseUploader, UploadResult
from uploaders.browser_manager import BrowserManager

logger = logging.getLogger("uploader.tiktok")
logger.setLevel(logging.INFO)


class TikTokUploader(BaseUploader):
    def __init__(self, config: Dict[str, Any]):
        super().__init__("tiktok", config)
        self.auth_mode = config.get("auth_mode", "browser_cookies")
        self.cookies_file = config.get("cookies_file", "data/sessions/tiktok_cookies.json")
        self.browser_profile = config.get("browser_profile", "data/sessions/tiktok_profile")
        
        # API config
        self.api_access_token = config.get("api_access_token", "").strip()

    def is_configured(self) -> bool:
        """Check if cookies, browser profile, or API token exists."""
        if self.api_access_token:
            return True
        if Path(self.cookies_file).exists() and Path(self.cookies_file).stat().st_size > 10:
            return True
        if Path(self.browser_profile).exists() and any(Path(self.browser_profile).iterdir()):
            return True
        return False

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
        if not is_carousel and (not video_path or not os.path.exists(video_path)):
            return UploadResult(
                platform="tiktok",
                success=False,
                error_message=f"File video không tồn tại: {video_path}"
            )

        if not self.is_configured():
            return UploadResult(
                platform="tiktok",
                success=False,
                error_message=(
                    "TikTok chưa được cấu hình phiên đăng nhập! "
                    "Vui lòng chạy lệnh: python cli.py login --platform tiktok "
                    "hoặc dán cookies vào data/sessions/tiktok_cookies.json"
                )
            )

        if not is_carousel and video_path:
            video_path = self.prepare_video_with_cover(video_path, cover_path)

        # Decide between API vs Browser Automation
        if self.auth_mode == "api" and self.api_access_token:
            return self._upload_via_api(video_path, title, description, tags)
        else:
            return self._upload_via_browser(
                video_path=video_path,
                title=title,
                description=description,
                tags=tags,
                cover_path=cover_path,
                is_carousel=is_carousel,
                source_dir=source_dir,
                scheduled_at=scheduled_at
            )

    def _upload_via_api(
        self,
        video_path: str,
        title: str,
        description: str,
        tags: List[str]
    ) -> UploadResult:
        """Upload via TikTok Content Posting API v2."""
        try:
            logger.info("Khởi tạo upload TikTok qua Content Posting API...")
            init_url = "https://open.tiktokapis.com/v2/post/publish/video/init/"
            headers = {
                "Authorization": f"Bearer {self.api_access_token}",
                "Content-Type": "application/json; charset=UTF-8"
            }

            caption = description or title
            if tags:
                tag_str = " ".join([t if t.startswith("#") else f"#{t}" for t in tags])
                caption = f"{caption} {tag_str}"

            file_size = os.path.getsize(video_path)

            payload = {
                "post_info": {
                    "title": caption[:150],
                    "privacy_level": "PUBLIC_TO_EVERYONE",
                    "disable_duet": False,
                    "disable_comment": False,
                    "disable_stitch": False,
                    "video_cover_timestamp_ms": 500
                },
                "source_info": {
                    "source": "FILE_UPLOAD",
                    "video_size": file_size,
                    "chunk_size": file_size,
                    "total_chunk_count": 1
                }
            }

            res = requests.post(init_url, headers=headers, json=payload, timeout=30)
            data = res.json()

            if data.get("error", {}).get("code") != "ok":
                return UploadResult(
                    platform="tiktok",
                    success=False,
                    error_message=f"TikTok API Init Lỗi: {data.get('error', {}).get('message')}",
                    raw_response=data
                )

            publish_id = data["data"]["publish_id"]
            upload_url = data["data"]["upload_url"]

            logger.info("Đang tải dữ liệu video lên TikTok server...")
            upload_headers = {
                "Content-Type": "video/mp4",
                "Content-Range": f"bytes 0-{file_size - 1}/{file_size}"
            }
            with open(video_path, "rb") as vf:
                up_res = requests.put(upload_url, headers=upload_headers, data=vf, timeout=300)

            if up_res.status_code not in (200, 201):
                return UploadResult(
                    platform="tiktok",
                    success=False,
                    error_message=f"TikTok Binary Upload Lỗi: {up_res.text}"
                )

            logger.info(f"Tải video TikTok API thành công! Publish ID: {publish_id}")
            return UploadResult(
                platform="tiktok",
                success=True,
                post_id=publish_id,
                post_url="https://www.tiktok.com",
                raw_response=data
            )

        except Exception as e:
            logger.error(f"Lỗi TikTok API: {e}", exc_info=True)
            return UploadResult(platform="tiktok", success=False, error_message=str(e))

    def _upload_via_browser(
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
        """Automated upload to TikTok Studio Web via Playwright."""
        if not BrowserManager.is_playwright_installed():
            return UploadResult(
                platform="tiktok",
                success=False,
                error_message="Playwright chưa được cài đặt. Chạy: pip install playwright && playwright install chromium"
            )

        from playwright.sync_api import sync_playwright

        import re
        caption = description or title
        # Clean leading markdown headers e.g. '# Title' -> 'Title'
        caption = re.sub(r"^#+\s*", "", caption.strip())
        if tags:
            tag_str = " ".join([t if t.startswith("#") else f"#{t}" for t in tags])
            if tag_str not in caption:
                caption = f"{caption} {tag_str}"

        profile_dir = BrowserManager.get_profile_dir("tiktok")
        cookies = BrowserManager.load_cookies("tiktok")

        logger.info(f"Bắt đầu Playwright upload TikTok: {caption[:50]}...")

        try:
            with sync_playwright() as p:
                browser_args = [
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox"
                ]

                context = p.chromium.launch_persistent_context(
                    user_data_dir=str(profile_dir),
                    headless=False,  # Set to False to bypass bot detection on TikTok
                    channel="chrome",
                    args=browser_args,
                    permissions=["clipboard-read", "clipboard-write"],
                    viewport={"width": 1280, "height": 800}
                )

                if cookies:
                    try:
                        context.add_cookies(cookies)
                        logger.info(f"Đã nạp {len(cookies)} cookies vào context trình duyệt.")
                    except Exception as e:
                        logger.warning(f"Lỗi khi thêm cookies: {e}")

                page = context.pages[0] if context.pages else context.new_page()

                # Navigate to TikTok Studio Upload
                upload_urls = [
                    "https://www.tiktok.com/tiktokstudio/upload",
                    "https://www.tiktok.com/creator-center/upload"
                ]

                page.goto(upload_urls[0], wait_until="domcontentloaded", timeout=45000)
                time.sleep(3)

                # Check if redirected to login
                if "login" in page.url.lower():
                    context.close()
                    return UploadResult(
                        platform="tiktok",
                        success=False,
                        error_message="Phiên đăng nhập TikTok đã hết hạn! Vui lòng chạy lệnh: python cli.py login --platform tiktok"
                    )

                # Check if this is a Photo Carousel with source images
                carousel_imgs = []
                if is_carousel and source_dir and os.path.isdir(source_dir):
                    carousel_imgs = sorted(
                        [str(f) for f in Path(source_dir).iterdir() if f.is_file() and f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")],
                        key=lambda p: [int(t) if t.isdigit() else t.lower() for t in re.split(r'(\d+)', Path(p).name)]
                    )

                if carousel_imgs:
                    logger.info(f"Đang thực hiện đăng Photo Carousel nguyên bản ({len(carousel_imgs)} ảnh) lên TikTok Studio...")
                    return self._upload_photo_carousel(
                        context=context,
                        page=page,
                        images=carousel_imgs,
                        title=title,
                        description=description,
                        tags=tags,
                        scheduled_at=scheduled_at
                    )
                else:
                    logger.info("Đang thực hiện đăng Video lên TikTok Studio...")
                    return self._upload_video(
                        context=context,
                        page=page,
                        video_path=video_path,
                        title=title,
                        description=description,
                        tags=tags,
                        cover_path=cover_path,
                        scheduled_at=scheduled_at
                    )

        except Exception as e:
            logger.error(f"Lỗi Playwright TikTok: {e}", exc_info=True)
            return UploadResult(
                platform="tiktok",
                success=False,
                error_message=str(e)
            )

    def _upload_photo_carousel(
        self,
        context,
        page,
        images: List[str],
        title: str,
        description: str,
        tags: List[str],
        scheduled_at: Optional[Any] = None
    ) -> UploadResult:
        """Uploads multiple images natively as a Photo Carousel on TikTok Studio."""
        try:
            self._dismiss_popups(page)

            def _clear_drafts():
                for _ in range(3):
                    try:
                        discard = page.locator('button:has-text("Discard"), button:has-text("Hủy")').first
                        if discard.is_visible(timeout=1200):
                            discard.click(force=True)
                            time.sleep(1)
                            confirm_btns = page.locator('[role="dialog"] button:has-text("Discard"), .TUXModal button:has-text("Discard")').all()
                            for c_btn in confirm_btns:
                                if c_btn.is_visible():
                                    c_btn.click(force=True)
                                    time.sleep(1)
                    except Exception:
                        pass

            # 1. Switch to Photos tab
            logger.info("Chuyển sang tab Photos (Album ảnh vuốt ngang)...")
            _clear_drafts()
            try:
                photos_tab = page.locator('button[role="tab"]:has-text("Photos"), button:has-text("Photos"), [role="tab"]:has-text("Photos"), [role="tab"]:has-text("Ảnh")').first
                photos_tab.wait_for(state="visible", timeout=15000)
                photos_tab.click(force=True)
                time.sleep(2)
                _clear_drafts()
            except Exception as e:
                logger.warning(f"Không thể click tab Photos: {e}")

            # 2. Upload images to file input (must wait for multi-image input attached)
            logger.info(f"Đang nạp trực tiếp {len(images)} ảnh vào tab Photos...")
            photo_input = None
            for attempt in range(3):
                try:
                    photos_tab = page.locator('button[role="tab"]:has-text("Photos"), button:has-text("Photos"), [role="tab"]:has-text("Photos"), [role="tab"]:has-text("Ảnh")').first
                    if photos_tab.is_visible(timeout=2000):
                        photos_tab.click(force=True)
                        time.sleep(1.5)
                    _clear_drafts()
                    page.wait_for_selector('input[type="file"][multiple], input[accept*="image"]', state="attached", timeout=8000)
                    photo_input = page.locator('input[type="file"][multiple], input[accept*="image"]').first
                    if photo_input.is_visible() or photo_input.count() > 0:
                        break
                except Exception as ex_attempt:
                    logger.warning(f"Thử nạp tab Photos lần {attempt+1} chưa được: {ex_attempt}")
                    time.sleep(2)

            if not photo_input or photo_input.count() == 0:
                logger.info("Chưa bắt được photo input multiple, thử kích hoạt lại tab Photos...")
                photos_tab = page.locator('button[role="tab"]:has-text("Photos"), button:has-text("Photos"), [role="tab"]:has-text("Photos"), [role="tab"]:has-text("Ảnh")').first
                photos_tab.click(force=True)
                time.sleep(3)
                page.wait_for_selector('input[type="file"][multiple], input[accept*="image"]', state="attached", timeout=10000)
                photo_input = page.locator('input[type="file"][multiple], input[accept*="image"]').first

            photo_input.set_input_files(images)
            logger.info("Đã nạp toàn bộ ảnh, đang chờ TikTok xử lý album...")
            time.sleep(6)
            self._dismiss_popups(page)

            # Check if 'Discard this post?' modal popped up after file input
            not_now_btn = page.locator('button:has-text("Not now"), button:has-text("Không phải bây giờ")').first
            if not_now_btn.is_visible(timeout=1500):
                not_now_btn.click(force=True)
                time.sleep(1)

            # 3. Enter Title (max 90 chars)
            if title:
                logger.info("Đang nhập tiêu đề Photo Carousel...")
                title_input = page.locator('input[placeholder*="title" i], input.titleInput-JiU8Rn').first
                if title_input.is_visible(timeout=5000):
                    title_input.click(force=True)
                    title_input.fill(title[:90])
                    time.sleep(1)

            # 4. Enter Description & Hashtags
            caption_full = (description or "").strip()
            if tags and "#" not in caption_full:
                tag_str = " ".join([t if t.startswith("#") else f"#{t}" for t in tags])
                caption_full = f"{caption_full}\n{tag_str}".strip()

            if caption_full:
                logger.info("Đang nhập mô tả và hashtag vào Photo Carousel...")
                desc_editor = page.locator('div.public-DraftEditor-content, div[contenteditable="true"]').first
                if desc_editor.is_visible(timeout=5000):
                    desc_editor.click(force=True)
                    page.keyboard.press("Control+A")
                    page.keyboard.press("Backspace")
                    time.sleep(0.5)
                    try:
                        page.evaluate("(txt) => navigator.clipboard.writeText(txt)", caption_full)
                        time.sleep(0.3)
                        page.keyboard.press("Control+V")
                        time.sleep(1)
                    except Exception:
                        page.keyboard.type(caption_full, delay=5)
                    time.sleep(1)

            # 5. Add native trending sound
            self._select_photo_native_sound(page)
            self._dismiss_popups(page)

            # 6. Native Schedule or Post Now
            from datetime import datetime
            is_scheduling = False
            if scheduled_at and isinstance(scheduled_at, datetime):
                now_val = datetime.now(scheduled_at.tzinfo) if scheduled_at.tzinfo else datetime.now()
                is_scheduling = scheduled_at > now_val

            if is_scheduling:
                self._set_tiktok_schedule(page, scheduled_at)

            # 7. Click Post or Schedule button
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            time.sleep(2)
            if is_scheduling:
                logger.info("Nhấn nút Lên lịch (Schedule) Photo Carousel...")
                sched_loc = page.locator('button[data-e2e="post_video_button"], button:has-text("Schedule"), button:has-text("Lên lịch")').last
                if sched_loc.is_visible(timeout=3000):
                    btn_text = (sched_loc.inner_text() or '').strip().lower()
                    if not any(k in btn_text for k in ['schedule', 'lên lịch']):
                        raise RuntimeError("LỖI BẢO MẬT: Nút bấm trên TikTok không phải là 'Schedule' / 'Lên lịch'! Tuyệt đối không bấm nút 'Post' để tránh đăng ngay.")
                    sched_loc.scroll_into_view_if_needed()
                    time.sleep(1)
                    try:
                        sched_loc.click()
                    except Exception:
                        sched_loc.click(force=True)
                else:
                    raise RuntimeError("LỖI BẢO MẬT: Không tìm thấy nút 'Schedule' / 'Lên lịch' trên TikTok Studio!")
            else:
                logger.info("Nhấn nút Đăng (Post) Photo Carousel...")
                page.evaluate('''() => {
                    const btns = Array.from(document.querySelectorAll('button'));
                    const postBtn = btns.find(b => ['post', 'đăng'].includes((b.innerText || '').trim().toLowerCase()) && !b.disabled);
                    if (postBtn) {
                        postBtn.scrollIntoView({ behavior: 'smooth', block: 'center' });
                        postBtn.click();
                        return true;
                    }
                    return false;
                }''')

            # 7. Wait for redirect or confirmation
            confirmed = False
            for _ in range(25):
                time.sleep(1)
                if is_scheduling:
                    try:
                        confirm_btn = page.locator(
                            '[role="dialog"] button:has-text("Post now"), [role="dialog"] button:has-text("Đăng ngay"), '
                            '[role="dialog"] button:has-text("Schedule"), [role="dialog"] button:has-text("Lên lịch"), '
                            '.TUXModal button:has-text("Post now"), .TUXModal button:has-text("Schedule"), '
                            'div[class*="modal"] button:has-text("Post now"), div[class*="modal"] button:has-text("Schedule")'
                        ).first
                        if confirm_btn.is_visible(timeout=500):
                            btn_label = (confirm_btn.inner_text() or '').strip()
                            logger.info(f"Phát hiện popup xác nhận Photo Carousel ({btn_label}), bấm xác nhận...")
                            confirm_btn.click(force=True)
                            time.sleep(2)
                    except Exception:
                        pass
                curr = page.url
                if "content" in curr or "manage" in curr:
                    confirmed = True
                    break
                try:
                    body = page.inner_text("body").lower()
                    if any(k in body for k in ["your photo has been uploaded", "published", "quản lý bài viết", "đã tải lên", "posts 1", "manage your posts", "post another video"]):
                        confirmed = True
                        break
                except Exception:
                    pass

            logger.info(f"Photo Carousel TikTok kết quả: (Xác nhận: {confirmed})")
            try:
                page.screenshot(path="tiktok_carousel_scheduled_proof.png")
            except Exception:
                pass

            try:
                BrowserManager.save_cookies("tiktok", context.cookies())
            except Exception:
                pass

            time.sleep(2)
            context.close()

            if not confirmed:
                return UploadResult(
                    platform="tiktok",
                    success=False,
                    error_message="TikTok chưa chuyển hướng hoặc không xác nhận lịch đăng Photo Carousel (vui lòng kiểm tra tiktok_carousel_scheduled_proof.png)."
                )

            return UploadResult(
                platform="tiktok",
                success=True,
                post_id=f"tt_photo_{int(time.time())}",
                post_url="https://www.tiktok.com/tiktokstudio/content",
                raw_response={"message": "Uploaded as native Photo Carousel with trending sound"}
            )
        except Exception as e:
            logger.error(f"Lỗi khi đăng Photo Carousel: {e}", exc_info=True)
            context.close()
            return UploadResult(platform="tiktok", success=False, error_message=str(e))

    def _select_photo_native_sound(self, page) -> bool:
        """Picks a random trending sound from the '+ Add sound' modal on Photo Carousel."""
        try:
            logger.info("Mở popup thêm âm thanh (Add sound) cho Photo Carousel...")
            add_sound_btn = page.locator('button:has-text("Add sound"), button:has-text("Thêm âm thanh")').first
            if not add_sound_btn.is_visible(timeout=4000):
                return False

            add_sound_btn.click(force=True)
            time.sleep(3)

            use_btns = page.locator('button:has-text("Use"), button.MusicPickerView__addButton')
            count = use_btns.count()
            if count > 0:
                idx = random.randint(0, min(count - 1, 4))
                logger.info(f"Chọn bài nhạc trending #{idx + 1} cho Photo Carousel...")
                use_btns.nth(idx).click(force=True)
                time.sleep(2)
                return True
        except Exception as e:
            logger.warning(f"Không thể chọn nhạc cho photo carousel: {e}")
        return False

    def _set_tiktok_schedule(self, page, scheduled_at) -> bool:
        """Sets native date and time in TikTok Studio upload form."""
        from datetime import datetime
        if not scheduled_at or not isinstance(scheduled_at, datetime):
            return False

        logger.info(f"Đang thiết lập LÊN LỊCH NATIVE trên TikTok Studio lúc {scheduled_at.strftime('%d/%m/%Y %H:%M')}...")
        try:
            # 1. Dismiss any blocking dialogs
            self._dismiss_popups(page)

            # 2. Toggle Schedule Radio
            page.evaluate('''() => {
                const rad = document.querySelector('input[type="radio"][value="schedule"]');
                if (rad) {
                    rad.scrollIntoView({ behavior: 'smooth', block: 'center' });
                    rad.click();
                    if (rad.parentElement) rad.parentElement.click();
                }
            }''')
            time.sleep(1.5)

            is_sched = page.evaluate('''() => {
                const rad = document.querySelector('input[type="radio"][value="schedule"]');
                return rad ? (rad.checked || rad.getAttribute('aria-checked') === 'true') : false;
            }''')
            if not is_sched:
                sched_label = page.locator('label:has-text("Schedule"), label:has-text("Lên lịch")').last
                if sched_label.is_visible(timeout=3000):
                    sched_label.scroll_into_view_if_needed()
                    sched_label.click(force=True)
                    time.sleep(1.5)

            # 3. Target Date & Time values
            target_day = str(scheduled_at.day)
            target_hour = f"{scheduled_at.hour:02d}"
            rounded_min = (scheduled_at.minute // 5) * 5
            target_min = f"{rounded_min:02d}"

            # Check if modern Accessible Picker exists (aria-label="Select date")
            modern_date_picker = page.locator('div[role="combobox"][aria-label="Select date"]').first
            if modern_date_picker.is_visible(timeout=2000):
                logger.info(f"Sử dụng modern Picker cho ngày {target_day} và giờ {target_hour}:{target_min}...")
                
                # --- Modern Date Selection ---
                modern_date_picker.scroll_into_view_if_needed()
                time.sleep(0.5)
                d_val = (modern_date_picker.locator('.Picker__value').inner_text() or '').strip()
                
                target_month_name = scheduled_at.strftime("%B")  # e.g. "December" or "November"
                target_month_abbr = scheduled_at.strftime("%b")  # e.g. "Dec" or "Nov"
                
                # Check if current value already has the target month and day
                is_already_selected = (
                    (target_month_abbr in d_val or target_month_name in d_val or f"{scheduled_at.month}/{target_day}" in d_val) 
                    and target_day in d_val
                )
                
                if not is_already_selected:
                    logger.info(f"Ngày hiện tại là '{d_val}', đang chọn {target_month_name} ngày {target_day}...")
                    modern_date_picker.click(force=True)
                    time.sleep(1)
                    
                    # Check current calendar month in popup and advance if needed
                    try:
                        cur_month_el = page.locator('.DatePicker__titleMonth').first
                        if cur_month_el.is_visible(timeout=1000):
                            cur_month = cur_month_el.inner_text().strip()
                            if cur_month != target_month_name:
                                logger.info(f"Tháng trên lịch là '{cur_month}', cần '{target_month_name}'. Bấm Next month...")
                                next_btn = page.locator('button.DatePicker__nav[aria-label="Next month"], button[aria-label="Next month"]').first
                                if next_btn.is_visible(timeout=1000):
                                    next_btn.click(force=True)
                                    time.sleep(1)
                    except Exception as e:
                        logger.warning(f"Lỗi khi kiểm tra tháng DatePicker: {e}")
                    
                    day_btn = page.locator(f'button.DatePicker__day[aria-label*="{target_month_name}"]:text-is("{target_day}"), button.DatePicker__day:text-is("{target_day}"), button[class*="day"]:text-is("{target_day}")').first
                    day_btn.scroll_into_view_if_needed()
                    time.sleep(0.5)
                    day_btn.click(force=True)
                    logger.info(f"Đã chọn thành công ngày {target_day} {target_month_name}!")
                    time.sleep(1)
                else:
                    logger.info(f"Ngày {target_day} {target_month_name} đã được chọn sẵn ('{d_val}'), không cần mở lịch.")

                # --- Modern Time Selection ---
                modern_time_picker = page.locator('div[role="combobox"][aria-label="Select time"]').first
                modern_time_picker.scroll_into_view_if_needed()
                time.sleep(0.5)
                modern_time_picker.click(force=True)
                time.sleep(1.5)
                
                hour_btn = page.locator(f'button.TimePicker__item[aria-label="Hours {target_hour}"]').first
                hour_btn.scroll_into_view_if_needed()
                time.sleep(0.5)
                hour_btn.click(force=True)
                logger.info(f"Đã chọn giờ {target_hour}!")
                time.sleep(1)

                min_btn = page.locator(f'button.TimePicker__item[aria-label="Minutes {target_min}"]').first
                min_btn.scroll_into_view_if_needed()
                time.sleep(0.5)
                min_btn.click(force=True)
                logger.info(f"Đã chọn phút {target_min}!")
                time.sleep(1)

                # Close time picker by clicking trigger again
                modern_time_picker.click(force=True)
                time.sleep(1)

            else:
                # Fallback for older input-based calendar/timepicker
                logger.info(f"Sử dụng legacy fallback cho ngày {target_day} và giờ {target_hour}:{target_min}...")
                opened_date = page.evaluate('''() => {
                    const inputs = Array.from(document.querySelectorAll('.scheduled-picker input, input'));
                    const dateInp = inputs.find(i => /\\d{4}-\\d{2}-\\d{2}/.test(i.value));
                    if (dateInp) {
                        dateInp.scrollIntoView({ behavior: 'smooth', block: 'center' });
                        dateInp.click();
                        if (dateInp.parentElement) dateInp.parentElement.click();
                        return true;
                    }
                    return false;
                }''')
                time.sleep(1.5)

                day_clicked = page.evaluate(f'''() => {{
                    const days = Array.from(document.querySelectorAll('.calendar-wrapper span.day.valid, span.day.valid, span.day'));
                    const targetDaySpan = days.find(d => d.innerText.trim() === '{target_day}');
                    if (targetDaySpan) {{
                        targetDaySpan.click();
                        return true;
                    }}
                    return false;
                }}''')
                time.sleep(1)

                opened_time = page.evaluate('''() => {
                    const inputs = Array.from(document.querySelectorAll('.scheduled-picker input, input'));
                    const timeInp = inputs.find(i => /^\\d{2}:\\d{2}$/.test(i.value));
                    if (timeInp) {
                        timeInp.scrollIntoView({ behavior: 'smooth', block: 'center' });
                        timeInp.click();
                        if (timeInp.parentElement) timeInp.parentElement.click();
                        return true;
                    }
                    return false;
                }''')
                time.sleep(1.5)

                time_clicked = page.evaluate(f'''() => {{
                    let hOk = false, mOk = false;
                    const hItems = Array.from(document.querySelectorAll('.tiktok-timepicker-time-picker-container span.tiktok-timepicker-left, span.tiktok-timepicker-left'));
                    const targetH = hItems.find(x => x.innerText.trim() === '{target_hour}');
                    if (targetH) {{
                        targetH.scrollIntoView();
                        targetH.click();
                        hOk = true;
                    }}
                    const mItems = Array.from(document.querySelectorAll('.tiktok-timepicker-time-picker-container span.tiktok-timepicker-right, span.tiktok-timepicker-right'));
                    const targetM = mItems.find(x => x.innerText.trim() === '{target_min}');
                    if (targetM) {{
                        targetM.scrollIntoView();
                        targetM.click();
                        mOk = true;
                    }}
                    return {{ hOk, mOk }};
                }}''')
                time.sleep(1)

            # 4. Verify values
            vals = page.evaluate('''() => {
                const triggers = Array.from(document.querySelectorAll('div.Picker__trigger'));
                if (triggers.length > 0) {
                    return triggers.map(t => ({
                        label: t.getAttribute('aria-label'),
                        val: (t.querySelector('.Picker__value') || {}).innerText
                    }));
                }
                const inputs = Array.from(document.querySelectorAll('.scheduled-picker input'));
                return inputs.map(i => i.value);
            }''')
            logger.info(f"Giá trị thực tế trên ô nhập TikTok: {vals}")

            try:
                page.locator('.scheduled-title-container, div:has-text("When to post")').first.click(force=True)
                time.sleep(0.5)
            except Exception:
                pass
            return True
        except Exception as se:
            logger.warning(f"Lỗi khi cài đặt lịch trên TikTok Studio: {se}")
            return False

    def _upload_video(
        self,
        context,
        page,
        video_path: str,
        title: str,
        description: str,
        tags: List[str],
        cover_path: Optional[str] = None,
        scheduled_at: Optional[Any] = None
    ) -> UploadResult:
        """Uploads standard MP4 video to TikTok Studio with Sound & Cover and optional Native Schedule."""
        try:
            caption = (description or title).strip()
            if tags and "#" not in caption:
                tag_str = " ".join([t if t.startswith("#") else f"#{t}" for t in tags])
                caption = f"{caption}\n{tag_str}".strip()

            # Find file input iframe or main page
            logger.info("Đang chọn file video để upload...")
            try:
                file_input = page.wait_for_selector('input[type="file"]', state="attached", timeout=15000)
            except Exception:
                file_input = None

            if not file_input:
                for frame in page.frames:
                    try:
                        file_input = frame.wait_for_selector('input[type="file"]', state="attached", timeout=5000)
                        if file_input:
                            break
                    except Exception:
                        continue

            if not file_input:
                context.close()
                return UploadResult(
                    platform="tiktok",
                    success=False,
                    error_message="Không tìm thấy ô chọn file trên giao diện TikTok Studio!"
                )

            file_input.set_input_files(video_path)
            logger.info("Đã nạp file video, đang chờ TikTok xử lý...")
            time.sleep(6)
            self._dismiss_popups(page)

            # Native Cover Uploader
            # Native Cover: TikTok tự động chọn frame đầu tiên của video làm ảnh bìa (vốn đã là ảnh bìa cover thiết kế sẵn)
            # Tránh mở popup 'Edit cover' vì popup này không đóng bằng Escape và che khuất nút Đăng (Post)
            logger.info("Sử dụng ảnh bìa tự động trích xuất từ khung hình đầu tiên của video.")
            self._dismiss_popups(page)

            # Caption
            caption_selectors = [
                'div[contenteditable="true"]',
                '.public-DraftEditor-content',
                'textarea',
                '[data-text="true"]'
            ]
            caption_elem = None
            for sel in caption_selectors:
                try:
                    caption_elem = page.wait_for_selector(sel, timeout=10000)
                    if caption_elem:
                        break
                except Exception:
                    continue

            if caption_elem:
                logger.info("Đang nhập tiêu đề và hashtag vào editor...")
                try:
                    caption_elem.click(force=True)
                    time.sleep(0.5)
                    page.keyboard.press("Control+A")
                    page.keyboard.press("Backspace")
                    time.sleep(0.5)

                    copied = False
                    try:
                        page.evaluate("(txt) => navigator.clipboard.writeText(txt)", caption)
                        time.sleep(0.3)
                        page.keyboard.press("Control+V")
                        time.sleep(1.5)
                        val = page.evaluate("() => document.querySelector('div[contenteditable=\"true\"], .public-DraftEditor-content')?.innerText || ''")
                        if len(val.strip()) >= len(caption.strip()) * 0.8:
                            copied = True
                            logger.info(f"Đã paste caption thành công qua clipboard ({len(val)} ký tự).")
                    except Exception as e_clip:
                        logger.warning(f"Không thể paste qua clipboard: {e_clip}")

                    if not copied:
                        logger.info("Fallback: Nhập từng dòng văn bản với Shift+Enter...")
                        lines = caption.split("\n")
                        for idx_l, line_str in enumerate(lines):
                            if line_str:
                                page.keyboard.type(line_str, delay=2)
                            if idx_l < len(lines) - 1:
                                page.keyboard.press("Shift+Enter")
                                time.sleep(0.1)
                        time.sleep(1)

                except Exception as ce:
                    logger.warning(f"Lỗi nhập caption: {ce}")

            # Wait for upload completion
            logger.info("Đang đợi hoàn tất xử lý...")
            time.sleep(6)
            self._dismiss_popups(page)

            # Native Schedule or Post Now
            from datetime import datetime
            is_scheduling = False
            if scheduled_at and isinstance(scheduled_at, datetime):
                now_val = datetime.now(scheduled_at.tzinfo) if scheduled_at.tzinfo else datetime.now()
                is_scheduling = scheduled_at > now_val

            if is_scheduling:
                self._set_tiktok_schedule(page, scheduled_at)

            # Đảm bảo không còn modal 'Are you sure you want to exit?' (nhấn Cancel nếu có)
            try:
                page.evaluate('''() => {
                    const btns = Array.from(document.querySelectorAll('button, div[role="button"]'));
                    for (const b of btns) {
                        const t = (b.innerText || '').trim().toLowerCase();
                        if (t === 'cancel' || t === 'hủy') {
                            b.click();
                            return true;
                        }
                    }
                    return false;
                }''')
                time.sleep(1)
            except Exception:
                pass

            # Chờ video check hoàn tất nếu đang chạy để giảm thiểu popup cảnh báo
            try:
                for _ in range(8):
                    body_chk = page.inner_text("body").lower()
                    if "checking" not in body_chk and "đang kiểm tra" not in body_chk:
                        break
                    time.sleep(1)
            except Exception:
                pass

            # Scroll down to ensure post/schedule button is visible
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            time.sleep(1.5)

            # Post button or Schedule button
            time.sleep(2)
            if is_scheduling:
                logger.info("Nhấn nút Lên lịch (Schedule) Video TikTok...")
                sched_loc = page.locator('button[data-e2e="post_video_button"], button:has-text("Schedule"), button:has-text("Lên lịch")').last
                if sched_loc.is_visible(timeout=3000):
                    btn_text = (sched_loc.inner_text() or '').strip().lower()
                    if not any(k in btn_text for k in ['schedule', 'lên lịch']):
                        raise RuntimeError("LỖI BẢO MẬT: Nút bấm trên TikTok không phải là 'Schedule' / 'Lên lịch'! Tuyệt đối không bấm nút 'Post' để tránh đăng ngay.")
                    sched_loc.scroll_into_view_if_needed()
                    time.sleep(1)
                    try:
                        sched_loc.click()
                    except Exception:
                        sched_loc.click(force=True)
                else:
                    raise RuntimeError("LỖI BẢO MẬT: Không tìm thấy nút 'Schedule' / 'Lên lịch' trên TikTok Studio!")
            else:
                logger.info("Nhấn nút Đăng (Post) Video TikTok...")
                page.evaluate('''() => {
                    const btns = Array.from(document.querySelectorAll('button'));
                    const postBtn = btns.find(b => ['post', 'đăng'].includes((b.innerText || '').trim().toLowerCase()) && !b.disabled);
                    if (postBtn) {
                        postBtn.scrollIntoView({ behavior: 'smooth', block: 'center' });
                        postBtn.click();
                        return true;
                    }
                    return false;
                }''')

            confirmed = False
            for i in range(60):
                time.sleep(1)

                # Bấm xác nhận popup nếu TikTok hỏi 'Continue to post?' (kể cả khi Schedule) hoặc popup xác nhận lịch
                try:
                    confirm_btn = page.locator(
                        '[role="dialog"] button:has-text("Post now"), [role="dialog"] button:has-text("Đăng ngay"), '
                        '[role="dialog"] button:has-text("Schedule"), [role="dialog"] button:has-text("Lên lịch"), '
                        '.TUXModal button:has-text("Post now"), .TUXModal button:has-text("Schedule"), '
                        'div[class*="modal"] button:has-text("Post now"), div[class*="modal"] button:has-text("Schedule")'
                    ).first
                    if confirm_btn.is_visible(timeout=500):
                        btn_label = (confirm_btn.inner_text() or '').strip()
                        logger.info(f"Phát hiện popup xác nhận ({btn_label}), bấm xác nhận để tiếp tục quy trình...")
                        confirm_btn.click(force=True)
                        time.sleep(2)
                except Exception:
                    pass

                cur_url = page.url
                if "content" in cur_url or "manage" in cur_url:
                    confirmed = True
                    break
                try:
                    body = page.inner_text("body").lower()
                    if any(kw in body for kw in [
                        "video published", "your video has been uploaded", "quản lý bài viết",
                        "đã tải lên", "video scheduled", "đã lên lịch", "scheduled", "manage your posts",
                        "post another video"
                    ]):
                        confirmed = True
                        break
                except Exception:
                    pass

            logger.info(f"Video TikTok kết quả: (Xác nhận: {confirmed})")
            page.screenshot(path="tiktok_schedule_last_result.png")

            try:
                BrowserManager.save_cookies("tiktok", context.cookies())
            except Exception:
                pass

            time.sleep(2)
            context.close()

            if not confirmed:
                return UploadResult(
                    platform="tiktok",
                    success=False,
                    error_message="TikTok chưa chuyển hướng hoặc không xác nhận lịch đăng (vui lòng kiểm tra tiktok_schedule_last_result.png)."
                )

            return UploadResult(
                platform="tiktok",
                success=True,
                post_id=f"tt_{int(time.time())}",
                post_url="https://www.tiktok.com/tiktokstudio/content",
                raw_response={"message": "Uploaded via TikTok Studio Web Automation"}
            )
        except Exception as e:
            logger.error(f"Lỗi khi đăng Video: {e}", exc_info=True)
            context.close()
            return UploadResult(platform="tiktok", success=False, error_message=str(e))


    def _dismiss_popups(self, page):
        """Dismisses TikTok Studio intro tutorials, Joyride overlays, and dialogs."""
        try:
            # Handle discard modal for previous draft only if modal/dialog is present
            discard_btn = page.locator('.TUXModal button:has-text("Discard edits"), [role="dialog"] button:has-text("Discard edits"), .TUXModal button:has-text("Discard"), [role="dialog"] button:has-text("Discard")').first
            if discard_btn.is_visible(timeout=1000):
                discard_btn.click(force=True)
                time.sleep(1)

            page.evaluate('''() => {
                document.querySelectorAll("#react-joyride-portal, .react-joyride__overlay, [data-test-id='overlay']").forEach(el => el.remove());
                const popups = document.querySelectorAll('.TUXModal, [role="dialog"], #react-joyride-portal, .react-joyride__overlay');
                for (const pop of popups) {
                    const btns = Array.from(pop.querySelectorAll('button, div[role="button"]'));
                    for (const b of btns) {
                        const txt = (b.innerText || '').toLowerCase();
                        if (/got it|đã hiểu|next|tiếp|skip|bỏ qua|close|đóng|dismiss|exit/i.test(txt)) {
                            b.click();
                        }
                    }
                }
            }''')
        except Exception:
            pass

    def _select_tiktok_native_sound(self, page) -> bool:
        """
        Clicks TikTok's native video editor Sounds tab, selects a random trending song from 'For You',
        and saves it back to the project timeline.
        Requirement: 'cái tự động lồng nhạc là m chọn 1 bài nhạc bừa trên chỗ thêm nhạc của tiktok ấy'
        """
        try:
            logger.info("Đang mở trình biên tập âm thanh (Sounds Editor) trên TikTok Studio...")
            time.sleep(2)

            sound_entrance_selectors = [
                'button.editor-entrance:has-text("Sounds")',
                'button.editor-entrance:has-text("Âm thanh")',
                'button.editor-entrance',
                'button:has-text("Sounds")',
                'button:has-text("Âm thanh")'
            ]

            sound_btn = None
            for sel in sound_entrance_selectors:
                try:
                    el = page.locator(sel).first
                    if el.is_visible(timeout=3000):
                        sound_btn = el
                        logger.info(f"Đã tìm thấy nút mở Sounds: {sel}")
                        break
                except Exception:
                    continue

            if not sound_btn:
                logger.warning("Không tìm thấy nút 'Sounds' trên TikTok Studio. Sẽ giữ âm thanh gốc.")
                return False

            sound_btn.click(force=True)
            time.sleep(3)

            # Dismiss tutorial / phone mode dialog if present
            try:
                pop_btn = page.locator('button:has-text("Got it"), button:has-text("Đã hiểu")').first
                if pop_btn.is_visible(timeout=3000):
                    pop_btn.click()
                    time.sleep(1)
            except Exception:
                pass

            # Locate trending songs under 'For You' with dynamic wait
            add_btn_selectors = [
                'div[class*="MusicPanelMusicItem__operation"] button',
                'div[class*="MusicPanel"] button',
                'div[class*="MusicList"] button'
            ]
            add_btns = None
            for _ in range(8):
                for sel in add_btn_selectors:
                    loc = page.locator(sel)
                    if loc.count() > 0:
                        add_btns = loc
                        break
                if add_btns:
                    break
                time.sleep(1)

            btn_count = add_btns.count() if add_btns else 0
            logger.info(f"Phát hiện {btn_count} bài nhạc trending trên TikTok Editor.")

            song_name = "Trending Track"
            if btn_count > 0:
                titles = page.locator('div[class*="MusicPanelMusicItem__infoBasicTitle"]')
                idx = random.randint(0, min(btn_count - 1, 4))
                try:
                    if titles.count() > idx:
                        song_name = titles.nth(idx).inner_text().strip()
                except Exception:
                    pass
                logger.info(f"Chọn ngẫu nhiên bài nhạc #{idx + 1}: '{song_name}'")
                add_btns.nth(idx).click(force=True)
                time.sleep(3)

            # LUÔN ĐÓNG TRÌNH BIÊN TẬP VIDEO bằng nút Save (hoặc Cancel) để quay lại màn hình chính
            logger.info("Đóng trình biên tập video TikTok (nhấn Save/Cancel)...")
            time.sleep(1)
            save_btn = page.locator('button:has-text("Save"), button:has-text("Lưu")').last
            if save_btn.is_visible(timeout=4000):
                save_btn.click(force=True)
                time.sleep(4)
                logger.info(f"Đã lưu và đóng trình biên tập video TikTok thành công (nhạc: '{song_name}')!")
                return True
            else:
                cancel_btn = page.locator('button:has-text("Cancel"), button:has-text("Hủy")').first
                if cancel_btn.is_visible(timeout=3000):
                    cancel_btn.click(force=True)
                    time.sleep(2)
                else:
                    page.keyboard.press("Escape")
                    time.sleep(2)
                return False

        except Exception as e:
            logger.warning(f"Lỗi khi chọn nhạc trên TikTok Studio: {e} (vẫn tiếp tục đăng)")
            try:
                page.keyboard.press("Escape")
                time.sleep(1)
            except Exception:
                pass
            return False
