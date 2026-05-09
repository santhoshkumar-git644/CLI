"""
FastAPI Routes for DevSearch Q&A.
"""
from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from api.dependencies import AppContext, get_context
from core.semantic.providers import LocalProvider, OllamaProvider
from core.semantic.qa import AnswerService
from core.semantic.retriever import SemanticRetriever
from core.semantic.vector_store import ChromaVectorStore

log = logging.getLogger(__name__)

router = APIRouter()


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    text: str
    sources: list[dict[str, Any]]
    grounded: bool


def _get_answer_service(ctx: AppContext = Depends(get_context)) -> AnswerService:
    config = ctx.config

    # Setup Vector Store
    vector_store = ChromaVectorStore(
        persist_directory=str(config.effective_index_path.parent / "chroma")
    )

    # Setup Provider
    provider_name = config.ai_provider.lower()
    if provider_name == "ollama":
        provider = OllamaProvider()
        embedder = provider
    elif provider_name == "local":
        provider = LocalProvider(config.embedding_model)
        embedder = provider
    else:
        raise HTTPException(
            status_code=500,
            detail=f"AI provider '{provider_name}' is not supported for Q&A."
        )

    retriever = SemanticRetriever(vector_store, embedder)
    return AnswerService(retriever, provider, config)


@router.post("/ask", tags=["Q&A"], response_model=AskResponse)
def ask_question(
    req: AskRequest,
    service: AnswerService = Depends(_get_answer_service),
) -> AskResponse:
    """Answer a question grounded in the codebase."""
    try:
        answer = service.ask(req.question)
    except NotImplementedError as e:
        raise HTTPException(status_code=501, detail=str(e))
    except Exception as e:
        log.error("Failed to execute ask: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

    return AskResponse(
        text=answer.text,
        sources=[s.to_dict() for s in answer.sources],
        grounded=answer.grounded,
    )
