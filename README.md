# OmniReels AutoPoster & MCNA Content Toolkit 🚀

Hệ thống tự động hóa trọn gói chu trình **Sản xuất Media → Đóng gói → Lên lịch đa nền tảng (YouTube Shorts, TikTok Studio, Facebook Reels & Instagram) → Kiểm toán bằng chứng thực tế → Tổng hợp Analytics** cho MCNA Technology School & Data Analytics Vietnam.

---

## 📦 1. Cấu Trúc Đóng Gói Đầy Đủ (Self-Contained Repo + Toolkit + Claude Blueprint)

```text
sharp-mendeleev/
├── CLAUDE.md                          # Sổ tay vận hành & guardrails chuẩn cho Claude Code
├── .claude/
│   ├── skills/                        # 4 Skills chuyên sâu cho Claude Code
│   │   ├── mcna-weekly-pipeline/SKILL.md
│   │   ├── mcna-carousel-design/SKILL.md
│   │   ├── mcna-video-shorts/SKILL.md
│   │   └── platform-audit-analytics/SKILL.md
│   └── commands/                      # Slash commands (/weekly-run, /verify-schedules, /audit-views, /preflight)
├── engines/                           # Toàn bộ Engine & Tài nguyên đồ họa (Portable)
│   ├── video/                         # mcna_chrome.py, render.py, PJS.ttf, JBM.ttf, icons/, 22 scene_*.py
│   └── carousel/                      # layouts.py, helpers.py, icons.py, STYLE_GUIDE.md, Inter/Mono fonts
├── toolkit/                           # Bộ CLI tái sử dụng tham số hóa theo tuần
│   ├── preflight_check.py             # Kiểm tra môi trường, FFmpeg, Playwright, fonts, sessions, DB
│   ├── build_week.py                  # Đọc JSON manifest -> build 7 Video + 7 Carousel + validate
│   ├── publish_week.py                # Đăng ký DB + lên lịch tuần tự an toàn + retry từng nền tảng lỗi
│   ├── verify_platforms.py            # Chụp bằng chứng live trên cả 4 trang quản trị
│   ├── audit_views.py                 # Tổng hợp views & tương tác đa nền tảng
│   ├── sync_engines.py                # Đồng bộ cập nhật từ C:\MediaMCNA\ vào engines/
│   ├── export_bundle.py               # Đóng gói toàn bộ repo + toolkit thành file ZIP sạch (không lộ cookies)
│   └── templates/week_manifest.example.json
├── core/                              # SQLAlchemy DB, FolderWatcher, Publisher, CoverGenerator, MediaProcessor
├── uploaders/                         # YouTubeShortsUploader, TikTokUploader, FacebookReelsUploader
├── config/                            # accounts.json, settings.json & các bản *.example.json
├── input/audio_library/trending/      # Kho nhạc nền xu hướng
├── tests/                             # Unit & integration tests (FFmpeg, scheduler, toolkit)
├── web/                               # FastAPI Web Dashboard (http://127.0.0.1:8000)
├── cli.py                             # CLI lõi (scan, publish, login, import-cookies, status)
└── main.py                            # Khởi chạy Web Dashboard
```

---

## 🛡️ 2. Quy Tắc An Toàn Cốt Lõi

1. **Chỉ Lên Lịch (Strictly Schedule), Tuyệt Đối Không Đăng Ngay:**
   - Video Shorts (`1080x1920`): `11:30` hàng ngày trên 4 kênh (`youtube`, `tiktok`, `facebook`, `facebook_2`).
   - Photo Carousel (`1080x1440`, 8 slides): `18:30` hàng ngày trên `tiktok` (kèm nhạc xu hướng).
   - Mọi job chạy trong ngày phải giữ buffer tối thiểu **+25 đến +60 phút** trước giờ phát sóng (`validate_schedule_time`).
2. **Tuần tự (`max_concurrent_uploads = 1`):** Không mở 2 trình duyệt Playwright cùng dùng chung 1 `data/sessions/*_profile`.
3. **Chứng minh bằng kết quả thật (`Prove It Works`):** Luôn chạy `toolkit/verify_platforms.py` và mở xem trực tiếp ảnh PNG chụp hàng đợi `Đã lên lịch`.

---

## ⚙️ 3. Cài Đặt & Kiểm Tra Môi Trường Mới

```powershell
pip install -r requirements.txt
playwright install chromium
Copy-Item config\accounts.example.json config\accounts.json   # nếu chưa có
Copy-Item config\settings.example.json config\settings.json   # nếu chưa có
python cli.py login --platform tiktok
python cli.py login --platform youtube
python cli.py login --platform facebook
python cli.py login --platform facebook_2
python toolkit/preflight_check.py
```

---

## 🚀 4. Vận Hành Quy Trình Hàng Tuần Với Toolkit

```powershell
# 1. Tạo manifest tuần từ mẫu
Copy-Item toolkit\templates\week_manifest.example.json scratch\week_current.json

# 2. Sản xuất & kiểm chuẩn toàn bộ Video + Carousel + Cover
python toolkit/build_week.py --manifest scratch/week_current.json --render-if-missing

# 3. Kiểm tra an toàn lịch trước khi đẩy
python toolkit/publish_week.py --manifest scratch/week_current.json --dry-run

# 4. Đăng ký DB & Lên lịch tuần tự lên 4 nền tảng
python toolkit/publish_week.py --manifest scratch/week_current.json

# 5. Nếu nền tảng nào lỗi cục bộ -> retry an toàn không trùng lặp
python toolkit/publish_week.py --job-ids <IDs> --retry-failed

# 6. Chụp ảnh xác minh thực tế & đối soát Analytics
python toolkit/verify_platforms.py --out-dir scratch/audit_proofs
python toolkit/audit_views.py --out-dir scratch/analytics

# 7. Đóng gói lại thành file ZIP di động sạch (không chứa cookies/secrets)
python toolkit/export_bundle.py
```

---

## 🧪 5. Chạy Kiểm Thử Tự Động

```powershell
python -m pytest tests/test_media_pipeline.py tests/test_smart_scheduler_and_caption.py tests/test_toolkit_pipeline.py -v
```
