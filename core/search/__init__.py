"""
Search engine — query execution, filtering, and result ranking.

Public interface:
    SearchFilters — builds SQL WHERE clauses for metadata filtering
    RankingSystem — normalises and combines search scores
    SearchEngine  — executes multi-modal searches
"""
from core.search.engine import SearchEngine
from core.search.filters import SearchFilters
from core.search.ranking import RankingSystem

__all__ = ["RankingSystem", "SearchEngine", "SearchFilters"]
