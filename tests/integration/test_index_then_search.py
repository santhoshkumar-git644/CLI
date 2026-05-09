"""
Integration tests for the full index and search workflow.
"""
from services.index_service import IndexService
from services.search_service import SearchService
from storage.file_repository import FileRepository
from storage.search_repository import SearchRepository


def test_index_then_search(db, test_config, tmp_path):
    # Setup test workspace
    workspace = tmp_path / "workspace"
    workspace.mkdir()

    (workspace / "script.py").write_text("def find_me():\n    return 42")
    (workspace / "notes.txt").write_text("Nothing to see here.")

    file_repo = FileRepository(db)
    search_repo = SearchRepository(db)

    # 1. Index
    idx_service = IndexService(file_repo, search_repo, test_config)
    count = idx_service.build_index(workspace)
    assert count == 2

    # 2. Search
    search_service = SearchService(file_repo, search_repo, test_config)
    results = search_service.execute_search("find_me")

    assert len(results) == 1
    assert results[0].file.name == "script.py"
    assert "42" in results[0].snippet or "find_me" in results[0].snippet
