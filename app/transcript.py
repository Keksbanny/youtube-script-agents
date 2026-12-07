import re
from urllib.parse import parse_qs, urlparse

from youtube_transcript_api import YouTubeTranscriptApi


def video_id(url: str) -> str:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if host == "youtu.be":
        candidate = parsed.path.strip("/").split("/")[0]
    else:
        candidate = parse_qs(parsed.query).get("v", [None])[0]
        if not candidate:
            match = re.search(r"/shorts/([\w-]{11})", parsed.path)
            candidate = match.group(1) if match else None
    if not candidate or not re.fullmatch(r"[\w-]{11}", candidate):
        raise ValueError("Не удалось найти корректный ID видео в ссылке YouTube")
    return candidate


def fetch_transcript(url: str, languages: list[str] | None = None) -> str:
    transcript = YouTubeTranscriptApi().fetch(video_id(url), languages=languages or ["ru", "en"])
    text = " ".join(item.text for item in transcript)
    return re.sub(r"\s+", " ", text).strip()
