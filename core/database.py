"""
Database models and management using SQLAlchemy.
"""

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import List, Optional, Dict, Any

from sqlalchemy import (
    create_engine, Column, Integer, String, Text, DateTime, ForeignKey, Boolean
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship, scoped_session

BASE_DIR = Path(__file__).resolve().parent.parent
DB_DIR = BASE_DIR / "data"
DB_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DB_DIR / "autoposter.db"

DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = scoped_session(sessionmaker(autocommit=False, autoflush=False, bind=engine))
Base = declarative_base()


class PostJob(Base):
    __tablename__ = "post_jobs"

    id = Column(Integer, primary_key=True, index=True)
    job_uuid = Column(String(64), unique=True, index=True, nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, default="")
    tags = Column(Text, default="[]")  # JSON list
    media_type = Column(String(32), default="video")  # 'video' or 'carousel'
    source_path = Column(String(512), nullable=False)
    video_path = Column(String(512), nullable=True)
    cover_path = Column(String(512), nullable=True)
    audio_path = Column(String(512), nullable=True)
    target_platforms = Column(Text, default="[\"tiktok\", \"youtube\", \"facebook\"]")  # JSON list
    
    # Status: 'pending', 'processing', 'scheduled', 'completed', 'partial_failed', 'failed'
    status = Column(String(32), default="pending", index=True)
    scheduled_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    error_message = Column(Text, nullable=True)

    platform_logs = relationship("PlatformPublishLog", back_populates="job", cascade="all, delete-orphan")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "job_uuid": self.job_uuid,
            "title": self.title,
            "description": self.description,
            "tags": json.loads(self.tags) if self.tags else [],
            "media_type": self.media_type,
            "source_path": self.source_path,
            "video_path": self.video_path,
            "cover_path": self.cover_path,
            "audio_path": self.audio_path,
            "target_platforms": json.loads(self.target_platforms) if self.target_platforms else [],
            "status": self.status,
            "scheduled_at": self.scheduled_at.isoformat() if self.scheduled_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "error_message": self.error_message,
            "platform_logs": [log.to_dict() for log in self.platform_logs]
        }


class PlatformPublishLog(Base):
    __tablename__ = "platform_publish_logs"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("post_jobs.id"), nullable=False, index=True)
    platform = Column(String(32), nullable=False)  # tiktok, youtube, facebook
    status = Column(String(32), default="pending")  # success, failed, skipped
    post_id = Column(String(128), nullable=True)
    post_url = Column(String(512), nullable=True)
    response_data = Column(Text, nullable=True)
    published_at = Column(DateTime, nullable=True)
    error_log = Column(Text, nullable=True)

    job = relationship("PostJob", back_populates="platform_logs")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "job_id": self.job_id,
            "platform": self.platform,
            "status": self.status,
            "post_id": self.post_id,
            "post_url": self.post_url,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "error_log": self.error_log
        }


class SystemSetting(Base):
    __tablename__ = "system_settings"

    key = Column(String(128), primary_key=True)
    value = Column(Text, nullable=False)


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
