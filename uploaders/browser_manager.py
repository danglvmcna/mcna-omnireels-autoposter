"""
Browser automation session manager using Playwright.
Supports:
- Persistent profile directories (no need to log in repeatedly).
- Saving and loading cookies (JSON).
- Interactive headed login for TikTok, Facebook, YouTube.
"""

import json
import logging
import os
from pathlib import Path
from typing import Optional, Dict, Any, List

logger = logging.getLogger("browser_manager")
logger.setLevel(logging.INFO)

BASE_DIR = Path(__file__).resolve().parent.parent
SESSIONS_DIR = BASE_DIR / "data" / "sessions"
SESSIONS_DIR.mkdir(parents=True, exist_ok=True)


class BrowserManager:
    @staticmethod
    def is_playwright_installed() -> bool:
        try:
            import playwright
            return True
        except ImportError:
            return False

    @staticmethod
    def get_cookies_path(platform: str) -> Path:
        return SESSIONS_DIR / f"{platform}_cookies.json"

    @staticmethod
    def get_profile_dir(platform: str) -> Path:
        p_dir = SESSIONS_DIR / f"{platform}_profile"
        p_dir.mkdir(parents=True, exist_ok=True)
        return p_dir

    @classmethod
    def list_chrome_profiles(cls) -> List[Dict[str, str]]:
        """Scans Google Chrome User Data to list all local profiles with display names and emails."""
        local_state_path = os.path.expandvars(r'%LOCALAPPDATA%\Google\Chrome\User Data\Local State')
        profiles = []
        if os.path.exists(local_state_path):
            try:
                with open(local_state_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                info_cache = data.get("profile", {}).get("info_cache", {})
                for p_id, p_info in info_cache.items():
                    profiles.append({
                        "id": p_id,
                        "name": p_info.get("name", "N/A"),
                        "email": p_info.get("user_name", ""),
                    })
            except Exception as e:
                logger.warning(f"Error reading Chrome Local State: {e}")
        return profiles

    @classmethod
    def save_cookies(cls, platform: str, cookies: List[Dict[str, Any]]) -> str:
        cookie_file = cls.get_cookies_path(platform)
        with open(cookie_file, "w", encoding="utf-8") as f:
            json.dump(cookies, f, indent=2, ensure_ascii=False)
        logger.info(f"Đã lưu cookies cho {platform} tại {cookie_file}")
        return str(cookie_file)

    @classmethod
    def normalize_cookies(cls, raw_cookies: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Normalizes Cookie-Editor or browser JSON cookies to Playwright compliant schema."""
        clean = []
        for c in raw_cookies:
            item = {
                "name": c.get("name"),
                "value": c.get("value"),
                "domain": c.get("domain"),
                "path": c.get("path", "/")
            }
            if "secure" in c and c["secure"] is not None:
                item["secure"] = bool(c["secure"])
            if "httpOnly" in c and c["httpOnly"] is not None:
                item["httpOnly"] = bool(c["httpOnly"])
            exp = c.get("expirationDate") or c.get("expires")
            if exp:
                item["expires"] = float(exp)
            ss = c.get("sameSite")
            if ss:
                s = str(ss).lower()
                if s in ("no_restriction", "none"):
                    item["sameSite"] = "None"
                elif s == "lax":
                    item["sameSite"] = "Lax"
                elif s == "strict":
                    item["sameSite"] = "Strict"
            clean.append(item)
        return clean

    @classmethod
    def load_cookies(cls, platform: str) -> Optional[List[Dict[str, Any]]]:
        cookie_file = cls.get_cookies_path(platform)
        if cookie_file.exists():
            try:
                with open(cookie_file, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                return cls.normalize_cookies(raw)
            except Exception as e:
                logger.warning(f"Lỗi đọc cookies cho {platform}: {e}")
        return None

    @classmethod
    def open_interactive_login(cls, platform: str, chrome_profile: Optional[str] = None) -> bool:
        """
        Opens a Chromium window for the user to log in manually.
        If chrome_profile is provided (e.g. 'Default', 'Profile 3'), opens with that profile.
        Once the user logs in and closes the browser, cookies are automatically dumped.
        """
        if not cls.is_playwright_installed():
            raise RuntimeError(
                "Thư viện Playwright chưa được cài đặt. Chạy lệnh: pip install playwright && playwright install chromium"
            )

        from playwright.sync_api import sync_playwright

        urls = {
            "tiktok": "https://www.tiktok.com/login",
            "facebook": "https://www.facebook.com",
            "youtube": "https://accounts.google.com"
        }

        target_url = urls.get(platform, "https://google.com")

        browser_args = [
            "--disable-blink-features=AutomationControlled",
            "--start-maximized"
        ]

        if chrome_profile:
            chrome_user_data = os.path.expandvars(r'%LOCALAPPDATA%\Google\Chrome\User Data')
            profile_dir = Path(chrome_user_data)
            browser_args.append(f"--profile-directory={chrome_profile}")
            logger.info(f"Sử dụng trực tiếp Profile Chrome: '{chrome_profile}' tại: {profile_dir}")
        else:
            profile_dir = cls.get_profile_dir(platform)
            logger.info(f"Sử dụng Profile riêng cho bot tại: {profile_dir}")

        with sync_playwright() as p:
            try:
                context = p.chromium.launch_persistent_context(
                    user_data_dir=str(profile_dir),
                    headless=False,
                    channel="chrome",
                    args=browser_args,
                    no_viewport=True
                )
            except Exception as e:
                if "user data directory is already in use" in str(e).lower() or "singletonlock" in str(e).lower():
                    logger.error(
                        f"Profile Chrome '{chrome_profile}' đang được mở bởi trình duyệt Chrome chính! "
                        "Vui lòng đóng trình duyệt Chrome trên máy tính lại một lát hoặc dùng phương án dán Cookie."
                    )
                    raise RuntimeError(
                        f"Profile Chrome '{chrome_profile}' đang được mở bởi Chrome. "
                        "Vui lòng đóng các cửa sổ Chrome đang chạy để công cụ mở được profile này, "
                        "hoặc xuất Cookie từ tiện ích Cookie-Editor dán vào data/sessions/tiktok_cookies.json."
                    )
                raise e

            page = context.new_page()
            page.goto(target_url)

            logger.info("=" * 60)
            logger.info(f"VUI LÒNG ĐĂNG NHẬP VÀO {platform.upper()} TRONG CỬA SỔ TRÌNH DUYỆT VỪA MỞ.")
            logger.info("KHI ĐĂNG NHẬP XONG VÀ VÀO ĐƯỢC TRANG CHỦ, HÃY ĐÓNG CỬA SỔ TRÌNH DUYỆT ĐỂ LƯU PHIÊN.")
            logger.info("=" * 60)

            # Wait until user closes the browser
            try:
                page.wait_for_event("close", timeout=600000)  # 10 minutes
            except Exception:
                pass

            # Save cookies
            try:
                cookies = context.cookies()
                if cookies:
                    cls.save_cookies(platform, cookies)
                    if platform == "facebook":
                        cls.save_cookies("facebook_2", cookies)
                    elif platform == "facebook_2":
                        cls.save_cookies("facebook", cookies)
            except Exception:
                pass

            context.close()

        logger.info(f"Phiên đăng nhập {platform} đã được lưu thành công!")
        return True
