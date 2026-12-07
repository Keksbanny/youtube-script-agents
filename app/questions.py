from app.config import RunOptions, load_options


def ask_options() -> RunOptions:
    current = load_options()
    print("\nНастройки исследования. Enter оставляет значение в скобках.\n")
    provider = input(f"Модель [ollama/openai] ({current.provider}): ").strip().lower() or current.provider
    if provider not in {"ollama", "openai"}:
        print("Неизвестный провайдер, оставляю текущий:", current.provider)
        provider = current.provider
    model_default = current.model if provider == current.provider else ("gpt-4o-mini" if provider == "openai" else "llama3.2")
    model = input(f"Название модели ({model_default}): ").strip() or model_default
    language = input(f"Язык сценария ({current.language}): ").strip() or current.language
    country = input(f"Страна аудитории, код ISO ({current.country}): ").strip().upper() or current.country
    period = input(f"Период Google Trends ({current.period}): ").strip() or current.period
    try:
        minutes = int(input(f"Длительность в минутах ({current.target_minutes}): ").strip() or current.target_minutes)
        competitors = int(input(f"Сколько конкурентов, минимум 10 ({max(10, current.max_competitors)}): ").strip() or max(10, current.max_competitors))
        videos = int(input(f"Видео на канал ({current.videos_per_competitor}): ").strip() or current.videos_per_competitor)
        comments = int(input(f"Комментариев на видео ({current.comments_per_video}): ").strip() or current.comments_per_video)
    except ValueError as exc:
        raise ValueError("Количество минут, каналов, видео и комментариев должно быть целым числом.") from exc
    if minutes < 1 or competitors < 10 or videos < 1 or comments < 0:
        raise ValueError("Укажите минимум 1 минуту, 10 конкурентов, 1 видео и неотрицательное число комментариев.")
    visuals = input(f"Анализировать кадры через vision-модель? [Д/н] ({'Д' if current.analyze_visuals else 'н'}): ").strip().lower()
    trends = input(f"Проверять Google Trends? [Д/н] ({'Д' if current.search_trends else 'н'}): ").strip().lower()
    return RunOptions(
        provider=provider, model=model, language=language, country=country, period=period,
        target_minutes=minutes, max_competitors=competitors, videos_per_competitor=videos,
        comments_per_video=comments,
        analyze_visuals=current.analyze_visuals if not visuals else visuals in {"д", "да", "y", "yes"},
        search_trends=current.search_trends if not trends else trends in {"д", "да", "y", "yes"},
    )
