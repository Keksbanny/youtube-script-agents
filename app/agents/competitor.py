from collections import Counter
import re


class CompetitorAgent:
    """Turns public competitor data into audience and content insights."""

    def run(self, snapshot: dict) -> dict:
        comments = [item.get("text", "") for item in snapshot.get("comments", [])]
        words = re.findall(r"[а-яА-ЯёЁa-zA-Z]{4,}", " ".join(comments).lower())
        questions = [text for text in comments if "?" in text]
        return {
            "source": snapshot.get("source"),
            "public_metrics": snapshot.get("metrics", {}),
            "video_metadata": {key: snapshot.get(key) for key in ("title", "channel", "views", "likes", "upload_date", "duration", "categories")},
            "audience_questions": questions[:20],
            "recurring_comment_topics": [word for word, _ in Counter(words).most_common(20)],
            "sentiment_summary": self._sentiment(comments),
            "content_gaps": ["вопросы без ответа", "часто повторяющиеся возражения", "темы с высоким интересом"],
        }

    @staticmethod
    def _sentiment(comments: list[str]) -> dict:
        positive = sum(word in "спасибо нравится полезно круто" for word in comments)
        negative = sum(word in "плохо скучно обман" for word in comments)
        return {"positive_signals": positive, "negative_signals": negative, "sample_size": len(comments)}
