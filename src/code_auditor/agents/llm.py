"""Minimal client for a local Ollama server."""

import json
from typing import Protocol
from urllib.request import Request, urlopen

OLLAMA_URL = "http://localhost:11434/api/generate"


class LLMError(RuntimeError):
    """The model server could not produce an answer."""


class LLMClient(Protocol):
    def generate(self, prompt: str, schema: dict[str, object]) -> str: ...


class OllamaClient:
    def __init__(self, model: str = "qwen2.5-coder:7b", timeout: float = 180.0) -> None:
        self.model = model
        self.timeout = timeout

    def generate(self, prompt: str, schema: dict[str, object]) -> str:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "format": schema,  # Ollama constrains the answer to this JSON schema
            "stream": False,
            "options": {"temperature": 0, "num_ctx": 8192},
        }
        request = Request(
            OLLAMA_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                answer = json.loads(response.read())["response"]
        except (OSError, ValueError, KeyError) as error:
            raise LLMError(f"Ollama request failed: {error}") from error
        return str(answer)
