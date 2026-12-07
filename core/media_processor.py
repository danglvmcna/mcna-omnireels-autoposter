"""
Media processing engine for OmniReels AutoPoster.
Handles:
- FFmpeg detection and execution.
- TikTok Carousel generation (photos + BGM + transitions + cover).
- Prepending cover frame to videos (guaranteeing cover displays as preview).
- Mixing / replacing background music (BGM) with volume leveling.
- Aspect ratio normalization to vertical 9:16 (1080x1920).
"""

import json
import logging
import os
from pathlib import Path
import shutil
import subprocess
from typing import List, Optional, Tuple, Dict, Any

from PIL import Image, ImageFilter

logger = logging.getLogger("media_processor")
logger.setLevel(logging.INFO)


class MediaProcessor:
    def __init__(self, ffmpeg_bin: Optional[str] = None):
        self.ffmpeg_bin = ffmpeg_bin or self._find_ffmpeg()
        if not self.ffmpeg_bin:
            logger.warning("FFmpeg executable not found! Some media processing functions will fail until FFmpeg is available.")
        else:
            logger.info(f"Using FFmpeg binary: {self.ffmpeg_bin}")

    def _find_ffmpeg(self) -> Optional[str]:
        """Auto-detect FFmpeg binary via imageio_ffmpeg, PATH, or standard directories."""
        # 1. Check imageio_ffmpeg
        try:
            import imageio_ffmpeg
            exe = imageio_ffmpeg.get_ffmpeg_exe()
            if exe and os.path.exists(exe):
                return exe
        except ImportError:
            pass

        # 2. Check PATH
        path_which = shutil.which("ffmpeg")
        if path_which:
            return path_which

        # 3. Check common Windows paths
        common_paths = [
            r"C:\ffmpeg\bin\ffmpeg.exe",
            r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
            os.path.expanduser(r"~\ffmpeg\bin\ffmpeg.exe"),
            os.path.expanduser(r"~\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"),
        ]
        for p in common_paths:
            if os.path.exists(p):
                return p

        return None

    def ensure_ffmpeg(self) -> str:
        if not self.ffmpeg_bin or not os.path.exists(self.ffmpeg_bin):
            self.ffmpeg_bin = self._find_ffmpeg()
            if not self.ffmpeg_bin:
                raise RuntimeError(
                    "FFmpeg không tìm thấy trên hệ thống! Vui lòng cài đặt imageio-ffmpeg hoặc FFmpeg."
                )
        return self.ffmpeg_bin

    def run_ffmpeg(self, args: List[str], check: bool = True) -> subprocess.CompletedProcess:
        exe = self.ensure_ffmpeg()
        cmd = [exe, "-y"] + args
        logger.debug(f"Running FFmpeg command: {' '.join(cmd)}")
        res = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace"
        )
        if check and res.returncode != 0:
            logger.error(f"FFmpeg failed with code {res.returncode}:\n{res.stderr}")
            raise RuntimeError(f"Lỗi FFmpeg: {res.stderr[-400:]}")
        return res

    def get_media_info(self, file_path: str) -> Dict[str, Any]:
        """Inspect file duration, streams, and dimensions using ffmpeg output."""
        exe = self.ensure_ffmpeg()
        cmd = [exe, "-i", file_path]
        res = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace"
        )
        
        info = {
            "has_video": False,
            "has_audio": False,
            "duration": 0.0,
            "width": 0,
            "height": 0
        }
        
        output = res.stderr
        for line in output.splitlines():
            line_str = line.strip()
            if "Duration:" in line_str:
                try:
                    dur_str = line_str.split("Duration:")[1].split(",")[0].strip()
                    h, m, s = dur_str.split(":")
                    info["duration"] = float(h) * 3600 + float(m) * 60 + float(s)
                except Exception:
                    pass
            if "Stream #" in line_str and "Video:" in line_str:
                info["has_video"] = True
                # Parse dimensions like 1080x1920
                for part in line_str.split(","):
                    p = part.strip()
                    if "x" in p:
                        tokens = p.split("x")
                        if len(tokens) == 2 and tokens[0].isdigit() and tokens[1].split()[0].isdigit():
                            try:
                                info["width"] = int(tokens[0])
                                info["height"] = int(tokens[1].split()[0])
                            except Exception:
                                pass
            if "Stream #" in line_str and "Audio:" in line_str:
                info["has_audio"] = True
                
        return info

    def normalize_image_to_vertical(
        self,
        image_path: str,
        output_path: str,
        target_size: Tuple[int, int] = (1080, 1920),
        blur_background: bool = True
    ) -> str:
        """
        Resize image to 9:16 vertical ratio (1080x1920) without stretching.
        Applies a stylish blurred background of the image itself behind it.
        """
        tw, th = target_size
        img = Image.open(image_path).convert("RGB")
        orig_w, orig_h = img.size

        # If already exactly target_size, just save
        if (orig_w, orig_h) == (tw, th):
            img.save(output_path, quality=95)
            return output_path

        canvas = Image.new("RGB", (tw, th), (15, 15, 15))

        if blur_background:
            # Scale image to cover entire canvas and blur
            scale_cover = max(tw / orig_w, th / orig_h)
            bg_w, bg_h = int(orig_w * scale_cover), int(orig_h * scale_cover)
            bg_img = img.resize((bg_w, bg_h), Image.Resampling.LANCZOS)
            # Crop to center
            left = (bg_w - tw) // 2
            top = (bg_h - th) // 2
            bg_cropped = bg_img.crop((left, top, left + tw, top + th))
            bg_blurred = bg_cropped.filter(ImageFilter.GaussianBlur(radius=25))
            canvas.paste(bg_blurred, (0, 0))

        # Scale foreground to fit inside canvas without crop
        scale_fit = min(tw / orig_w, th / orig_h)
        fg_w, fg_h = int(orig_w * scale_fit), int(orig_h * scale_fit)
        fg_img = img.resize((fg_w, fg_h), Image.Resampling.LANCZOS)
        offset_x = (tw - fg_w) // 2
        offset_y = (th - fg_h) // 2

        canvas.paste(fg_img, (offset_x, offset_y))
        canvas.save(output_path, quality=95)
        return output_path

    def generate_carousel_video(
        self,
        image_paths: List[str],
        audio_path: Optional[str] = None,
        cover_path: Optional[str] = None,
        output_path: Optional[str] = None,
        duration_per_slide: float = 3.0,
        target_resolution: Tuple[int, int] = (1080, 1920)
    ) -> str:
        """
        Creates a high-quality vertical 9:16 video slideshow from carousel images and background music.
        - If cover_path is given and not in image_paths, it is inserted as slide #1.
        - Pre-normalizes all images to 1080x1920 with blurred background.
        - Adds soundtrack with fadeout matching video length.
        """
        if not image_paths:
            raise ValueError("Cần ít nhất một ảnh để tạo carousel video!")

        temp_dir = Path(output_path).parent / f"temp_carousel_{os.getpid()}"
        temp_dir.mkdir(parents=True, exist_ok=True)

        try:
            # 1. Prepare ordered list of images
            final_images = []
            if cover_path and os.path.exists(cover_path) and cover_path not in image_paths:
                final_images.append(cover_path)
            final_images.extend(image_paths)

            # 2. Normalize each image to 1080x1920
            prepared_images = []
            for idx, img_p in enumerate(final_images):
                norm_path = str(temp_dir / f"slide_{idx:03d}.jpg")
                self.normalize_image_to_vertical(img_p, norm_path, target_resolution, blur_background=True)
                prepared_images.append(norm_path)

            total_video_duration = len(prepared_images) * duration_per_slide

            # 3. Write concat demuxer text file
            concat_txt = temp_dir / "slides.txt"
            with open(concat_txt, "w", encoding="utf-8") as f:
                for img_p in prepared_images:
                    safe_p = Path(img_p).as_posix()
                    f.write(f"file '{safe_p}'\n")
                    f.write(f"duration {duration_per_slide:.2f}\n")
                # Repeat last file to satisfy ffmpeg concat demuxer requirement
                safe_last = Path(prepared_images[-1]).as_posix()
                f.write(f"file '{safe_last}'\n")

            # 4. Build FFmpeg command
            args = [
                "-f", "concat",
                "-safe", "0",
                "-i", str(concat_txt)
            ]

            if audio_path and os.path.exists(audio_path):
                # Add audio with stream looping if shorter than slides, and fade out at the end
                audio_info = self.get_media_info(audio_path)
                dur = total_video_duration
                args.extend([
                    "-stream_loop", "-1",
                    "-i", audio_path,
                    "-filter_complex",
                    f"[1:a]afade=t=out:st={max(0.0, dur - 1.5):.2f}:d=1.5[aout]",
                    "-map", "0:v:0",
                    "-map", "[aout]",
                    "-t", f"{dur:.2f}"
                ])
            else:
                # Generate silent audio track (required by some platforms like TikTok/Shorts)
                args.extend([
                    "-f", "lavfi",
                    "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                    "-map", "0:v:0",
                    "-map", "1:a:0",
                    "-t", f"{total_video_duration:.2f}"
                ])

            args.extend([
                "-c:v", "libx264",
                "-pix_fmt", "yuv420p",
                "-r", "30",
                "-c:a", "aac",
                "-b:a", "192k",
                "-shortest",
                output_path
            ])

            self.run_ffmpeg(args)
            return output_path

        finally:
            # Clean up temp folder
            if temp_dir.exists():
                shutil.rmtree(temp_dir, ignore_errors=True)

    def prepend_cover_frame(
        self,
        video_path: str,
        cover_path: str,
        output_path: str,
        duration: float = 0.5
    ) -> str:
        """
        Inserts cover image as the first 0.5s of the video.
        Ensures TikTok / Reels / Shorts display the cover frame as thumbnail automatically.
        """
        v_info = self.get_media_info(video_path)
        vw = v_info["width"] or 1080
        vh = v_info["height"] or 1920

        temp_dir = Path(output_path).parent / f"temp_cover_{os.getpid()}"
        temp_dir.mkdir(parents=True, exist_ok=True)
        temp_cover_norm = str(temp_dir / "cover_norm.jpg")
        temp_cover_clip = str(temp_dir / "cover_clip.mp4")

        try:
            self.normalize_image_to_vertical(cover_path, temp_cover_norm, (vw, vh))

            # Render cover as short silent video clip matching video params
            cover_args = [
                "-loop", "1",
                "-i", temp_cover_norm,
                "-f", "lavfi",
                "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
                "-c:v", "libx264",
                "-t", f"{duration:.2f}",
                "-pix_fmt", "yuv420p",
                "-r", "30",
                "-c:a", "aac",
                "-ar", "48000",
                "-ac", "2",
                temp_cover_clip
            ]
            self.run_ffmpeg(cover_args)

            # Concat using filter_complex to guarantee 100% audio and video stream continuity
            args = [
                "-i", temp_cover_clip,
                "-i", video_path,
                "-filter_complex", "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]",
                "-map", "[v]",
                "-map", "[a]",
                "-c:v", "libx264",
                "-c:a", "aac",
                "-ar", "48000",
                "-ac", "2",
                "-pix_fmt", "yuv420p",
                output_path
            ]
            self.run_ffmpeg(args)
            return output_path

        finally:
            if temp_dir.exists():
                shutil.rmtree(temp_dir, ignore_errors=True)

    def mix_background_music(
        self,
        video_path: str,
        bgm_path: str,
        output_path: str,
        bgm_volume: float = 0.25,
        keep_original: bool = True
    ) -> str:
        """
        Mixes BGM with video audio.
        If original audio exists and keep_original=True:
            Original audio volume = 1.0, BGM volume = bgm_volume.
        Else:
            Replaces audio with BGM.
        """
        v_info = self.get_media_info(video_path)
        duration = v_info["duration"]
        has_audio = v_info["has_audio"]

        args = [
            "-i", video_path,
            "-stream_loop", "-1",
            "-i", bgm_path
        ]

        if has_audio and keep_original:
            filter_str = (
                f"[0:a]volume=1.0[a0];"
                f"[1:a]volume={bgm_volume:.2f}[a1];"
                f"[a0][a1]amix=inputs=2:duration=first:dropout_transition=2[aout]"
            )
            args.extend([
                "-filter_complex", filter_str,
                "-map", "0:v:0",
                "-map", "[aout]"
            ])
        else:
            filter_str = f"[1:a]volume={max(bgm_volume, 0.8):.2f}[aout]"
            args.extend([
                "-filter_complex", filter_str,
                "-map", "0:v:0",
                "-map", "[aout]"
            ])

        args.extend([
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            output_path
        ])

        self.run_ffmpeg(args)
        return output_path

    def extract_cover_thumbnail(self, video_path: str, output_image_path: str, timestamp_sec: float = 0.0) -> str:
        """Extract a single frame from video to use as thumbnail."""
        args = [
            "-ss", f"{timestamp_sec:.2f}",
            "-i", video_path,
            "-vframes", "1",
            "-q:v", "2",
            output_image_path
        ]
        self.run_ffmpeg(args)
        return output_image_path
