"""
AI Provider adapters for Semantic Search and Code Intelligence.
"""
from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from typing import Protocol

log = logging.getLogger(__name__)


class ProviderAdapterProtocol(Protocol):
    """Protocol for AI provider adapters."""

    def embed(self, text: str) -> list[float]:
        """Generate a vector embedding for the given text."""
        ...

    def generate(self, prompt: str) -> str:
        """Generate text based on the given prompt (e.g. for summarization)."""
        ...


class LocalProvider:
    """Local provider using sentence-transformers for embeddings."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError:
            raise RuntimeError(
                "sentence-transformers is required for LocalProvider. "
                "Install with: pip install devsearch[semantic]"
            )
        # Suppress noisy logging from huggingface/transformers if needed
        self.model = SentenceTransformer(model_name)
        log.debug("Loaded LocalProvider with model %s", model_name)

    def embed(self, text: str) -> list[float]:
        embedding = self.model.encode(text)
        # Handle both torch tensor and numpy array return types gracefully
        if hasattr(embedding, "tolist"):
            return embedding.tolist()
        return list(embedding)  # type: ignore

    def generate(self, prompt: str) -> str:
        raise NotImplementedError(
            "LocalProvider does not support generation natively. "
            "Please configure `ai_provider = 'ollama'` for Q&A functionality."
        )


class OllamaProvider:
    """Provider adapter for local Ollama daemon."""

    def __init__(self, embed_model: str = "nomic-embed-text", generate_model: str = "llama3") -> None:
        self.base_url = "http://localhost:11434/api"
        self.embed_model = embed_model
        self.generate_model = generate_model

    def _post(self, endpoint: str, payload: dict) -> dict:
        req = urllib.request.Request(
            f"{self.base_url}/{endpoint}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as e:
            log.error("Ollama API connection failed: %s", e)
            raise RuntimeError(f"Ollama connection failed: {e}. Is Ollama running?") from e

    def embed(self, text: str) -> list[float]:
        payload = {"model": self.embed_model, "prompt": text}
        data = self._post("embeddings", payload)
        return data.get("embedding", [])

    def generate(self, prompt: str) -> str:
        payload = {"model": self.generate_model, "prompt": prompt, "stream": False}
        data = self._post("generate", payload)
        return data.get("response", "")
