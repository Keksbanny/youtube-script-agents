import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class RunOptions:
    provider: str = "ollama"
    model: str = "llama3.2"
    language: str = "ru"
    country: str = "US"
    period: str = "today 12-m"
    target_minutes: int = 8
    max_competitors: int = 10
    videos_per_competitor: int = 5
    comments_per_video: int = 100
    analyze_visuals: bool = True
    search_trends: bool = True


def save_options(options: RunOptions, path: str = "config.json") -> None:
    Path(path).write_text(json.dumps(asdict(options), ensure_ascii=False, indent=2), encoding="utf-8")


def load_options(path: str = "config.json") -> RunOptions:
    file = Path(path)
    if not file.exists():
        provider = os.getenv("LLM_PROVIDER", "ollama")
        model = os.getenv("OPENAI_MODEL", "gpt-4o-mini") if provider == "openai" else os.getenv("OLLAMA_MODEL", "llama3.2")
        return RunOptions(provider=provider, model=model)
    try:
        values = json.loads(file.read_text(encoding="utf-8"))
        allowed = RunOptions.__dataclass_fields__
        return RunOptions(**{key: values[key] for key in allowed if key in values})
    except (OSError, ValueError, TypeError):
        return RunOptions()
