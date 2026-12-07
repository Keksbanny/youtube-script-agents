import json
from app.config import save_options
from app.pipeline import run
from app.questions import ask_options
from app.transcript import fetch_transcript
from app.services.youtube_data import YouTubeDataService

def main() -> None:
    options = ask_options()
    save_options(options)
    url = input("\nВставьте ссылку на YouTube: ").strip()
    competitor_url = input("Ссылка на канал или видео конкурента (можно Enter): ").strip()
    topic = input("Какая тема или направление интересует? ").strip() or "актуальные изменения в жизни людей"
    print("\nПолучаю субтитры и запускаю двух агентов...")
    snapshot = YouTubeDataService().collect_public_snapshot(competitor_url) if competitor_url else None
    result = run(fetch_transcript(url, [options.language, "en"]), topic, options, competitor_snapshot=snapshot)
    with open("new_script.json", "w", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2)
    print("Готово: new_script.json")

if __name__ == "__main__":
    main()
