"""Scrape live view counts & engagement across TikTok Studio, YouTube Studio Shorts, and Meta Business Suite."""

import argparse
from datetime import datetime
import json
from pathlib import Path
import sys
import time
from typing import Any, Dict, List

from playwright.sync_api import sync_playwright

_REPO_DIR = str(Path(__file__).resolve().parent.parent)
if _REPO_DIR not in sys.path:
    sys.path.insert(0, _REPO_DIR)

from toolkit.paths import REPO_DIR, ensure_repo_on_path

ensure_repo_on_path()
from uploaders.browser_manager import BrowserManager


def scrape_tiktok_views(scroll_steps: int = 5) -> List[Dict[str, str]]:
    p_dir = BrowserManager.get_profile_dir("tiktok")
    cookies = BrowserManager.load_cookies("tiktok")
    items: List[Dict[str, str]] = []

    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=str(p_dir),
            headless=True,
            channel="chrome",
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
            viewport={"width": 1366, "height": 900},
        )
        if cookies:
            ctx.add_cookies(cookies)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto("https://www.tiktok.com/tiktokstudio/content", wait_until="domcontentloaded", timeout=35000)
        time.sleep(6)

        for _ in range(3):
            pop = page.locator('button:has-text("Discard"), button:has-text("Cancel"), button:has-text("OK"), [aria-label="Close"], .TUXModal-close').first
            if pop.is_visible(timeout=1000):
                pop.click(force=True)
                time.sleep(1)

        seen = set()
        for _ in range(scroll_steps):
            rows = page.evaluate("""() => {
                const els = Array.from(document.querySelectorAll('div[data-tt*="Row"], tr, div[class*="post-row"], div[class*="table-row"]'));
                return els.map(el => (el.innerText || '').trim()).filter(Boolean);
            }""")
            if not rows:
                body_lines = [ln.strip() for ln in page.inner_text("body").splitlines() if ln.strip()]
                rows = [" | ".join(body_lines[i : i + 6]) for i in range(0, min(len(body_lines), 120), 6)]
            for r in rows:
                if r not in seen:
                    seen.add(r)
                    items.append({"raw": r.replace("\n", " | ")[:240]})
            page.mouse.move(680, 500)
            page.mouse.wheel(0, 900)
            time.sleep(1.5)
        ctx.close()
    return items


def scrape_youtube_views(channel_id: str) -> List[Dict[str, str]]:
    p_dir = BrowserManager.get_profile_dir("youtube")
    cookies = BrowserManager.load_cookies("youtube")
    rows_out: List[Dict[str, str]] = []

    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=str(p_dir),
            headless=True,
            channel="chrome",
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
            viewport={"width": 1366, "height": 900},
        )
        if cookies:
            ctx.add_cookies(cookies)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto(
            f"https://studio.youtube.com/channel/{channel_id}/videos/short?approve_browser_access=true",
            wait_until="domcontentloaded",
            timeout=35000,
        )
        time.sleep(5)
        bypass = page.locator('a:has-text("CHUYỂN THẲNG"), a:has-text("CHUYỂN"), a:has-text("CONTINUE")').first
        if bypass.is_visible(timeout=2000):
            bypass.click(force=True)
            time.sleep(4)

        for r in page.locator("ytcp-video-row").all()[:30]:
            title = r.locator("#video-title").inner_text().strip() if r.locator("#video-title").count() > 0 else ""
            vis = r.locator(".cell-body.visibility").inner_text().replace("\n", " ").strip() if r.locator(".cell-body.visibility").count() > 0 else ""
            date_txt = r.locator(".cell-body.date").inner_text().replace("\n", " ").strip() if r.locator(".cell-body.date").count() > 0 else ""
            views = r.locator(".cell-body.views").inner_text().strip() if r.locator(".cell-body.views").count() > 0 else "0"
            rows_out.append({"title": title, "visibility": vis, "date": date_txt, "views": views})
        ctx.close()
    return rows_out


def scrape_facebook_published(platform_key: str, asset_id: str) -> List[Dict[str, str]]:
    p_dir = BrowserManager.get_profile_dir(platform_key)
    cookies = BrowserManager.load_cookies(platform_key)
    posts: List[Dict[str, str]] = []

    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=str(p_dir),
            headless=True,
            channel="chrome",
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
            viewport={"width": 1440, "height": 900},
        )
        if cookies:
            ctx.add_cookies(cookies)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto(
            f"https://business.facebook.com/latest/posts/published_posts?asset_id={asset_id}",
            wait_until="domcontentloaded",
            timeout=35000,
        )
        time.sleep(7)
        rows = page.locator('[role="row"]').all()[:25]
        for r in rows:
            txt = r.inner_text().replace("\n", " | ").strip()
            if txt:
                posts.append({"raw": txt[:260]})
        ctx.close()
    return posts


def main():
    parser = argparse.ArgumentParser(description="Aggregate views across TikTok, YouTube Shorts, and Facebook Reels")
    parser.add_argument("--out-dir", default="scratch/analytics", help="Directory to write JSON/MD analytics outputs")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = REPO_DIR / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    acc_p = REPO_DIR / "config" / "accounts.json"
    acc = json.loads(acc_p.read_text(encoding="utf-8")) if acc_p.exists() else {}

    yt_cid = acc.get("youtube", {}).get("channel_id", "UCRuT69K37xnOkwTnfSKCihg")
    dav_asset = acc.get("facebook", {}).get("asset_id", "105146938044782")
    mcna_asset = acc.get("facebook_2", {}).get("asset_id", "446782928512759")

    data: Dict[str, Any] = {
        "timestamp": datetime.now().isoformat(),
        "tiktok": scrape_tiktok_views(),
        "youtube": scrape_youtube_views(yt_cid),
        "facebook_dav": scrape_facebook_published("facebook", dav_asset),
        "facebook_mcna": scrape_facebook_published("facebook_2", mcna_asset),
    }

    json_p = out_dir / "views_snapshot.json"
    json_p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    md_lines = [
        f"# Cross-Platform Views Snapshot ({data['timestamp']})",
        "",
        f"- TikTok rows captured: {len(data['tiktok'])}",
        f"- YouTube Shorts rows captured: {len(data['youtube'])}",
        f"- Facebook DAV published rows captured: {len(data['facebook_dav'])}",
        f"- Facebook MCNA published rows captured: {len(data['facebook_mcna'])}",
        "",
        "## YouTube Shorts (Top 20)",
        "| Title | Visibility | Date | Views |",
        "| :--- | :--- | :--- | :---: |",
    ]
    for r in data["youtube"][:20]:
        md_lines.append(f"| {r['title']} | {r['visibility']} | {r['date']} | {r['views']} |")

    md_p = out_dir / "views_snapshot.md"
    md_p.write_text("\n".join(md_lines), encoding="utf-8")
    print(f"Saved analytics snapshot to {json_p} and {md_p}")


if __name__ == "__main__":
    main()
