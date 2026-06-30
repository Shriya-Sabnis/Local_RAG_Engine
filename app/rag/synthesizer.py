#This file calls the local Ollama generation endpoint with the grounded prompt and returns the model’s text response. It is the minimal answer-generation layer for Stage 4.
#This file calls the local Ollama generation endpoint and returns the model’s response. It sends a stricter grounded system instruction so the model behaves more like a retrieval-based answerer and less like a free-form assistant.


from __future__ import annotations

import requests


class OllamaChatService:
    def __init__(
        self,
        model: str | None = None,
        model_name: str | None = None,
        base_url: str = "http://localhost:11434",
        timeout_seconds: int = 120,
    ) -> None:
        self.model = model or model_name
        if not self.model:
            raise ValueError("A model name must be provided.")

        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def generate(self, prompt: str) -> str:
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                },
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
        except requests.exceptions.ReadTimeout as exc:
            raise RuntimeError(
                "Ollama generation timed out. Try a smaller model, shorter prompt, or lower top_k."
            ) from exc
        except requests.exceptions.RequestException as exc:
            raise RuntimeError(f"Ollama request failed: {exc}") from exc

        data = response.json()
        return str(data.get("response", "")).strip()