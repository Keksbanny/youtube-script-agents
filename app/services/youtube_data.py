"""Public YouTube discovery, metadata and comment collection via yt-dlp."""
import re
from statistics import median
from urllib.parse import parse_qs, urlparse


def extract_id(url: str) -> tuple[str, str]:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if host == "youtu.be":
        return "video", parsed.path.strip("/").split("/")[0]
    query_id = parse_qs(parsed.query).get("v", [None])[0]
    if query_id:
        return "video", query_id
    match = re.search(r"/(channel|@|c/|user/)([^/]+)", parsed.path)
    if match:
        return "channel", match.group(2) if match.group(1) == "channel" else match.group(0).lstrip("/")
    raise ValueError("Укажите корректную ссылку на YouTube-видео или канал")


class YouTubeDataService:
    def __init__(self):
        try:
            import yt_dlp
        except ImportError as exc:
            raise RuntimeError("Не установлен yt-dlp. Выполните: pip install -r requirements.txt") from exc
        self.yt_dlp = yt_dlp

    @staticmethod
    def _video_options(comments: int = 0) -> dict:
        options = {"quiet": True, "no_warnings": True, "skip_download": True, "extract_flat": False}
        if comments:
            options["getcomments"] = True
            options["extractor_args"] = {"youtube": {"max_comments": [str(comments)], "comment_sort": ["top"]}}
        return options

    @staticmethod
    def _comments(info: dict) -> list[dict]:
        result = []
        for item in info.get("comments") or []:
            text = (item.get("text") or "").strip()
            if text:
                result.append({"text": text, "like_count": item.get("like_count"), "timestamp": item.get("timestamp")})
        return result

    def collect_video(self, url: str, max_comments: int = 100) -> dict:
        comment_error = None
        try:
            with self.yt_dlp.YoutubeDL(self._video_options(max_comments)) as client:
                info = client.extract_info(url, download=False)
        except Exception as exc:
            if not max_comments:
                raise
            comment_error = str(exc)
            with self.yt_dlp.YoutubeDL(self._video_options(0)) as client:
                info = client.extract_info(url, download=False)
        comments = self._comments(info)
        return {
            "source": url, "status": "ok", "kind": "video", "id": info.get("id"),
            "title": info.get("title"), "description": info.get("description"),
            "channel": info.get("channel") or info.get("uploader"),
            "channel_id": info.get("channel_id"), "channel_url": info.get("channel_url") or info.get("uploader_url"),
            "views": info.get("view_count"), "likes": info.get("like_count"),
            "upload_date": info.get("upload_date"), "duration": info.get("duration"),
            "thumbnail": info.get("thumbnail"), "categories": info.get("categories") or [],
            "comments": comments,
            "comments_status": "error" if comment_error else ("collected" if comments else "unavailable_or_empty"),
            "comments_error": comment_error,
        }

    def collect_channel(self, url: str, max_videos: int = 5, comments_per_video: int = 100) -> dict:
        flat_options = {"quiet": True, "no_warnings": True, "skip_download": True, "extract_flat": "in_playlist"}
        with self.yt_dlp.YoutubeDL(flat_options) as client:
            channel = client.extract_info(url, download=False)
        entries = [item for item in (channel.get("entries") or []) if item and item.get("id")][:max_videos]
        videos = []
        for item in entries:
            candidate = item.get("webpage_url") or item.get("url") or item.get("id")
            video_url = candidate if isinstance(candidate, str) and candidate.startswith("http") else f"https://www.youtube.com/watch?v={item['id']}"
            try:
                videos.append(self.collect_video(video_url, comments_per_video))
            except Exception as exc:
                videos.append({"source": video_url, "status": "error", "error": str(exc), "comments": []})
        valid_views = [video["views"] for video in videos if isinstance(video.get("views"), (int, float))]
        successful_videos = sum(1 for video in videos if video.get("status") == "ok")
        return {
            "source": url, "status": "ok" if successful_videos else "partial", "kind": "channel", "channel": channel.get("channel") or channel.get("uploader") or channel.get("title"),
            "channel_id": channel.get("channel_id"), "channel_url": channel.get("channel_url") or url,
            "subscriber_count": channel.get("channel_follower_count"), "videos": videos,
            "video_count_sample": len(videos), "videos_successfully_collected": successful_videos,
            "median_views": median(valid_views) if valid_views else None,
            "comments_count": sum(len(video.get("comments", [])) for video in videos),
        }

    def collect_public_snapshot(self, url: str, max_comments: int = 100) -> dict:
        kind, _ = extract_id(url)
        return self.collect_video(url, max_comments) if kind == "video" else self.collect_channel(url, 5, max_comments)

    def discover_competitors(self, niche: str, limit: int = 10, videos_per_channel: int = 5, comments_per_video: int = 100, exclude: set[str] | None = None, country: str = "US") -> dict:
        exclude = exclude or set()
        query_options = {"quiet": True, "no_warnings": True, "skip_download": True, "extract_flat": True, "geo_bypass_country": country}
        try:
            with self.yt_dlp.YoutubeDL(query_options) as client:
                search = client.extract_info(f"ytsearch{max(50, limit * 5)}:{niche}", download=False)
        except Exception as exc:
            return {"status": "error", "query": niche, "requested_channels": limit, "channels_found": 0, "channels_successfully_collected": 0, "channels": [], "reason": str(exc)}
        channels: dict[str, dict] = {}
        for item in search.get("entries") or []:
            if not item:
                continue
            channel_url = item.get("channel_url") or item.get("uploader_url")
            channel_id = item.get("channel_id")
            if not channel_url and channel_id:
                channel_url = f"https://www.youtube.com/channel/{channel_id}"
            if not channel_url or channel_url in exclude or channel_id in exclude:
                continue
            channels.setdefault(channel_url, {"url": channel_url, "name": item.get("channel") or item.get("uploader"), "channel_id": channel_id})
            if len(channels) >= limit:
                break
        results = []
        for channel in channels.values():
            try:
                results.append(self.collect_channel(channel["url"], videos_per_channel, comments_per_video))
            except Exception as exc:
                results.append({**channel, "status": "error", "error": str(exc), "videos": [], "video_count_sample": 0, "comments_count": 0})
        successful = sum(1 for channel in results if channel.get("status") == "ok")
        status = "complete" if len(results) >= limit and successful >= limit else "partial"
        return {"status": status, "query": niche, "requested_channels": limit, "channels_found": len(results), "channels_successfully_collected": successful, "channels": results}
