"""
QA orchestrator for Retrieval-Augmented Generation.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from core.config.schema import DevSearchConfig
from core.semantic.prompts import build_grounded_prompt

log = logging.getLogger(__name__)


@dataclass
class SourceRef:
    path: str
    relevance: float
    kind: str
    name: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "relevance": self.relevance,
            "kind": self.kind,
            "name": self.name,
        }


@dataclass
class Answer:
    text: str
    sources: list[SourceRef]
    grounded: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "sources": [s.to_dict() for s in self.sources],
            "grounded": self.grounded,
        }


class AnswerService:
    """Orchestrates Retrieval-Augmented Generation using the configured LLM."""

    def __init__(self, retriever: Any, provider: Any, config: DevSearchConfig) -> None:
        self.retriever = retriever
        self.provider = provider
        self.min_relevance = config.qa.min_relevance

    def ask(self, question: str) -> Answer:
        """Answer a question using grounded codebase retrieval.
        
        Args:
            question: User's question.
            
        Returns:
            Answer object containing text, sources, and grounding status.
        """
        if not question or not question.strip():
            return Answer("nothing found", [], False)

        # 1. Retrieve conceptually related chunks
        chunks = self.retriever.retrieve(question, top_k=5)

        # 2. Filter strictly by relevance threshold
        valid_chunks = [c for c in chunks if c["score"] >= self.min_relevance]

        if not valid_chunks:
            # SAFETY CONSTRAINT: No generation without relevant context
            return Answer("nothing found", [], False)

        # 3. Build grounded prompt
        prompt = build_grounded_prompt(question, valid_chunks)

        # 4. Generate answer
        text = self.provider.generate(prompt)

        # 5. Extract sources
        sources = []
        for c in valid_chunks:
            meta = c.get("metadata", {})
            sources.append(
                SourceRef(
                    path=meta.get("file_path", "unknown"),
                    relevance=c.get("score", 0.0),
                    kind=meta.get("kind", "text_chunk"),
                    name=meta.get("name", ""),
                )
            )

        # SAFETY CONSTRAINT: No answer without sources
        assert sources, "No sources for grounded answer"

        return Answer(text, sources, True)
