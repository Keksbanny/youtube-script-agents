"""Public YouTube metadata adapter that works without an API key."""
import re
import os
import json
from urllib.parse import urlencode
from urllib.request import urlopen
from urllib.parse import parse_qs, urlparse


def extract_id(url: str) -> tuple[str, str]:
    parsed = urlparse(url)
    if parsed.hostname in {"youtu.be"}:
        return "video", parsed.path.strip("/")
    query_id = parse_qs(parsed.query).get("v", [None])[0]
    if query_id:
        return "video", query_id
    channel_match = re.search(r"/(?:channel|@|c/|user/)([^/]+)", parsed.path)
    if channel_match:
        return "channel", channel_match.group(1)
    raise ValueError("Укажите ссылку на видео или канал YouTube")


class YouTubeDataService:
    def collect_public_snapshot(self, url: str, max_comments: int = 100) -> dict:
        kind, identifier = extract_id(url)
        try:
            import yt_dlp
        except ImportError:
            return {"source": url, "kind": kind, "id": identifier, "status": "install_required", "error": "Установите зависимости командой: pip install -r requirements.txt", "comments": []}
        options = {"quiet": True, "skip_download": True, "extract_flat": kind == "channel"}
        try:
            with yt_dlp.YoutubeDL(options) as client:
                info = client.extract_info(url, download=False)
            comments = self._fetch_comments(info.get("id"), max_comments) if kind == "video" else []
            return {
                "source": url,
                "kind": kind,
                "id": identifier,
                "status": "ok_without_api_key",
                "title": info.get("title"),
                "description": info.get("description"),
                "channel": info.get("channel") or info.get("uploader"),
                "views": info.get("view_count"),
                "likes": info.get("like_count"),
                "upload_date": info.get("upload_date"),
                "duration": info.get("duration"),
                "categories": info.get("categories", []),
                "comments": comments,
                "comments_note": "Загружены через YouTube Data API." if comments else "Комментарии недоступны: нужен YOUTUBE_API_KEY или у видео нет публичных комментариев.",
            }
        except Exception as error:
            return {"source": url, "kind": kind, "id": identifier, "status": "error", "error": str(error), "comments": []}

    @staticmethod
    def _fetch_comments(video_id: str | None, limit: int) -> list[dict]:
        key = os.getenv("YOUTUBE_API_KEY")
        if not key or not video_id:
            return []
        params = urlencode({"part": "snippet", "videoId": video_id, "maxResults": min(max(limit, 1), 100), "textFormat": "plainText", "key": key})
        try:
            with urlopen(f"https://www.googleapis.com/youtube/v3/commentThreads?{params}", timeout=15) as response:
                payload = json.loads(response.read().decode("utf-8"))
            return [{"text": item["snippet"]["topLevelComment"]["snippet"].get("textDisplay", ""), "like_count": item["snippet"]["topLevelComment"]["snippet"].get("likeCount", 0)} for item in payload.get("items", [])]
        except Exception:
            return []

