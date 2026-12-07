class TrendService:
    """Keeps trend research separate from competitor analysis."""

    def suggest(self, niche: str, competitor_insights: dict) -> list[dict]:
        topics = competitor_insights.get("recurring_comment_topics", [])[:3]
        return [
            {"title": f"Ответ аудитории на вопрос о {niche}", "signals": topics, "reason": "комментарии конкурента"},
            {"title": f"Что конкуренты не объяснили про {niche}", "signals": topics, "reason": "контентный пробел"},
        ]
