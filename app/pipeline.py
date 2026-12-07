import json
import os
from datetime import datetime, timezone
from pathlib import Path

from app.agents.analyst import AnalystAgent
from app.agents.competitor import CompetitorAgent
from app.agents.writer import WriterAgent
from app.config import RunOptions
from app.services.trends import TrendService
from app.services.visual_analysis import VisualAnalysisService
from app.services.youtube_data import YouTubeDataService


def _write_report(path: str, title: str, payload: dict) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    document = {"checked_at": datetime.now(timezone.utc).isoformat(), **payload}
    Path(path).write_text(f"# {title}\n\n```json\n{json.dumps(document, ensure_ascii=False, indent=2, default=str)}\n```\n", encoding="utf-8")


def run(
    transcript: str,
    topic: str,
    options: RunOptions,
    visual_notes: str = "",
    competitor_snapshot: dict | None = None,
    video_url: str = "",
    own_channel_url: str = "",
    research_only: bool = False,
) -> dict:
    """Run the Python implementation using the same research report contract as Claude Code."""
    youtube = YouTubeDataService()
    source_video = youtube.collect_video(video_url, options.comments_per_video) if video_url else {}
    own_channel = youtube.collect_channel(own_channel_url, options.videos_per_competitor, options.comments_per_video) if own_channel_url else {}
    exclude = {value for value in (own_channel_url, own_channel.get("channel_id")) if value}
    discovery = youtube.discover_competitors(
        topic,
        limit=max(10, options.max_competitors),
        videos_per_channel=options.videos_per_competitor,
        comments_per_video=options.comments_per_video,
        exclude=exclude,
        country=options.country,
    ) if competitor_snapshot is None else competitor_snapshot

    if source_video:
        discovery["seed_video"] = source_video
    if own_channel:
        discovery["own_channel"] = own_channel

    visual = {"status": "not_requested", "frames_analyzed": 0}
    if options.analyze_visuals and video_url:
        vision_model = options.model
        if options.provider == "ollama":
            vision_model = os.getenv("OLLAMA_VISION_MODEL", options.model)
        elif options.provider == "openai":
            vision_model = os.getenv("OPENAI_VISION_MODEL", options.model)
        visual = VisualAnalysisService().analyze(video_url, options.provider, vision_model)
    elif visual_notes:
        visual = {"status": "provided_notes", "analysis": visual_notes, "frames_analyzed": 0}

    trends = TrendService().suggest(topic, options.country, options.period) if options.search_trends else {"status": "not_requested", "topics": []}
    if research_only:
        analysis = {
            "status": "raw_research_collected", "transcript_chars": len(transcript),
            "transcript_report": "reports/source-transcript.txt", "visual_status": visual.get("status"),
            "note": "Смысловой анализ транскрипта передан Claude Code; фактический текст сохранён отдельно.",
        }
        raw_comments = [
            comment for channel in discovery.get("channels", [])
            for video in channel.get("videos", []) for comment in video.get("comments", [])
        ]
        raw_comments.extend((discovery.get("seed_video") or {}).get("comments", []))
        raw_comments.extend(
            comment for video in (discovery.get("own_channel") or {}).get("videos", [])
            for comment in video.get("comments", [])
        )
        competitor = {
            "status": discovery.get("status", "unknown"),
            "requested_channels": discovery.get("requested_channels", 10),
            "channels_found": len(discovery.get("channels", [])),
            "comments_sampled": len(raw_comments),
            "comment_samples": [item.get("text", "") for item in raw_comments[:300]],
            "analysis_status": "deferred_to_claude_code",
        }
        script = {"status": "not_requested", "reason": "research_only mode"}
        Path("reports").mkdir(parents=True, exist_ok=True)
        Path("reports/source-transcript.txt").write_text(transcript, encoding="utf-8")
    else:
        analysis = AnalystAgent(options.provider, options.model).run(transcript, topic, visual)
        competitor = CompetitorAgent(options.provider, options.model).run(discovery, topic)
        research = {"competitor_analysis": competitor, "trend_research": trends, "source_video": source_video, "own_channel": own_channel}
        script = WriterAgent(options.provider, options.model).run(analysis, topic, options.language, options.target_minutes, research)

    result = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "topic": topic,
        "options": options.__dict__,
        "source_video": source_video,
        "own_channel": own_channel,
        "competitor_discovery": discovery,
        "analysis": analysis,
        "visual_analysis": visual,
        "competitor": competitor,
        "trends": trends,
        "script": script,
        "pipeline_status": {
            "competitor_research": discovery.get("status", "unknown"),
            "competitor_channels_found": discovery.get("channels_found", len(discovery.get("channels", []))),
            "competitor_channels_collected": discovery.get("channels_successfully_collected", sum(1 for item in discovery.get("channels", []) if item.get("status") == "ok")),
            "comments_collected": competitor.get("comments_sampled", 0),
            "trend_research": trends.get("status", "unknown"),
            "visual_analysis": visual.get("status", "unknown"),
            "script_length": script.get("quality", {}).get("length_check", "not_requested" if research_only else "unknown"),
            "mode": "research_only" if research_only else "full_pipeline",
        },
    }
    _write_report("reports/competitor-analysis.md", "Анализ конкурентов", {"discovery": discovery, "analysis": competitor})
    _write_report("reports/audience-insights.md", "Анализ аудитории и комментариев", {"comments_sampled": competitor.get("comments_sampled", 0), "insights": competitor.get("insights", {}), "examples": competitor.get("audience_questions_examples", competitor.get("comment_samples", [])), "analysis_status": competitor.get("analysis_status", "complete")})
    _write_report("reports/trend-topics.md", "Поисковый спрос и тренды", trends)
    _write_report("reports/video-structure-analysis.md", "Анализ структуры и визуального ряда", {"transcript_analysis": analysis, "visual_analysis": visual})
    if not research_only:
        _write_report("reports/final-script.md", "Итоговый сценарий", script)
    _write_report("reports/team-status.md", "Статус Python pipeline", result["pipeline_status"])
    return result
