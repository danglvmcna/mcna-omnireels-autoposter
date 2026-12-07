"""
Command Line Interface (CLI) for OmniReels AutoPoster.
Usage:
  python cli.py scan
  python cli.py publish
  python cli.py login --platform tiktok
  python cli.py auth --platform youtube
  python cli.py carousel --dir input/carousels/my_post --out output.mp4
  python cli.py status
"""

import argparse
import json
import logging
import os
from pathlib import Path
import sys

from core.database import SessionLocal, PostJob, init_db
from core.folder_watcher import FolderWatcher
from core.media_processor import MediaProcessor
from core.publisher import Publisher
from uploaders.browser_manager import BrowserManager
from uploaders.youtube import YouTubeShortsUploader

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("cli")


def cmd_scan():
    watcher = FolderWatcher()
    jobs = watcher.scan_all()
    print(f"\n[+] Quét hoàn tất! Đã nạp {len(jobs)} bài đăng mới vào hàng đợi.")


def cmd_publish(job_id=None, platforms=None):
    publisher = Publisher()
    db = SessionLocal()
    try:
        if job_id:
            db_job = db.query(PostJob).filter(PostJob.id == int(job_id)).first()
            if db_job and platforms:
                plat_list = [p.strip().lower() for p in platforms.split(",") if p.strip()]
                db_job.target_platforms = json.dumps(plat_list)
                db.commit()
            print(f"\n[+] Đang đăng bài #{job_id}...")
            publisher.publish_job(int(job_id))
        else:
            ready_jobs = db.query(PostJob).filter(PostJob.status.in_(["pending", "partial_failed", "scheduled"])).all()
            print(f"\n[+] Tìm thấy {len(ready_jobs)} bài đăng sẵn sàng xuất bản.")
            for job in ready_jobs:
                if platforms:
                    plat_list = [p.strip().lower() for p in platforms.split(",") if p.strip()]
                    job.target_platforms = json.dumps(plat_list)
                    db.commit()
                print(f"--> Đang đăng bài #{job.id}: {job.title}")
                publisher.publish_job(job.id)
    finally:
        db.close()


def cmd_post_folder(folder_path: str, queue_only: bool = False, schedule: str = None, platforms: str = None):
    watcher = FolderWatcher()
    publisher = Publisher()
    print(f"\n[*] Đang quét và xử lý thư mục: {folder_path}...")
    try:
        job = watcher.scan_single_folder(folder_path)
        if not job:
            print("[-] Không thể tạo bài đăng từ thư mục này.")
            return

        db = SessionLocal()
        try:
            db_job = db.query(PostJob).filter(PostJob.id == job.id).first()
            if db_job:
                if platforms:
                    plat_list = [p.strip().lower() for p in platforms.split(",") if p.strip()]
                    db_job.target_platforms = json.dumps(plat_list)
                    job.target_platforms = json.dumps(plat_list)
                if schedule:
                    dt = watcher._parse_schedule_string(schedule)
                    if dt:
                        db_job.scheduled_at = dt
                        db_job.status = "scheduled"
                        job.scheduled_at = dt
                        job.status = "scheduled"
                        print(f"[+] Đã cập nhật lịch đăng: {dt.strftime('%Y-%m-%d %H:%M:%S')}")
                db.commit()
        finally:
            db.close()

        sched_text = f" | Lịch đăng: {job.scheduled_at.strftime('%Y-%m-%d %H:%M:%S')}" if job.scheduled_at else ""
        plat_text = f" | Nền tảng: {job.target_platforms}"
        should_publish_now = (not queue_only) and (schedule is None)
        if should_publish_now:
            print(f"[*] Bắt đầu xuất bản Job #{job.id} ngay lập tức...")
            publisher.publish_job(job.id)
        else:
            print(f"[+] Job #{job.id} đã được lưu vào hàng đợi (trạng thái: {job.status}).")
    except Exception as e:
        print(f"[-] Lỗi xử lý thư mục: {e}")


def cmd_scan_batch(parent_path: str, publish_now: bool = False):
    watcher = FolderWatcher()
    publisher = Publisher()
    print(f"\n[*] Đang quét toàn bộ các thư mục con trong: {parent_path}...")
    try:
        jobs = watcher.scan_parent_folder(parent_path)
        print(f"[+] Tìm thấy và nạp thành công {len(jobs)} bài đăng từ các thư mục con!")
        for j in jobs:
            print(f"  • Job #{j.id}: '{j.title}' (Loại: {j.media_type.upper()})")
        if publish_now:
            print("\n[*] Đang tiến hành xuất bản lần lượt các bài đăng...")
            for j in jobs:
                publisher.publish_job(j.id)
    except Exception as e:
        print(f"[-] Lỗi quét thư mục lớn: {e}")


def cmd_profiles():
    profiles = BrowserManager.list_chrome_profiles()
    print("\n" + "=" * 70)
    print("DANH SÁCH PROFILE GOOGLE CHROME TRÊN MÁY TÍNH CỦA BẠN")
    print("=" * 70)
    for p in profiles:
        print(f" • Thư mục: {p['id']:<12} | Tên: {p['name']:<25} | Email: {p['email']}")
    print("=" * 70)
    print("Để mở TikTok bằng profile cụ thể, gõ lệnh:")
    print("python cli.py login --platform tiktok --profile \"Profile 3\"\n")


def cmd_login(platform: str, chrome_profile: str = None):
    print(f"\n[*] Đang khởi tạo trình duyệt đăng nhập cho {platform.upper()} (Profile: {chrome_profile or 'Bot Isolated'})...")
    try:
        BrowserManager.open_interactive_login(platform, chrome_profile=chrome_profile)
        print(f"\n[+] Phiên đăng nhập {platform.upper()} đã được lưu thành công!")
    except Exception as e:
        print(f"\n[-] Lỗi đăng nhập: {e}")


def cmd_import_cookies(platform: str, file_path: str):
    p = Path(file_path)
    if not p.exists():
        print(f"[-] File không tồn tại: {file_path}")
        return
    try:
        with open(p, "r", encoding="utf-8") as f:
            cookies = json.load(f)
        saved = BrowserManager.save_cookies(platform, cookies)
        print(f"[+] Đã nhập thành công {len(cookies)} cookies cho {platform.upper()} vào {saved}")
    except Exception as e:
        print(f"[-] Lỗi nhập cookies: {e}")


def cmd_auth_youtube():
    print("\n[*] Bắt đầu xác thực Google OAuth2 cho YouTube...")
    with open("config/accounts.json", "r", encoding="utf-8") as f:
        acc = json.load(f)
    yt = YouTubeShortsUploader(acc.get("youtube", {}))
    try:
        yt.get_authenticated_service()
        print("\n[+] Xác thực YouTube Shorts thành công! Token đã được lưu tại data/sessions/youtube_token.json")
    except Exception as e:
        print(f"\n[-] Xác thực YouTube thất bại: {e}")


def cmd_carousel(carousel_dir: str, output: str, audio: str = None, cover: str = None, duration: float = 3.0):
    c_path = Path(carousel_dir)
    if not c_path.exists():
        print(f"[-] Thư mục không tồn tại: {carousel_dir}")
        return

    images = sorted([
        str(f) for f in c_path.iterdir() if f.is_file() and f.suffix.lower() in [".jpg", ".jpeg", ".png", ".webp"]
    ])
    if not images:
        print("[-] Không tìm thấy ảnh trong thư mục!")
        return

    proc = MediaProcessor()
    out_file = output or f"carousel_{int(Path(images[0]).stat().st_mtime)}.mp4"

    print(f"[*] Đang tạo video carousel từ {len(images)} ảnh...")
    proc.generate_carousel_video(
        image_paths=images,
        audio_path=audio,
        cover_path=cover,
        output_path=out_file,
        duration_per_slide=duration
    )
    print(f"[+] Hoàn tất! Video lưu tại: {out_file}")


def cmd_status():
    init_db()
    db = SessionLocal()
    try:
        jobs = db.query(PostJob).order_by(PostJob.created_at.desc()).limit(20).all()
        print("\n" + "=" * 80)
        print("OMNIREELS AUTOPOSTER - DANH SÁCH BÀI ĐĂNG GẦN ĐÂY")
        print("=" * 80)
        print(f"{'ID':<4} | {'LOẠI':<9} | {'TRẠNG THÁI':<12} | {'TIÊU ĐỀ':<35} | {'NỀN TẢNG'}")
        print("-" * 80)
        for j in jobs:
            platforms = ",".join(json.loads(j.target_platforms)) if j.target_platforms else ""
            print(f"{j.id:<4} | {j.media_type:<9} | {j.status:<12} | {j.title[:33]:<35} | {platforms}")
        print("=" * 80 + "\n")
    finally:
        db.close()


def cmd_dispatch_schedules(job_id=None):
    """
    Uploads future scheduled jobs directly to TikTok, YouTube, and Facebook
    using their native scheduling features so videos are pre-scheduled in the cloud.
    """
    publisher = Publisher()
    db = SessionLocal()
    try:
        from datetime import datetime
        now = datetime.now()
        query = db.query(PostJob).filter(
            PostJob.status == "scheduled",
            PostJob.scheduled_at > now,
            PostJob.media_type == "video"
        )
        if job_id:
            query = query.filter(PostJob.id == int(job_id))
        jobs = query.order_by(PostJob.scheduled_at.asc()).all()
        print(f"\n[+] Tìm thấy {len(jobs)} video đã lên lịch sẵn sàng dispatch lên cloud.")
        for j in jobs:
            print(f"--> Bắt đầu lên lịch trực tiếp cho Job #{j.id}: '{j.title[:40]}' lúc {j.scheduled_at.strftime('%d/%m/%Y %H:%M')}")
            publisher.publish_job(j.id)
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description="OmniReels AutoPoster CLI")
    subparsers = parser.add_subparsers(dest="command")

    # scan
    subparsers.add_parser("scan", help="Quét tất cả thư mục theo dõi và nạp bài vào hàng đợi")

    # publish
    pub_p = subparsers.add_parser("publish", help="Xuất bản bài đăng trong hàng đợi")
    pub_p.add_argument("--id", type=int, help="ID của bài đăng cần xuất bản ngay")
    pub_p.add_argument("--platforms", help="Nền tảng đăng bài (VD: tiktok hoặc tiktok,youtube)")

    # post-folder
    pf_p = subparsers.add_parser("post-folder", help="Xử lý và đăng một thư mục cụ thể ngay lập tức")
    pf_p.add_argument("--path", required=True, help="Đường dẫn thư mục bài đăng (video hoặc carousel)")
    pf_p.add_argument("--queue-only", action="store_true", help="Chỉ nạp vào hàng đợi chứ chưa bấm đăng ngay")
    pf_p.add_argument("--schedule", help="Thời gian đăng (+30m, +2h, 19:30, 2026-09-30 18:00)")
    pf_p.add_argument("--platforms", help="Nền tảng đăng bài (VD: tiktok hoặc tiktok,youtube)")

    # scan-batch
    sb_p = subparsers.add_parser("scan-batch", help="Quét thư mục lớn chứa nhiều thư mục con bài đăng")
    sb_p.add_argument("--path", required=True, help="Đường dẫn thư mục cha chứa các thư mục con")
    sb_p.add_argument("--publish", action="store_true", help="Tự động đăng các bài tìm thấy ngay lập tức")

    # profiles
    subparsers.add_parser("profiles", help="Liệt kê tất cả các Profile Google Chrome trên máy tính")

    # login
    login_p = subparsers.add_parser("login", help="Đăng nhập lưu phiên trình duyệt")
    login_p.add_argument("--platform", choices=["tiktok", "facebook", "facebook_2", "youtube"], required=True)
    login_p.add_argument("--profile", help="Tên thư mục profile Chrome (VD: 'Default', 'Profile 3', 'Profile 4')")

    # import-cookies
    import_p = subparsers.add_parser("import-cookies", help="Nhập file cookies JSON xuất từ Cookie-Editor")
    import_p.add_argument("--platform", choices=["tiktok", "facebook", "facebook_2", "youtube"], required=True)
    import_p.add_argument("--file", required=True, help="Đường dẫn file json chứa cookies")

    # auth
    auth_p = subparsers.add_parser("auth", help="Xác thực OAuth2 cho YouTube")
    auth_p.add_argument("--platform", choices=["youtube"], default="youtube")

    # carousel
    car_p = subparsers.add_parser("carousel", help="Ghép bộ ảnh carousel thành video dọc 9:16 có nhạc và cover")
    car_p.add_argument("--dir", required=True, help="Thư mục chứa các ảnh carousel")
    car_p.add_argument("--out", default="output_carousel.mp4", help="Đường dẫn file video đầu ra")
    car_p.add_argument("--audio", help="File nhạc nền BGM")
    car_p.add_argument("--cover", help="File ảnh cover")
    car_p.add_argument("--duration", type=float, default=3.0, help="Thời gian mỗi slide (giây)")

    # dispatch-schedules
    ds_p = subparsers.add_parser("dispatch-schedules", help="Tải lên và lên lịch trực tiếp trên TikTok, YouTube, Facebook cho các video tương lai")
    ds_p.add_argument("--id", type=int, help="ID của bài đăng cần dispatch lên lịch ngay")

    # status
    subparsers.add_parser("status", help="Xem trạng thái hệ thống và bài đăng")

    args = parser.parse_args()

    if args.command == "scan":
        cmd_scan()
    elif args.command == "publish":
        cmd_publish(args.id, getattr(args, "platforms", None))
    elif args.command == "dispatch-schedules":
        cmd_dispatch_schedules(getattr(args, "id", None))
    elif args.command == "post-folder":
        cmd_post_folder(args.path, args.queue_only, args.schedule, getattr(args, "platforms", None))
    elif args.command == "scan-batch":
        cmd_scan_batch(args.path, args.publish)
    elif args.command == "profiles":
        cmd_profiles()
    elif args.command == "login":
        cmd_login(args.platform, args.profile)
    elif args.command == "import-cookies":
        cmd_import_cookies(args.platform, args.file)
    elif args.command == "auth":
        cmd_auth_youtube()
    elif args.command == "carousel":
        cmd_carousel(args.dir, args.out, args.audio, args.cover, args.duration)
    elif args.command == "status":
        cmd_status()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
