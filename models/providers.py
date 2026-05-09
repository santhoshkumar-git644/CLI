"""
AI Provider & Vector Store Protocol definitions.

These :class:`typing.Protocol` classes define the abstract interfaces that
ALL concrete AI provider adapters and vector store backends MUST implement.

Phase 1: Stub implementations only — all methods raise ``NotImplementedError``.
Phase 2: Concrete adapters (Gemini, OpenAI, Ollama, ChromaDB) replace these.

Design rule: No provider-specific code may appear outside the adapter modules
in ``core/semantic/providers/``.  Calling code must depend only on these
Protocols.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class EmbedderProtocol(Protocol):
    """Interface for any embedding backend.

    A concrete embedder converts text into a dense float vector.
    """

    def embed(self, text: str) -> list[float]:
        """Generate an embedding vector for *text*.

        Args:
            text: The input string to embed.

        Returns:
            A list of floats representing the embedding.
        """
        ...

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for a batch of strings.

        Args:
            texts: Strings to embed.

        Returns:
            A list of embedding vectors, same order as *texts*.
        """
        ...


@runtime_checkable
class VectorStoreProtocol(Protocol):
    """Interface for any vector store backend (ChromaDB, FAISS, …).

    The vector store maps string IDs to embedding vectors and supports
    nearest-neighbour retrieval.
    """

    def store(self, id: str, vector: list[float], metadata: dict[str, Any]) -> None:
        """Persist a vector with its associated metadata.

        Args:
            id: A unique string identifier for this vector.
            vector: The embedding vector.
            metadata: Arbitrary key-value pairs stored alongside the vector.
        """
        ...

    def store_batch(
        self,
        ids: list[str],
        vectors: list[list[float]],
        metadatas: list[dict[str, Any]],
    ) -> None:
        """Persist multiple vectors in a single call.

        Args:
            ids: Unique identifiers, one per vector.
            vectors: Embedding vectors.
            metadatas: Metadata dicts, one per vector.
        """
        ...

    def query(
        self, vector: list[float], top_k: int = 10
    ) -> list[dict[str, Any]]:
        """Find the *top_k* nearest neighbours to *vector*.

        Args:
            vector: Query embedding.
            top_k: Maximum number of results to return.

        Returns:
            List of dicts, each with at least ``{"id": str, "score": float,
            "metadata": dict}``, sorted descending by score.
        """
        ...

    def delete(self, id: str) -> None:
        """Remove a single vector by its ID.

        Args:
            id: The vector to remove.
        """
        ...

    def delete_batch(self, ids: list[str]) -> None:
        """Remove multiple vectors by their IDs.

        Args:
            ids: Identifiers of the vectors to remove.
        """
        ...

    def count(self) -> int:
        """Return the total number of stored vectors."""
        ...


@runtime_checkable
class AIProviderProtocol(Protocol):
    """Interface for any AI language-model provider (Gemini, OpenAI, Ollama).

    Concrete adapters live in ``core/semantic/providers/``.
    """

    @property
    def provider_name(self) -> str:
        """Human-readable provider name (e.g. ``"gemini"``)."""
        ...

    def complete(
        self,
        prompt: str,
        *,
        system_prompt: str | None = None,
        max_tokens: int = 1024,
        temperature: float = 0.2,
    ) -> str:
        """Send a completion request and return the response text.

        Args:
            prompt: The user-facing prompt (may contain sanitised file content).
            system_prompt: Optional system-level instructions.
            max_tokens: Upper bound on response length.
            temperature: Sampling temperature.

        Returns:
            The model's text response.
        """
        ...

    def embed(self, text: str) -> list[float]:
        """Generate an embedding vector for *text* using this provider.

        Args:
            text: Input string.

        Returns:
            Embedding vector as a list of floats.
        """
        ...


# ---------------------------------------------------------------------------
# Stub implementations (Phase 1 — raise NotImplementedError)
# ---------------------------------------------------------------------------


class _NotImplementedEmbedder:
    """Stub embedder that raises ``NotImplementedError`` on every call.

    Replace with a concrete implementation in Phase 2.
    """

    def embed(self, text: str) -> list[float]:
        raise NotImplementedError(
            "Semantic search is not available in Phase 1. "
            "Install the 'semantic' extras and configure an AI provider."
        )

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError(
            "Semantic search is not available in Phase 1. "
            "Install the 'semantic' extras and configure an AI provider."
        )


class _NotImplementedVectorStore:
    """Stub vector store that raises ``NotImplementedError`` on every call."""

    def store(self, id: str, vector: list[float], metadata: dict[str, Any]) -> None:
        raise NotImplementedError("Vector store not configured. Install 'semantic' extras.")

    def store_batch(
        self,
        ids: list[str],
        vectors: list[list[float]],
        metadatas: list[dict[str, Any]],
    ) -> None:
        raise NotImplementedError("Vector store not configured. Install 'semantic' extras.")

    def query(self, vector: list[float], top_k: int = 10) -> list[dict[str, Any]]:
        raise NotImplementedError("Vector store not configured. Install 'semantic' extras.")

    def delete(self, id: str) -> None:
        raise NotImplementedError("Vector store not configured. Install 'semantic' extras.")

    def delete_batch(self, ids: list[str]) -> None:
        raise NotImplementedError("Vector store not configured. Install 'semantic' extras.")

    def count(self) -> int:
        raise NotImplementedError("Vector store not configured. Install 'semantic' extras.")


class _NotImplementedAIProvider:
    """Stub AI provider that raises ``NotImplementedError`` on every call."""

    @property
    def provider_name(self) -> str:
        return "none"

    def complete(
        self,
        prompt: str,
        *,
        system_prompt: str | None = None,
        max_tokens: int = 1024,
        temperature: float = 0.2,
    ) -> str:
        raise NotImplementedError(
            "AI provider not configured. Set 'ai_provider' in your config "
            "and install the appropriate extras."
        )

    def embed(self, text: str) -> list[float]:
        raise NotImplementedError(
            "AI provider not configured. Set 'ai_provider' in your config."
        )
