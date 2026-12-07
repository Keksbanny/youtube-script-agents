import json
from dataclasses import asdict, dataclass
from pathlib import Path

@dataclass
class RunOptions:
    use_whisper: bool = False
    analyze_visuals: bool = False
    search_trends: bool = True
    use_ollama: bool = False
    target_minutes: int = 8
    language: str = "ru"

def save_options(options: RunOptions, path: str = "config.json") -> None:
    Path(path).write_text(json.dumps(asdict(options), ensure_ascii=False, indent=2), encoding="utf-8")
