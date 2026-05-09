from services.index_service import IndexService


def test_index_service_build_index(tmp_path):
    class DummyFileRepo:
        def upsert(self, record): return 1
        def delete_by_path(self, p): pass
        def get_stats(self): return {}
        def get_paths_under(self, root): return []

    class DummySearchRepo:
        def upsert_content(self, path, name, content): pass

    class DummyConfig:
        ignored_folders = []
        ignored_extensions = []
        max_file_size_bytes = 1000000

    service = IndexService(DummyFileRepo(), DummySearchRepo(), DummyConfig())
    test_file = tmp_path / "test.txt"
    test_file.write_text("hello")
    count = service.build_index(tmp_path)
    assert count == 1
    assert service.get_stats() == {}
