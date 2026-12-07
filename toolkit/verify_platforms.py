"""Verify live scheduled queues across TikTok Studio, YouTube Shorts, Facebook DAV, and Facebook MCNA."""

import argparse
import json
from pathlib import Path
import sys
import time
from typing import Dict, Any

from playwright.sync_api import sync_playwright

_REPO_DIR = str(Path(__file__).resolve().parent.parent)
if _REPO_DIR not in sys.path:
    sys.path.insert(0, _REPO_DIR)

from toolkit.paths import REPO_DIR, ensure_repo_on_path

ensure_repo_on_path()
from uploaders.browser_manager import BrowserManager


def load_accounts() -> Dict[str, Any]:
    acc_p = REPO_DIR / "config" / "accounts.json"
    if acc_p.exists():
        return json.loads(acc_p.read_text(encoding="utf-8"))
    return {}


def verify_youtube(out_dir: Path, channel_id: str) -> Dict[str, Any]:
    p_dir = BrowserManager.get_profile_dir("youtube")
    cookies = BrowserManager.load_cookies("youtube")
    shot = out_dir / "proof_youtube_shorts.png"
    rows_data = []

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

        bypass = page.locator('a:has-text("CHUYỂN THẲNG"), a:has-text("CHUYỂN"), a:has-text("CONTINUE"), a:has-text("BỎ QUA")').first
        if bypass.is_visible(timeout=2000):
            bypass.click(force=True)
            time.sleep(5)

        pop = page.locator('button:has-text("Đóng"), button:has-text("Dismiss"), ytcp-button#dismiss-button').first
        if pop.is_visible(timeout=1500):
            pop.click(force=True)
            time.sleep(1)

        page.screenshot(path=str(shot))
        for r in page.locator("ytcp-video-row").all()[:15]:
            t_el = r.locator("#video-title")
            v_el = r.locator(".cell-body.visibility")
            d_el = r.locator(".cell-body.date")
            rows_data.append({
                "title": t_el.inner_text().strip() if t_el.count() > 0 else "",
                "visibility": v_el.inner_text().replace("\n", " ").strip() if v_el.count() > 0 else "",
                "date": d_el.inner_text().replace("\n", " ").strip() if d_el.count() > 0 else "",
            })
        ctx.close()
    return {"screenshot": str(shot), "rows_count": len(rows_data), "rows": rows_data}


def verify_tiktok(out_dir: Path) -> Dict[str, Any]:
    p_dir = BrowserManager.get_profile_dir("tiktok")
    cookies = BrowserManager.load_cookies("tiktok")
    shot1 = out_dir / "proof_tiktok_p1.png"
    shot2 = out_dir / "proof_tiktok_p2.png"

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
            if pop.is_visible(timeout=1500):
                pop.click(force=True)
                time.sleep(1)

        page.screenshot(path=str(shot1))
        page.mouse.move(680, 500)
        page.mouse.wheel(0, 800)
        time.sleep(2)
        page.screenshot(path=str(shot2))
        ctx.close()
    return {"screenshots": [str(shot1), str(shot2)]}


def verify_facebook_page(out_dir: Path, platform_key: str, asset_id: str, slug: str) -> Dict[str, Any]:
    p_dir = BrowserManager.get_profile_dir(platform_key)
    cookies = BrowserManager.load_cookies(platform_key)
    shot_sched = out_dir / f"proof_fb_{slug}_scheduled.png"
    shot_pub = out_dir / f"proof_fb_{slug}_published.png"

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

        for tab, shot in (("scheduled_posts", shot_sched), ("published_posts", shot_pub)):
            page.goto(
                f"https://business.facebook.com/latest/posts/{tab}?asset_id={asset_id}",
                wait_until="domcontentloaded",
                timeout=35000,
            )
            time.sleep(7)
            pop = page.locator('button:has-text("Bỏ qua"), div[role="button"]:has-text("Bỏ qua"), [aria-label="Đóng"], [aria-label="Close"]').first
            if pop.is_visible(timeout=2000):
                pop.click(force=True)
                time.sleep(2)
            page.screenshot(path=str(shot))
        ctx.close()
    return {"scheduled": str(shot_sched), "published": str(shot_pub)}


def main():
    parser = argparse.ArgumentParser(description="Capture live verification proofs across all 4 creator dashboards")
    parser.add_argument("--out-dir", default="scratch/audit_proofs", help="Directory to store proof screenshots & summary JSON")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = REPO_DIR / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    acc = load_accounts()
    results: Dict[str, Any] = {}

    yt_cid = acc.get("youtube", {}).get("channel_id", "UCRuT69K37xnOkwTnfSKCihg")
    dav_asset = acc.get("facebook", {}).get("asset_id", "105146938044782")
    mcna_asset = acc.get("facebook_2", {}).get("asset_id", "446782928512759")

    for label, fn in (
        ("youtube", lambda: verify_youtube(out_dir, yt_cid)),
        ("tiktok", lambda: verify_tiktok(out_dir)),
        ("facebook_dav", lambda: verify_facebook_page(out_dir, "facebook", dav_asset, "dav")),
        ("facebook_mcna", lambda: verify_facebook_page(out_dir, "facebook_2", mcna_asset, "mcna")),
    ):
        print(f"[*] Auditing {label}...")
        try:
            results[label] = fn()
            print(f"  [OK] {label} verified.")
        except Exception as exc:
            results[label] = {"error": str(exc)}
            print(f"  [ERROR] {label}: {exc}")

    summary_path = out_dir / "verification_summary.json"
    summary_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nVerification summary written to: {summary_path}")


if __name__ == "__main__":
    main()
