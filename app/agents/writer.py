class WriterAgent:
    name = "сценарист"

    def run(self, analysis: dict, topic: str, language: str = "ru", target_minutes: int = 8) -> dict:
        total_seconds = max(60, int(target_minutes * 60))
        hook_end = 20
        context_end = min(90, total_seconds // 4)
        body_end = max(context_end + 30, int(total_seconds * 0.82))
        def stamp(seconds: int) -> str:
            return f"{seconds // 60:02d}:{seconds % 60:02d}"
        return {
            "topic": topic, "language": language, "duration_minutes": target_minutes,
            "title_options": [topic, f"Что скрывается за темой: {topic}", f"Главный вопрос о теме: {topic}"],
            "segments": [
                {"time": f"00:00-{stamp(hook_end)}", "visual": "быстрый контрастный кадр и заголовок", "voice": f"Сегодня разберём: {topic}. Начнём с неожиданного вопроса."},
                {"time": f"{stamp(hook_end)}-{stamp(context_end)}", "visual": "контекст и схема из трёх пунктов", "voice": "Вот что происходит и почему это касается зрителя."},
                {"time": f"{stamp(context_end)}-{stamp(body_end)}", "visual": "самостоятельные примеры и перебивки", "voice": "Разберём ключевые причины и проверим каждую на конкретном примере."},
                {"time": f"{stamp(body_end)}-{stamp(total_seconds)}", "visual": "итоговая схема и финальный кадр", "voice": "Главный вывод такой: важен не только факт, но и следующий шаг."},
            ],
            "originality_check": ["новые формулировки", "новые примеры", "не сохранён порядок уникальных деталей исходника"],
        }

