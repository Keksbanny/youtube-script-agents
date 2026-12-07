"""Samples actual video frames and describes them with a vision-capable model."""
import glob
import subprocess
import tempfile
from pathlib import Path

from app.services.llm import LLMClient


class VisualAnalysisService:
    def analyze(self, video_url: str, provider: str, model: str, max_frames: int = 12) -> dict:
        if not video_url:
            return {"status": "blocked", "reason": "Не передана ссылка на исходное видео.", "frames_analyzed": 0}
        if not shutil_which("ffmpeg"):
            return {"status": "blocked", "reason": "Не найден ffmpeg. Установите ffmpeg и добавьте его в PATH.", "frames_analyzed": 0}
        try:
            import yt_dlp
        except ImportError:
            return {"status": "blocked", "reason": "Не установлен yt-dlp.", "frames_analyzed": 0}
        try:
            with tempfile.TemporaryDirectory(prefix="yt-visual-") as temp_dir:
                video_path = str(Path(temp_dir) / "source.%(ext)s")
                options = {"quiet": True, "no_warnings": True, "format": "best[ext=mp4]/best", "outtmpl": video_path}
                with yt_dlp.YoutubeDL(options) as client:
                    info = client.extract_info(video_url, download=True)
                    downloaded = client.prepare_filename(info)
                frames_dir = Path(temp_dir) / "frames"
                frames_dir.mkdir()
                duration = max(1, int(info.get("duration") or 1))
                fps = min(1.0, max_frames / duration)
                pattern = str(frames_dir / "frame-%03d.jpg")
                subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", downloaded, "-vf", f"fps={fps},scale=768:-1", "-frames:v", str(max_frames), "-q:v", "4", pattern], check=True, capture_output=True, timeout=300)
                frame_paths = sorted(glob.glob(str(frames_dir / "frame-*.jpg")))
                if not frame_paths:
                    return {"status": "error", "reason": "ffmpeg не извлёк кадры из видео.", "frames_analyzed": 0}
                images = [Path(path).read_bytes() for path in frame_paths]
                description = LLMClient(provider, model).generate(
                    "Ты анализируешь только реально предоставленные кадры видео. Не додумывай движение, звук, монтаж между кадрами или то, чего не видно.",
                    "Проанализируй последовательность кадров в порядке появления. Опиши визуальные сцены, смену планов, карты, подписи, графику, действия, повторяющиеся визуальные решения и заметные изменения. Укажи, что нельзя установить по выборочным кадрам. Ответь по-русски структурированно.",
                    images=images,
                )
                return {"status": "ok", "source": video_url, "frames_analyzed": len(images), "video_duration_seconds": duration, "method": "yt-dlp download + ffmpeg frame sampling + vision model", "analysis": description}
        except Exception as exc:
            return {"status": "error", "source": video_url, "frames_analyzed": 0, "reason": str(exc)}


def shutil_which(command: str) -> str | None:
    import shutil
    return shutil.which(command)
