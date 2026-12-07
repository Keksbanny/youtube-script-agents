from app.agents.analyst import AnalystAgent
from app.agents.writer import WriterAgent
from app.config import RunOptions
from app.agents.competitor import CompetitorAgent
from app.services.trends import TrendService

def run(transcript: str, topic: str, options: RunOptions, visual_notes: str = "", competitor_snapshot: dict | None = None) -> dict:
    analysis = AnalystAgent().run(transcript, visual_notes if options.analyze_visuals else "")
    competitor = CompetitorAgent().run(competitor_snapshot or {})
    trends = TrendService().suggest(topic, competitor) if options.search_trends else []
    selected_topic = trends[0]["title"] if trends else topic
    return {"analysis": analysis, "competitor": competitor, "trends": trends, "script": WriterAgent().run(analysis, selected_topic, options.language, options.target_minutes)}
