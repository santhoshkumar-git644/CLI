"""
Embedder — connects to the AI provider to generate embeddings.
"""
from __future__ import annotations

import logging

from core.semantic.providers import ProviderAdapterProtocol

log = logging.getLogger(__name__)


class Embedder:
    """Generates embeddings using a configured ProviderAdapterProtocol."""

    def __init__(self, provider: ProviderAdapterProtocol) -> None:
        self.provider = provider

    def embed(self, text: str) -> list[float]:
        """Embed a single string."""
        return self.provider.embed(text)

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of strings.
        
        Currently calls embed sequentially, but could be optimized if the
        provider adapter supports batching.
        """
        # A real implementation could batch this, but for now we iterate
        return [self.embed(text) for text in texts]
