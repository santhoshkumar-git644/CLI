"""
Unit tests for SearchRepository.
"""
from storage.search_repository import SearchRepository


def test_search_repository_content(db):
    repo = SearchRepository(db)

    # Insert FTS content
    repo.upsert_content("/test/path/foo.py", "foo.py", "def hello():\n    print('world')")
    repo.upsert_content("/test/path/bar.txt", "bar.txt", "just some text about the world")

    # Search content
    results = repo.search_content("world")
    assert len(results) == 2

    results_hello = repo.search_content("hello")
    assert len(results_hello) == 1
    assert results_hello[0]["path"] == "/test/path/foo.py"

def test_search_repository_regex(db):
    repo = SearchRepository(db)
    repo.upsert_content("/test/path/foo.py", "foo.py", "def hello123_world():\n    pass")

    results = repo.search_regex(r"hello\d+_world")
    assert len(results) == 1
    assert results[0]["path"] == "/test/path/foo.py"
