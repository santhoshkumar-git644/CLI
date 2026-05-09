"""
Unit tests for SearchFilters.
"""
from core.search.filters import SearchFilters


def test_search_filters_sql():
    filters = SearchFilters(extensions=[".py", ".js"], language="Python", max_size=1000)
    where, params = filters.to_sql_where()

    assert "extension IN (?, ?)" in where
    assert "language = ?" in where
    assert "size <= ?" in where
    assert tuple(params) == (".py", ".js", "Python", 1000)

def test_search_filters_empty():
    filters = SearchFilters()
    where, params = filters.to_sql_where()

    assert where == "1=1"
    assert params == ()
