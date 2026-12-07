"""
FastAPI Web Dashboard and REST API for OmniReels AutoPoster.
"""

from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import shutil
from typing import Optional, List, Dict, Any

from fastapi import FastAPI, Request, Form, UploadFile, File, BackgroundTasks, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from core.database import SessionLocal, PostJob, PlatformPublishLog, init_db
from core.folder_watcher import FolderWatcher
from core.media_processor import MediaProcessor
from core.publisher import Publisher
from core.scheduler import scheduler_instance
from uploaders.browser_manager import BrowserManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("web_app")

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = BASE_DIR / "config"
DATA_DIR = BASE_DIR / "data"
UPLOAD_TEMP_DIR = DATA_DIR / "uploads"
UPLOAD_TEMP_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="OmniReels AutoPoster", version="1.0.0")

templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

# Initialize components
init_db()
media_processor = MediaProcessor()
folder_watcher = FolderWatcher()
publisher = Publisher()

# Automatically start background scheduler
scheduler_instance.start()


@app.get("/", response_class=HTMLResponse)
async def dashboard_page(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/api/status")
async def get_system_status():
    db = SessionLocal()
    try:
        total_jobs = db.query(PostJob).count()
        completed_jobs = db.query(PostJob).filter(PostJob.status == "completed").count()
        pending_jobs = db.query(PostJob).filter(PostJob.status.in_(["pending", "scheduled", "processing"])).count()
        failed_jobs = db.query(PostJob).filter(PostJob.status.in_(["failed", "partial_failed"])).count()

        tiktok_ok = publisher.uploaders["tiktok"].is_configured() if "tiktok" in publisher.uploaders else False
        youtube_ok = publisher.uploaders["youtube"].is_configured() if "youtube" in publisher.uploaders else False
        facebook_ok = publisher.uploaders["facebook"].is_configured() if "facebook" in publisher.uploaders else False
        facebook_2_ok = publisher.uploaders["facebook_2"].is_configured() if "facebook_2" in publisher.uploaders else False

        return {
            "scheduler_running": scheduler_instance.is_running,
            "ffmpeg_available": bool(media_processor.ffmpeg_bin),
            "stats": {
                "total": total_jobs,
                "completed": completed_jobs,
                "pending": pending_jobs,
                "failed": failed_jobs
            },
            "platforms": {
                "tiktok": {"configured": tiktok_ok},
                "youtube": {"configured": youtube_ok},
                "facebook": {"configured": facebook_ok, "name": "Data Analytics Vietnam"},
                "facebook_2": {"configured": facebook_2_ok, "name": "MCNA Technology School"}
            }
        }
    finally:
        db.close()


@app.post("/api/scheduler/toggle")
async def toggle_scheduler():
    if scheduler_instance.is_running:
        scheduler_instance.stop()
    else:
        scheduler_instance.start()
    return {"running": scheduler_instance.is_running}


@app.post("/api/scan-now")
async def trigger_scan(background_tasks: BackgroundTasks):
    background_tasks.add_task(scheduler_instance.run_one_cycle)
    return {"message": "Đang quét các thư mục và xử lý hàng đợi trong nền..."}


@app.get("/api/jobs")
async def list_jobs(status: Optional[str] = None):
    db = SessionLocal()
    try:
        query = db.query(PostJob).order_by(PostJob.created_at.desc())
        if status and status != "all":
            if status == "pending":
                query = query.filter(PostJob.status.in_(["pending", "scheduled", "processing"]))
            else:
                query = query.filter(PostJob.status == status)

        jobs = query.limit(100).all()
        return [j.to_dict() for j in jobs]
    finally:
        db.close()


@app.post("/api/jobs/{job_id}/publish")
async def manual_publish(job_id: int, background_tasks: BackgroundTasks):
    background_tasks.add_task(publisher.publish_job, job_id)
    return {"message": f"Job #{job_id} đã được đưa vào hàng đợi đăng/lên lịch."}


@app.post("/api/dispatch-schedules")
async def dispatch_all_schedules(background_tasks: BackgroundTasks):
    from cli import cmd_dispatch_schedules
    background_tasks.add_task(cmd_dispatch_schedules)
    return {"message": "Đang thực hiện tải lên và lên lịch trực tiếp trên TikTok, YouTube, Facebook trong nền..."}


@app.delete("/api/jobs/{job_id}")
async def delete_job(job_id: int):
    db = SessionLocal()
    try:
        job = db.query(PostJob).filter(PostJob.id == job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Không tìm thấy bài đăng.")
        db.delete(job)
        db.commit()
        return {"success": True}
    finally:
        db.close()


class SingleFolderRequest(BaseModel):
    folder_path: str
    publish_now: bool = True
    is_parent_folder: bool = False


@app.post("/api/folders/process-single")
async def process_single_folder(req: SingleFolderRequest, background_tasks: BackgroundTasks):
    try:
        if req.is_parent_folder:
            jobs = folder_watcher.scan_parent_folder(req.folder_path)
            if not jobs:
                raise HTTPException(status_code=400, detail="Không tìm thấy bài đăng hợp lệ nào trong các thư mục con.")
            if req.publish_now:
                for j in jobs:
                    background_tasks.add_task(publisher.publish_job, j.id)
            return {
                "success": True,
                "count": len(jobs),
                "title": f"Đã quét & nạp {len(jobs)} thư mục con thành công!",
                "published": req.publish_now
            }
        else:
            job = folder_watcher.scan_single_folder(req.folder_path)
            if not job:
                raise HTTPException(status_code=400, detail="Không tìm thấy file video hoặc ảnh hợp lệ trong thư mục.")
            if req.publish_now:
                background_tasks.add_task(publisher.publish_job, job.id)
            return {
                "success": True,
                "job_id": job.id,
                "title": job.title,
                "media_type": job.media_type,
                "published": req.publish_now
            }
    except Exception as e:
        logger.error(f"Lỗi xử lý thư mục: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/media/stream")
async def stream_media(path: str):
    p = Path(path)
    if not p.exists():
        raise HTTPException(status_code=404, detail="File không tồn tại")
    return FileResponse(str(p))


@app.post("/api/carousel/build-preview")
async def build_carousel_preview(
    images: List[UploadFile] = File(...),
    audio: Optional[UploadFile] = File(None),
    cover: Optional[UploadFile] = File(None),
    duration_per_slide: float = Form(3.0)
):
    """Generates preview video for TikTok carousel with cover and BGM."""
    temp_job_id = f"prev_{int(datetime.now().timestamp())}_{os.urandom(3).hex()}"
    temp_dir = UPLOAD_TEMP_DIR / temp_job_id
    temp_dir.mkdir(parents=True, exist_ok=True)

    img_paths = []
    for idx, f in enumerate(images):
        dst = temp_dir / f"slide_{idx:03d}_{f.filename}"
        with open(dst, "wb") as buffer:
            shutil.copyfileobj(f.file, buffer)
        img_paths.append(str(dst))

    cover_path = None
    if cover and cover.filename:
        cover_path = str(temp_dir / f"cover_{cover.filename}")
        with open(cover_path, "wb") as buffer:
            shutil.copyfileobj(cover.file, buffer)

    audio_path = None
    if audio and audio.filename:
        audio_path = str(temp_dir / f"audio_{audio.filename}")
        with open(audio_path, "wb") as buffer:
            shutil.copyfileobj(audio.file, buffer)

    out_video = str(DATA_DIR / "rendered" / f"{temp_job_id}.mp4")

    try:
        media_processor.generate_carousel_video(
            image_paths=img_paths,
            audio_path=audio_path,
            cover_path=cover_path,
            output_path=out_video,
            duration_per_slide=duration_per_slide
        )
        return {
            "success": True,
            "video_path": out_video,
            "stream_url": f"/api/media/stream?path={out_video}"
        }
    except Exception as e:
        logger.error(f"Lỗi tạo carousel preview: {e}", exc_info=True)
        return {"success": False, "error": str(e)}


@app.post("/api/posts/create-manual")
async def create_manual_post(
    title: str = Form(...),
    description: str = Form(""),
    tags: str = Form(""),
    platforms: str = Form("tiktok,youtube,facebook"),
    scheduled_at: Optional[str] = Form(None),
    video_file: Optional[UploadFile] = File(None),
    cover_file: Optional[UploadFile] = File(None),
    audio_file: Optional[UploadFile] = File(None),
    existing_video_path: Optional[str] = Form(None)
):
    """Create manual post job directly from dashboard."""
    db = SessionLocal()
    try:
        job_uuid = f"manual_{int(datetime.now().timestamp())}_{os.urandom(3).hex()}"
        save_dir = UPLOAD_TEMP_DIR / job_uuid
        save_dir.mkdir(parents=True, exist_ok=True)

        v_path = existing_video_path
        if video_file and video_file.filename:
            v_path = str(save_dir / video_file.filename)
            with open(v_path, "wb") as buf:
                shutil.copyfileobj(video_file.file, buf)

        if not v_path or not os.path.exists(v_path):
            raise HTTPException(status_code=400, detail="Thiếu file video hợp lệ!")

        c_path = None
        if cover_file and cover_file.filename:
            c_path = str(save_dir / cover_file.filename)
            with open(c_path, "wb") as buf:
                shutil.copyfileobj(cover_file.file, buf)

        a_path = None
        if audio_file and audio_file.filename:
            a_path = str(save_dir / audio_file.filename)
            with open(a_path, "wb") as buf:
                shutil.copyfileobj(audio_file.file, buf)

        # Mix BGM if supplied
        current_v = v_path
        rendered_dir = DATA_DIR / "rendered"
        rendered_dir.mkdir(parents=True, exist_ok=True)
        out_video = str(rendered_dir / f"{job_uuid}.mp4")

        if a_path and os.path.exists(a_path):
            bgm_v = str(rendered_dir / f"bgm_{job_uuid}.mp4")
            media_processor.mix_background_music(current_v, a_path, bgm_v, bgm_volume=0.25)
            current_v = bgm_v

        # Add cover frame if supplied
        if c_path and os.path.exists(c_path):
            try:
                media_processor.prepend_cover_frame(current_v, c_path, out_video, duration=0.5)
            except Exception as e:
                logger.warning(f"Lỗi ghép cover frame: {e}")
                shutil.copy2(current_v, out_video)
        else:
            if current_v != out_video:
                shutil.copy2(current_v, out_video)

        # Parse tags
        tag_list = [t.strip() for t in tags.split(",") if t.strip()]
        if not tag_list:
            tag_list = ["#shorts", "#reels", "#fyp"]

        platform_list = [p.strip() for p in platforms.split(",") if p.strip()]

        sched_dt = None
        if scheduled_at:
            try:
                sched_dt = datetime.fromisoformat(scheduled_at)
            except Exception:
                pass

        new_job = PostJob(
            job_uuid=job_uuid,
            title=title,
            description=description or title,
            tags=json.dumps(tag_list, ensure_ascii=False),
            media_type="video",
            source_path=v_path,
            video_path=out_video,
            cover_path=c_path,
            audio_path=a_path,
            target_platforms=json.dumps(platform_list, ensure_ascii=False),
            status="pending" if not sched_dt else "scheduled",
            scheduled_at=sched_dt
        )

        db.add(new_job)
        db.commit()
        db.refresh(new_job)

        return {"success": True, "job_id": new_job.id, "title": new_job.title}

    finally:
        db.close()


@app.get("/api/config/accounts")
async def get_accounts_config():
    acc_path = CONFIG_DIR / "accounts.json"
    if acc_path.exists():
        with open(acc_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


@app.post("/api/config/accounts")
async def save_accounts_config(config_data: Dict[str, Any]):
    acc_path = CONFIG_DIR / "accounts.json"
    with open(acc_path, "w", encoding="utf-8") as f:
        json.dump(config_data, f, indent=2, ensure_ascii=False)
    publisher.reload()
    return {"success": True}


@app.get("/api/config/settings")
async def get_settings():
    set_path = CONFIG_DIR / "settings.json"
    if set_path.exists():
        with open(set_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


@app.post("/api/config/settings")
async def save_settings(settings_data: Dict[str, Any]):
    set_path = CONFIG_DIR / "settings.json"
    with open(set_path, "w", encoding="utf-8") as f:
        json.dump(settings_data, f, indent=2, ensure_ascii=False)
    folder_watcher.load_config()
    publisher.reload()
    return {"success": True}


@app.post("/api/cookies/upload")
async def upload_cookies(platform: str = Form(...), cookie_file: UploadFile = File(...)):
    """Upload cookie JSON file directly from Web UI for TikTok, YouTube, or Facebook."""
    if platform not in ["tiktok", "youtube", "facebook"]:
        raise HTTPException(status_code=400, detail="Nền tảng không hợp lệ! Chỉ hỗ trợ: tiktok, youtube, facebook.")
    try:
        content = await cookie_file.read()
        cookies = json.loads(content.decode("utf-8"))
        saved = BrowserManager.save_cookies(platform, cookies)
        publisher.reload()
        return {"success": True, "platform": platform, "count": len(cookies), "saved_path": saved}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Lỗi đọc file JSON cookie: {str(e)}")

