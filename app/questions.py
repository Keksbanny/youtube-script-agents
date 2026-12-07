from app.config import RunOptions

def yes_no(question: str, default: bool = False) -> bool:
    suffix = " [Д/н]" if default else " [д/Н]"
    answer = input(question + suffix + ": ").strip().lower()
    return default if not answer else answer in {"д", "да", "y", "yes"}

def ask_options() -> RunOptions:
    print("\nНастроим запуск. Отвечайте: да или нет.\n")
    return RunOptions(
        use_whisper=yes_no("Использовать Whisper, если субтитров нет?"),
        analyze_visuals=yes_no("Анализировать кадры, темп монтажа и визуальные приёмы?"),
        search_trends=yes_no("Искать актуальные темы и интересы аудитории?", True),
        use_ollama=yes_no("Использовать локальную Ollama вместо облачной модели?"),
    )
