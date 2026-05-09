"""
SearchEngine — orchestrates queries across repositories and applies filters.
"""
from __future__ import annotations

import logging
from typing import Any

from core.search.filters import SearchFilters
from core.search.ranking import RankingSystem
from models.search_result import SearchResult

log = logging.getLogger(__name__)


class SearchEngine:
    """Executes searches and formats the results."""

    def __init__(
        self,
        file_repo: Any,
        search_repo: Any,
        semantic_retriever: Any = None,
    ) -> None:
        """Args:
            file_repo: :class:`~storage.file_repository.FileRepository` instance.
            search_repo: :class:`~storage.search_repository.SearchRepository` instance.
            semantic_retriever: :class:`~core.semantic.retriever.SemanticRetriever` instance.
        """
        self._file_repo = file_repo
        self._search_repo = search_repo
        self._semantic_retriever = semantic_retriever
        self._ranking = RankingSystem()

    def search(
        self,
        query: str,
        query_type: str = "content",
        filters: SearchFilters | None = None,
        limit: int = 50,
    ) -> list[SearchResult]:
        """Execute a search and return ranked results."""
        if query_type == "semantic":
            if not self._semantic_retriever:
                raise RuntimeError(
                    "Semantic search is not configured. Enable it in config with "
                    "a valid AI provider (e.g., 'local' or 'ollama')."
                )

            # Semantic search path
            # Convert python filters to dict for semantic store if needed
            # For simplicity, we just post-filter exactly as we do for text
            semantic_results = self._semantic_retriever.retrieve(query, top_k=limit * 2)

            valid_paths = self._get_valid_paths(filters, limit * 2) if filters else None

            results = []
            for sr in semantic_results:
                path = sr["metadata"].get("file_path")
                if not path:
                    continue

                if valid_paths is not None and path not in valid_paths:
                    continue

                record = self._file_repo.get_by_path(path)
                if not record:
                    continue

                # Semantic score is usually [0, 1]. RankingSystem expects it as BM25 proxy if we want,
                # or we just use it directly. We'll combine it.
                score = self._ranking.calculate_final_score(
                    bm25_score=sr.get("score", 0.0) * 10.0,  # Scale up for RankingSystem
                    is_exact_match=False
                )

                # Format snippet with chunk text
                chunk_text = sr.get("text", "")
                kind = sr.get("metadata", {}).get("kind", "")
                snippet_prefix = f"[{kind}] " if kind else ""

                results.append(
                    SearchResult(
                        file=record,
                        score=score,
                        snippet=f"{snippet_prefix}{chunk_text[:300]}...",
                    )
                )

            # Semantic results can have duplicates if multiple chunks match the same file
            # We'll group by file path and keep the best
            best_results = {}
            for res in results:
                path = res.file.absolute_path
                if path not in best_results or res.score > best_results[path].score:
                    best_results[path] = res

            final_results = list(best_results.values())
            final_results.sort(key=lambda r: r.score, reverse=True)
            return final_results[:limit]

        # Text search path
        raw_results = self._fetch_raw(query, query_type, limit * 2)
        if not raw_results:
            return []

        valid_paths = self._get_valid_paths(filters, limit * 2) if filters else None

        results = []
        for raw in raw_results:
            path = raw["path"]
            if valid_paths is not None and path not in valid_paths:
                continue

            record = self._file_repo.get_by_path(path)
            if not record:
                continue

            score = self._ranking.calculate_final_score(
                bm25_score=raw.get("score", 0.0),
                is_exact_match=(query_type in ("filename", "regex")),
            )
            results.append(
                SearchResult(
                    file=record,
                    score=score,
                    snippet=raw.get("snippet"),
                )
            )

        results.sort(key=lambda r: r.score, reverse=True)
        return results[:limit]

    def _fetch_raw(
        self, query: str, query_type: str, limit: int
    ) -> list[dict[str, Any]]:
        """Dispatch the query to the correct repository method."""
        if query_type == "content":
            return self._search_repo.search_content(query, limit)
        elif query_type == "phrase":
            return self._search_repo.search_phrase(query, limit)
        elif query_type == "regex":
            return self._search_repo.search_regex(query, limit)
        elif query_type == "filename":
            pattern = f"%{query}%"
            paths = self._search_repo.search_filename(pattern, limit)
            return [{"path": p, "score": 1.0} for p in paths]
        else:
            log.warning("Unknown query_type: %s", query_type)
            return []

    def _get_valid_paths(self, filters: SearchFilters, limit: int) -> set[str]:
        """Return a set of absolute paths that match the given filters."""
        where, params = filters.to_sql_where()
        if where == "1=1":
            return set()
        paths = self._search_repo.search_by_metadata(where, params, limit=limit)
        return set(paths)
