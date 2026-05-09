"""
Semantic Retriever — searches VectorStore using embeddings.
"""
from __future__ import annotations

import logging
from typing import Any

from core.semantic.embedder import Embedder
from core.semantic.vector_store import VectorStoreProtocol

log = logging.getLogger(__name__)


class SemanticRetriever:
    """Searches the vector store using conceptual queries."""

    def __init__(self, vector_store: VectorStoreProtocol, embedder: Embedder) -> None:
        self.vector_store = vector_store
        self.embedder = embedder

    def retrieve(self, query: str, top_k: int = 10, filters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """Retrieve the most semantically relevant chunks for a query.

        Args:
            query: The natural language query.
            top_k: Number of results to return.
            filters: Optional metadata filters.

        Returns:
            List of result dictionaries containing score, text, and metadata.
        """
        log.debug("Semantic query: '%s' (top_k=%d)", query, top_k)

        try:
            # Generate embedding for the query
            query_embedding = self.embedder.embed(query)

            # Search the vector store
            results = self.vector_store.search(
                query_embedding=query_embedding,
                limit=top_k,
                filters=filters,
            )

            log.debug("Found %d semantic matches", len(results))
            return results

        except Exception as e:
            log.error("Semantic retrieval failed: %s", e)
            # Re-raise so the upstream service (e.g. Ask) knows it failed
            raise
