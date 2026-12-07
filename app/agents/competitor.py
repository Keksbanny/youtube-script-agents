from collections import Counter
from statistics import median
import re

from app.services.llm import LLMClient


class CompetitorAgent:
    """Compares a real sample of channels/videos and mines collected comments."""

    def __init__(self, provider: str = "ollama", model: str = "llama3.2"):
        self.llm = LLMClient(provider, model)

    def run(self, discovery: dict, topic: str) -> dict:
        channels = discovery.get("channels", [])
        comments = [comment.get("text", "") for channel in channels for video in channel.get("videos", []) for comment in video.get("comments", []) if comment.get("text")]
        seed_video = discovery.get("seed_video") or {}
        comments.extend(comment.get("text", "") for comment in seed_video.get("comments", []) if comment.get("text"))
        own_channel = discovery.get("own_channel") or {}
        comments.extend(
            comment.get("text", "")
            for video in own_channel.get("videos", [])
            for comment in video.get("comments", [])
            if comment.get("text")
        )
        question_comments = [text for text in comments if "?" in text]
        views_by_channel = []
        for channel in channels:
            views = [video.get("views") for video in channel.get("videos", []) if isinstance(video.get("views"), (int, float))]
            views_by_channel.append({"channel": channel.get("channel"), "url": channel.get("source"), "videos_sampled": len(views), "median_views": median(views) if views else None, "comments_sampled": channel.get("comments_count", 0)})
        channel_evidence = [
            {
                "channel": channel.get("channel"), "url": channel.get("source"),
                "subscriber_count": channel.get("subscriber_count"),
                "median_views": channel.get("median_views"),
                "videos": [
                    {key: video.get(key) for key in ("title", "source", "views", "likes", "upload_date", "duration", "comments_status")}
                    for video in channel.get("videos", [])
                ],
            }
            for channel in channels
        ]
        comment_summary = "\\n".join(f"- {text[:500]}" for text in comments[:250])
        prompt = f"""Тема: {topic}

Реальная выборка каналов и публичных метрик:
{channel_evidence}

Реальные комментарии (выборка):
{comment_summary or 'Комментарии не получены. Не делай выводов о мнении аудитории.'}

Верни JSON: recurring_questions, audience_needs, objections, content_gaps, recurring_topics, competitor_patterns, opportunities, limitations.
Не выдавай предположения за комментарии. Не называй корреляцию причиной успеха. Указывай конкретные каналы/видео, когда это возможно."""
        if comments or channels:
            insights = self.llm.generate_json("Ты аналитик YouTube-конкурентов и аудитории. Опирайся только на переданные данные.", prompt)
        else:
            insights = {"recurring_questions": [], "audience_needs": [], "objections": [], "content_gaps": [], "recurring_topics": [], "competitor_patterns": [], "opportunities": [], "limitations": ["Нет данных о конкурентах и комментариях."]}
        if not comments:
            for field in ("recurring_questions", "audience_needs", "objections", "content_gaps", "recurring_topics"):
                insights[field] = []
            insights.setdefault("limitations", []).append("Комментарии не были получены: выводы об аудитории не делались.")
        return {
            "status": discovery.get("status", "unavailable"),
            "requested_channels": discovery.get("requested_channels", 10),
            "channels_found": len(channels), "channels": views_by_channel,
            "comments_sampled": len(comments), "question_comments_sampled": len(question_comments),
            "audience_questions_examples": question_comments[:30],
            "comment_word_frequency": Counter(re.findall(r"[а-яА-ЯёЁa-zA-Z]{4,}", " ".join(comments).lower())).most_common(30),
            "insights": insights,
            "limitations": discovery.get("limitations", []),
        }
