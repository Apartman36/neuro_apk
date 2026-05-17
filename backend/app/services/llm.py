from typing import Any

import httpx

from app.core.config import Settings, get_settings


class LMStudioClient:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def check(self) -> tuple[bool, str | None]:
        last_error: str | None = None
        for base_url in self.settings.lm_candidate_base_urls:
            try:
                response = httpx.get(f"{base_url}/models", timeout=5)
                response.raise_for_status()
                data = response.json()
                model_ids = [item.get("id", "") for item in data.get("data", []) if isinstance(item, dict)]
                detail = ", ".join(model_ids) if model_ids else "models endpoint responded"
                return True, detail
            except Exception as exc:
                last_error = f"{base_url}: {exc}"
        return False, last_error

    def chat(self, messages: list[dict[str, str]], max_tokens: int = 768, temperature: float | None = None) -> str:
        payload: dict[str, Any] = {
            "model": self.settings.lm_studio_model,
            "messages": messages,
            "temperature": self.settings.llm_temperature if temperature is None else temperature,
            "max_tokens": max_tokens,
        }
        last_error: Exception | None = None
        for base_url in self.settings.lm_candidate_base_urls:
            try:
                response = httpx.post(
                    f"{base_url}/chat/completions",
                    json=payload,
                    timeout=self.settings.llm_timeout_seconds,
                )
                response.raise_for_status()
                data = response.json()
                return str(data["choices"][0]["message"]["content"]).strip()
            except Exception as exc:
                last_error = exc
        raise RuntimeError(f"LM Studio is unavailable: {last_error}")


llm_client = LMStudioClient()

