"""
Semantic Search (Phase 2) — natural-language queries using embeddings.

Not yet implemented. Install the 'semantic' extras and configure an AI
provider to enable this feature.
"""
from core.semantic.chunker import Chunker
from core.semantic.embedder import Embedder
from core.semantic.retriever import SemanticRetriever

__all__ = ["Chunker", "Embedder", "SemanticRetriever"]
