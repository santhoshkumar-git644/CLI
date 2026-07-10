"""
VectorStore — interface and ChromaDB implementation.
"""
from __future__ import annotations

import logging
from typing import Any, Protocol

log = logging.getLogger(__name__)


class VectorStoreProtocol(Protocol):
    """Protocol for vector storage operations."""

    def add_chunks(
        self,
        chunks: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict[str, Any]],
        ids: list[str],
    ) -> None:
        """Add embedded chunks to the store."""
        ...

    def search(
        self,
        query_embedding: list[float],
        limit: int = 10,
        filters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Search the store and return matching chunks.

        Returns:
            List of dicts, each containing:
            - "id": str
            - "text": str
            - "metadata": dict
            - "score": float
        """
        ...

    def delete_by_path(self, path: str) -> None:
        """Delete all chunks associated with a specific file path."""
        ...

    def delete_by_prefix(self, prefix: str) -> None:
        """Delete all chunks associated with paths starting with a prefix."""
        ...


class ChromaVectorStore:
    """Vector store implementation using ChromaDB."""

    def __init__(self, persist_directory: str, collection_name: str = "devsearch") -> None:
        try:
            import chromadb
            from chromadb.config import Settings
        except ImportError:
            raise RuntimeError(
                "chromadb is required for ChromaVectorStore. "
                "Install with: pip install devsearch[semantic]"
            )
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        log.debug("Initialised ChromaVectorStore at %s", persist_directory)

    def add_chunks(
        self,
        chunks: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict[str, Any]],
        ids: list[str],
    ) -> None:
        """Add chunks to Chroma."""
        if not chunks:
            return

        # Chroma's add/upsert handles batching automatically up to a certain limit.
        # We use upsert so that re-indexing existing IDs overwrites them safely.
        self.collection.upsert(
            documents=chunks,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids,
        )

    def search(
        self,
        query_embedding: list[float],
        limit: int = 10,
        filters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Search Chroma for similar chunks."""
        # Convert our abstract filters to Chroma's where clause if needed.
        # For this tool, filters are simple exact match on metadata keys.
        where = None
        if filters:
            if len(filters) == 1:
                where = filters
            else:
                where = {"$and": [{k: v} for k, v in filters.items()]}

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=limit,
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        output = []
        if not results["ids"] or not results["ids"][0]:
            return output

        # Chroma returns distance (Cosine distance if hnsw:space=cosine).
        # We invert it to a similarity score (1.0 - distance).
        for i in range(len(results["ids"][0])):
            doc_id = results["ids"][0][i]
            text = results["documents"][0][i]
            meta = results["metadatas"][0][i] or {}
            distance = results["distances"][0][i]

            output.append({
                "id": doc_id,
                "text": text,
                "metadata": meta,
                "score": max(0.0, 1.0 - distance),
            })
        return output

    def delete_by_path(self, path: str) -> None:
        """Delete chunks from a specific file path."""
        self.collection.delete(where={"file_path": path})

    def delete_by_prefix(self, prefix: str) -> None:
        """Delete chunks for paths matching a prefix."""
        # Chroma's 'where' clause supports $like in newer versions, but if not,
        # we might have to fetch IDs first, or just accept that prefix deletion
        # isn't optimally supported yet. We'll use $like if possible.
        try:
            self.collection.delete(where={"file_path": {"$like": f"{prefix}%"}})
        except ValueError:
            # Fallback if $like is not supported in the chromadb version:
            # Fetch and delete (inefficient, but works)
            res = self.collection.get(include=["metadatas"])
            ids_to_delete = []
            for i, meta in enumerate(res["metadatas"]):
                if meta and meta.get("file_path", "").startswith(prefix):
                    ids_to_delete.append(res["ids"][i])
            if ids_to_delete:
                self.collection.delete(ids=ids_to_delete)
