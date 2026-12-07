class AnalystAgent:
    name = "аналитик"

    def run(self, transcript: str, visual_notes: str = "") -> dict:
        return {
            "hook": transcript[:240],
            "promise": "объяснить тему простыми словами и привести к выводу",
            "structure": ["hook", "context", "three_points", "counterpoint", "conclusion", "cta"],
            "key_points": [p.strip()[:300] for p in transcript.split(".")[:6] if p.strip()],
            "pacing": "dynamic, visual change every 3-8 seconds",
            "visuals": visual_notes or "подсказки по кадрам не подключены",
            "cta": "мягкий призыв к обсуждению",
            "originality_boundaries": "Не копировать фразы, порядок уникальных примеров и фирменные элементы.",
        }
