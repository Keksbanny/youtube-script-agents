"""Google Trends adapter. Never substitutes guessed topics for missing data."""
from datetime import datetime, timezone


class TrendService:
    def suggest(self, niche: str, country: str = "US", period: str = "today 12-m", max_related: int = 10) -> dict:
        try:
            from pytrends.request import TrendReq
        except ImportError:
            return {"status": "unavailable", "source": "Google Trends", "reason": "Не установлен pytrends. Выполните pip install -r requirements.txt.", "topics": []}
        try:
            client = TrendReq(hl="en-US", tz=0, timeout=(10, 25), retries=2, backoff_factor=0.2)
            client.build_payload([niche], cat=0, timeframe=period, geo=country, gprop="youtube")
            interest = client.interest_over_time()
            related = client.related_queries()
            rows = []
            if not interest.empty:
                for index, row in interest.tail(52).iterrows():
                    rows.append({"date": index.isoformat(), "interest": int(row[niche]), "is_partial": bool(row.get("isPartial", False))})
            query_data = related.get(niche, {}) if related else {}
            rising = query_data.get("rising")
            top = query_data.get("top")
            topics = []
            for label, frame in (("rising", rising), ("top", top)):
                if frame is not None and not frame.empty:
                    for _, row in frame.head(max_related).iterrows():
                        topics.append({"query": str(row.get("query", "")), "value": str(row.get("value", "")), "type": label})
            return {
                "status": "ok" if rows or topics else "no_data", "source": "Google Trends YouTube Search",
                "checked_at": datetime.now(timezone.utc).isoformat(), "geo": country, "period": period,
                "keyword": niche, "interest_over_time": rows, "related_queries": topics,
                "note": "Индекс относительного интереса Google Trends, не абсолютное число поисков.",
            }
        except Exception as exc:
            return {"status": "error", "source": "Google Trends YouTube Search", "geo": country, "period": period, "reason": str(exc), "topics": []}
