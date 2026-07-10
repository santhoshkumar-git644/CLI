import pytest

from core.semantic.embedder import Embedder
from core.semantic.providers import LocalProvider
from core.semantic.retriever import SemanticRetriever
from core.semantic.vector_store import ChromaVectorStore


def test_chroma_vector_store(tmp_path):
    try:
        store = ChromaVectorStore(str(tmp_path / "chroma"), "test_coll")
    except RuntimeError as e:
        if "chromadb is required" in str(e):
            pytest.skip("chromadb not installed")
        raise

    chunks = ["def foo(): pass", "class Bar: pass"]
    embeddings = [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]]
    metadatas = [{"file_path": "a.py", "kind": "func"}, {"file_path": "b.py", "kind": "class"}]
    ids = ["id1", "id2"]

    store.add_chunks(chunks, embeddings, metadatas, ids)

    # Search
    results = store.search([0.1, 0.2, 0.3], limit=1)
    assert len(results) == 1
    assert results[0]["id"] == "id1"

    # Filter search
    results = store.search([0.1, 0.2, 0.3], limit=10, filters={"file_path": "b.py"})
    assert len(results) == 1
    assert results[0]["id"] == "id2"

    # Delete by path
    store.delete_by_path("a.py")
    results = store.search([0.1, 0.2, 0.3], limit=10)
    assert len(results) == 1
    assert results[0]["id"] == "id2"

def test_local_provider():
    try:
        provider = LocalProvider("all-MiniLM-L6-v2")
    except Exception:
        pytest.skip("sentence-transformers not installed or failed to load")

    vec = provider.embed("hello world")
    assert isinstance(vec, list)
    assert isinstance(vec[0], float)
    assert len(vec) == 384

    with pytest.raises(NotImplementedError):
        provider.generate("hello world")

def test_embedder_and_retriever():
    class DummyProvider:
        def embed(self, text):
            return [0.1, 0.2]
        def generate(self, text):
            return text

    class DummyStore:
        def search(self, query_embedding, limit, filters=None):
            return [{"id": "x", "text": "matched text", "metadata": {"file_path": "test.py"}}]

    embedder = Embedder(DummyProvider())
    retriever = SemanticRetriever(DummyStore(), embedder)

    res = retriever.retrieve("query")
    assert len(res) == 1
    assert res[0]["text"] == "matched text"
