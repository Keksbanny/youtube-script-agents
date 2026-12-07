import argparse
import json
from dataclasses import replace
from pathlib import Path

from dotenv import load_dotenv

from app.config import load_options, save_options
from app.pipeline import run
from app.questions import ask_options


def main() -> None:
    parser = argparse.ArgumentParser(description="YouTube research and script pipeline")
    parser.add_argument("--research-only", action="store_true", help="Collect source data and reports for Claude Code; do not generate a script")
    parser.add_argument("--video-url")
    parser.add_argument("--own-channel-url", default="")
    parser.add_argument("--topic")
    parser.add_argument("--country")
    parser.add_argument("--language")
    parser.add_argument("--period")
    parser.add_argument("--provider", choices=["ollama", "openai"])
    parser.add_argument("--model")
    parser.add_argument("--target-minutes", type=int)
    parser.add_argument("--no-visuals", action="store_true")
    parser.add_argument("--no-trends", action="store_true")
    args = parser.parse_args()

    load_dotenv()
    if args.research_only:
        options = load_options()
        updates = {
            "provider": args.provider, "model": args.model, "country": args.country,
            "language": args.language, "period": args.period, "target_minutes": args.target_minutes,
        }
        options = replace(options, **{key: value for key, value in updates.items() if value is not None})
        if args.no_visuals:
            options = replace(options, analyze_visuals=False)
        if args.no_trends:
            options = replace(options, search_trends=False)
        video_url = args.video_url or ""
        topic = args.topic or ""
        own_channel_url = args.own_channel_url
        if not video_url or not topic:
            parser.error("--research-only требует --video-url и --topic")
    else:
        options = ask_options()
        save_options(options)
        video_url = args.video_url or input("\nСсылка на исходное YouTube-видео (обязательно): ").strip()
        own_channel_url = args.own_channel_url or input("Ссылка на ваш канал (необязательно, Enter чтобы пропустить): ").strip()
        topic = args.topic or input("Тема или ниша для исследования: ").strip()
        if not video_url:
            raise SystemExit("Нужна ссылка на видео, чтобы получить транскрипт и при необходимости извлечь кадры.")
        if not topic:
            raise SystemExit("Укажите тему или нишу, чтобы найти конкурентов и проверить спрос.")

    from app.transcript import fetch_transcript

    print("\nПолучаю транскрипт. Затем соберу конкурентов, комментарии, тренды и реальные кадры видео.")
    transcript = fetch_transcript(video_url, [options.language, "en"])
    result = run(
        transcript, topic, options, video_url=video_url,
        own_channel_url=own_channel_url, research_only=args.research_only,
    )
    output_path = "research_data.json" if args.research_only else "new_script.json"
    Path(output_path).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    status = result["pipeline_status"]
    print("\nСбор данных завершён.")
    print(f"Каналы-конкуренты: найдено {status['competitor_channels_found']}, собрано {status['competitor_channels_collected']}; комментарии: {status['comments_collected']}; тренды: {status['trend_research']}; визуальный анализ: {status['visual_analysis']}.")
    if args.research_only:
        print("Исследовательские данные сохранены в research_data.json и reports/. Передайте отчёты агентам Claude Code для синтеза и сценария.")
    else:
        print("Сценарий и отчёты сохранены в new_script.json и папке reports/.")


if __name__ == "__main__":
    main()
