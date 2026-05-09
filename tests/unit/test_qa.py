"""
Tests for Retrieval-Augmented Generation Q&A.
"""
from pydantic import BaseModel

from core.semantic.qa import AnswerService


class FakeConfig(BaseModel):
    class QA(BaseModel):
        min_relevance: float = 0.35
    qa: QA = QA()


class FakeRetriever:
    def __init__(self, chunks):
        self.chunks = chunks

    def retrieve(self, query: str, top_k: int = 5, filters=None):
        return self.chunks


class FakeProvider:
    def __init__(self):
        self.generate_calls = []

    def generate(self, prompt: str) -> str:
        self.generate_calls.append(prompt)
        return "Fake answer based on prompt."

    def embed(self, text: str):
        return [0.1, 0.2, 0.3]


def test_ask_empty_query():
    retriever = FakeRetriever([])
    provider = FakeProvider()
    service = AnswerService(retriever, provider, FakeConfig())

    answer = service.ask("   ")
    assert not answer.grounded
    assert answer.text == "nothing found"
    assert len(provider.generate_calls) == 0


def test_ask_below_threshold():
    chunks = [
        {"score": 0.2, "text": "Low relevance chunk", "metadata": {"file_path": "a.py"}},
        {"score": 0.34, "text": "Almost there", "metadata": {"file_path": "b.py"}},
    ]
    retriever = FakeRetriever(chunks)
    provider = FakeProvider()
    service = AnswerService(retriever, provider, FakeConfig())

    answer = service.ask("How does this work?")

    assert not answer.grounded
    assert answer.text == "nothing found"
    assert len(provider.generate_calls) == 0


def test_ask_above_threshold():
    chunks = [
        {"score": 0.8, "text": "High relevance chunk", "metadata": {"file_path": "src/main.py", "kind": "function", "name": "do_work"}},
        {"score": 0.2, "text": "Ignored chunk", "metadata": {"file_path": "src/other.py"}},
    ]
    retriever = FakeRetriever(chunks)
    provider = FakeProvider()
    service = AnswerService(retriever, provider, FakeConfig())

    question = "How does main work?"
    answer = service.ask(question)

    assert answer.grounded
    assert answer.text == "Fake answer based on prompt."
    assert len(answer.sources) == 1

    src = answer.sources[0]
    assert src.path == "src/main.py"
    assert src.relevance == 0.8
    assert src.kind == "function"
    assert src.name == "do_work"

    # Verify prompt contents
    assert len(provider.generate_calls) == 1
    prompt = provider.generate_calls[0]
    assert question in prompt
    assert "src/main.py" in prompt
    assert "High relevance chunk" in prompt
    assert "Ignored chunk" not in prompt
