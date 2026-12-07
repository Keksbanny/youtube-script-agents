"""Small provider adapter shared by analysis, vision and script generation."""
import base64
import json
import os
from urllib.request import Request, urlopen


class LLMClient:
    def __init__(self, provider: str = "ollama", model: str = "llama3.2"):
        self.provider = provider
        self.model = model

    def generate(self, system: str, prompt: str, images: list[bytes] | None = None, json_mode: bool = False) -> str:
        images = images or []
        if self.provider == "openai":
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise RuntimeError("Не найден OPENAI_API_KEY. Добавьте ключ в .env или выберите локальную Ollama.")
            try:
                from openai import OpenAI
            except ImportError as exc:
                raise RuntimeError("Установите зависимости: pip install -r requirements.txt") from exc
            content = [{"type": "text", "text": prompt}]
            for frame in images:
                encoded = base64.b64encode(frame).decode("ascii")
                content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{encoded}"}})
            request = {
                "model": self.model,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": content}],
                "temperature": 0.4,
            }
            if json_mode:
                request["response_format"] = {"type": "json_object"}
            response = OpenAI(api_key=api_key).chat.completions.create(**request)
            return response.choices[0].message.content or ""
        if self.provider == "ollama":
            payload = {
                "model": self.model,
                "stream": False,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt, **({"images": [base64.b64encode(frame).decode("ascii") for frame in images]} if images else {})},
                ],
                "options": {"temperature": 0.4},
            }
            if json_mode:
                payload["format"] = "json"
            url = os.getenv("OLLAMA_HOST", "http://localhost:11434").rstrip("/") + "/api/chat"
            request = Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"})
            try:
                with urlopen(request, timeout=600) as response:
                    result = json.loads(response.read().decode("utf-8"))
                return result.get("message", {}).get("content", "")
            except Exception as exc:
                raise RuntimeError(f"Не удалось обратиться к Ollama ({url}). Проверьте, что Ollama запущена и модель {self.model} установлена. Детали: {exc}") from exc
        raise ValueError("provider должен быть 'ollama' или 'openai'")

    def generate_json(self, system: str, prompt: str) -> dict:
        raw = self.generate(system, prompt, json_mode=True).strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        try:
            value = json.loads(raw)
        except json.JSONDecodeError:
            start, end = raw.find("{"), raw.rfind("}")
            if start < 0 or end <= start:
                raise RuntimeError(f"Модель вернула невалидный JSON. Сокращённый ответ: {raw[:500]}")
            try:
                value = json.loads(raw[start:end + 1])
            except json.JSONDecodeError as exc:
                raise RuntimeError(f"Модель вернула невалидный JSON. Сокращённый ответ: {raw[:500]}") from exc
        if not isinstance(value, dict):
            raise RuntimeError("Модель должна вернуть JSON-объект.")
        return value
