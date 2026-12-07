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

def load_options(path: str = "config.json") -> RunOptions:
    file = Path(path)
    if not file.exists():
        return RunOptions()
    try:
        values = json.loads(file.read_text(encoding="utf-8"))
        return RunOptions(**{key: values[key] for key in RunOptions.__dataclass_fields__ if key in values})
    except (OSError, ValueError, TypeError):
        return RunOptions()

