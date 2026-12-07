from app.services.llm import LLMClient


class AnalystAgent:
    name = "youtube-video-analyst"

    def __init__(self, provider: str = "ollama", model: str = "llama3.2"):
        self.llm = LLMClient(provider, model)

    def run(self, transcript: str, topic: str, visual_analysis: dict | None = None) -> dict:
        if not transcript.strip():
            raise ValueError("Для анализа сценарной структуры нужен доступный транскрипт видео.")
        prompt = f"""Тема исследования: {topic}

Транскрипт исходного видео (может быть неполным):
{transcript[:50000]}

Результат визуального анализа кадров (если он был реально выполнен):
{(visual_analysis or {}).get('analysis', 'Визуальный анализ недоступен. Не делай визуальных выводов.')}

Верни JSON-объект со свойствами:
summary, hook, promise, structure (массив смысловых блоков), key_points (массив с доказательствами/цитатными фрагментами до 20 слов), open_loops, pacing_observations, visual_observations, originality_boundaries, limitations.
Разделяй наблюдения по транскрипту и по кадрам. Не выдумывай таймкоды: их нет в предоставленном тексте. Не копируй формулировки в будущий сценарий."""
        result = self.llm.generate_json("Ты профессиональный редактор и аналитик сценарной структуры YouTube. Не выдумывай данные.", prompt)
        result["transcript_status"] = "available"
        result["visual_status"] = (visual_analysis or {}).get("status", "not_requested")
        return result
