import re
from youtube_transcript_api import YouTubeTranscriptApi

def video_id(url: str) -> str:
    match = re.search(r"(?:v=|youtu\.be/|/shorts/)([\w-]{11})", url)
    if not match:
        raise ValueError("Не удалось найти ID видео в ссылке YouTube")
    return match.group(1)

def fetch_transcript(url: str, languages: list[str] | None = None) -> str:
    transcript = YouTubeTranscriptApi().fetch(video_id(url), languages=languages or ["ru", "en"])
    text = " ".join(item.text for item in transcript)
    return re.sub(r"\s+", " ", text).strip()
