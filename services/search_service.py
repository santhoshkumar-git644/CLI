"""
SearchService — orchestrates search requests and validates parameters.
"""
from __future__ import annotations

import logging
from typing import Any

from core.search.engine import SearchEngine
from core.search.filters import SearchFilters
from models.search_result import SearchResult

log = logging.getLogger(__name__)


class SearchService:
    """Provides high-level search workflows for the CLI."""

    def __init__(
        self,
        file_repo: Any,
        search_repo: Any,
        config: Any,
        semantic_retriever: Any = None,
    ) -> None:
        """Args:
            file_repo: Storage repository for file metadata.
            search_repo: Storage repository for FTS5 content.
            config: :class:`~core.config.schema.DevSearchConfig` instance.
            semantic_retriever: :class:`~core.semantic.retriever.SemanticRetriever` instance.
        """
        self._config = config
        self._engine = SearchEngine(
            file_repo=file_repo,
            search_repo=search_repo,
            semantic_retriever=semantic_retriever,
        )

    def execute_search(
        self,
        query: str,
        query_type: str = "content",
        filters: SearchFilters | None = None,
        limit: int | None = None,
    ) -> list[SearchResult]:
        """Execute a search query."""
        actual_limit = limit if limit is not None else self._config.max_results

        log.info(
            "Executing %s search for %r (limit=%d, filters=%s)",
            query_type,
            query,
            actual_limit,
            bool(filters),
        )

        return self._engine.search(
            query=query,
            query_type=query_type,
            filters=filters,
            limit=actual_limit,
        )
