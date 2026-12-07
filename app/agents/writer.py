import json
import re

from app.services.llm import LLMClient


class WriterAgent:
    name = "youtube-scriptwriter"

    def __init__(self, provider: str = "ollama", model: str = "llama3.2"):
        self.llm = LLMClient(provider, model)

    def run(self, analysis: dict, topic: str, language: str = "ru", target_minutes: int = 8, research: dict | None = None) -> dict:
        research = research or {}
        target_words = max(250, int(target_minutes * 130))
        prompt = f"""Создай ПОЛНОЦЕННЫЙ оригинальный сценарий YouTube, а не план и не шаблон.

Тема: {topic}
Язык: {language}
Целевая длительность: {target_minutes} минут.
Ориентир объёма дикторского текста: около {target_words} слов (допустимо 85–120%).

Анализ исходного видео:
{json.dumps(analysis, ensure_ascii=False)[:18000]}

Исследование конкурентов, комментариев и спроса:
{json.dumps(research, ensure_ascii=False)[:22000]}

Требования:
- Напиши связный дикторский текст с конкретными фактами, объяснениями, примерами, переходами и выводом.
- Не выдумывай факты и цифры. Если доказательств нет, обозначь это или исключи утверждение.
- Используй исследования как подсказки для потребностей аудитории и общих приёмов, но не копируй чужие формулировки, порядок уникальных сцен или узнаваемый стиль автора.
- У каждого смыслового блока должны быть таймкод, полный текст диктора, визуальное действие/кадр, звук/монтаж и источники/пометка о проверке.
- Сделай сильное открытие, удерживай один центральный вопрос, добавь логичные повороты и закрой обещание в финале.
- Не заполняй объём повторами и общими фразами. Не используй placeholder-текст.

Верни только валидный JSON-объект со свойствами:
title_options (3 строки), audience, central_promise, estimated_duration_minutes, target_word_count, actual_word_count, segments (массив объектов: time, purpose, narration, visual, audio_editing, sources), full_narration, fact_notes, originality_check, research_used.
full_narration должен содержать весь текст диктора целиком. Если ответ не помещается, сократи число блоков, но не сокращай сам дикторский текст ниже целевого объёма."""
        result = self.llm.generate_json("Ты опытный автор документальных и образовательных YouTube-сценариев. Пиши оригинально, конкретно и доказательно.", prompt)
        narration = result.get("full_narration") or "\n\n".join(str(item.get("narration", "")) for item in result.get("segments", []) if isinstance(item, dict))
        word_count = len(re.findall(r"\b[\w'-]+\b", narration, flags=re.UNICODE))
        minimum = int(target_words * 0.75)
        if word_count < minimum:
            expanded = self.llm.generate_json(
                "Ты редактор-сценарист. Верни полный исправленный сценарий в JSON, сохранив структуру блоков.",
                f"Предыдущий сценарий слишком короткий: {word_count} слов при цели {target_words}. Перепиши и расширь весь сценарий до {target_words} слов за счёт содержательных объяснений, примеров и переходов. Не добавляй неподтверждённые факты. Верни те же свойства: title_options, audience, central_promise, estimated_duration_minutes, target_word_count, actual_word_count, segments (time, purpose, narration, visual, audio_editing, sources), full_narration, fact_notes, originality_check, research_used.\n\nПредыдущий вариант:\n{json.dumps(result, ensure_ascii=False)}",
            )
            expanded_narration = expanded.get("full_narration") or "\n\n".join(str(item.get("narration", "")) for item in expanded.get("segments", []) if isinstance(item, dict))
            expanded_count = len(re.findall(r"\b[\w'-]+\b", expanded_narration, flags=re.UNICODE))
            if expanded.get("segments") and expanded_count > word_count:
                result = expanded
                narration = expanded_narration
                word_count = expanded_count
        result["full_narration"] = result.get("full_narration") or narration
        result["quality"] = {
            "word_count": word_count,
            "target_word_count": target_words,
            "length_check": "pass" if word_count >= minimum else "shorter_than_target",
            "is_template": False,
        }
        if not result.get("segments") or not result.get("full_narration"):
            raise RuntimeError("Модель не вернула полный сценарий и структурированные блоки. Сценарий не сохранён как готовый.")
        return result
