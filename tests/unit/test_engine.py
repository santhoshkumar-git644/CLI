from core.search.engine import SearchEngine


def test_search_engine_text():
    class DummyFileRepo:
        def get_by_path(self, path):
            from datetime import datetime

            from models.file_record import FileRecord
            return FileRecord(
                id=1,
                name="test.py",
                extension=".py",
                absolute_path=path,
                size=10,
                hash="abc",
                mime_type="text/plain",
                language="python",
                owner="user",
                permissions="644",
                created_at=datetime.now(),
                modified_at=datetime.now(),
                last_indexed_at=datetime.now(),
            )

    class DummySearchRepo:
        def search_content(self, query, limit):
            return [{"path": "a.py", "score": 1.0, "snippet": "hello"}]
        def search_filename(self, pattern, limit):
            return ["a.py"]

    engine = SearchEngine(DummyFileRepo(), DummySearchRepo())

    res = engine.search("hello", "content")
    assert len(res) == 1
    assert res[0].file.name == "test.py"

    res2 = engine.search("hello", "filename")
    assert len(res2) == 1

def test_search_engine_semantic():
    class DummyRetriever:
        def retrieve(self, query, top_k):
            return [{"score": 0.9, "text": "chunk", "metadata": {"file_path": "a.py"}}]

    class DummyFileRepo:
        def get_by_path(self, path):
            from datetime import datetime

            from models.file_record import FileRecord
            return FileRecord(
                id=1,
                name="test.py",
                extension=".py",
                absolute_path=path,
                size=10,
                hash="abc",
                mime_type="text/plain",
                language="python",
                owner="user",
                permissions="644",
                created_at=datetime.now(),
                modified_at=datetime.now(),
                last_indexed_at=datetime.now(),
            )

    engine = SearchEngine(DummyFileRepo(), None, semantic_retriever=DummyRetriever())
    res = engine.search("query", "semantic")
    assert len(res) == 1
    assert "chunk" in res[0].snippet
