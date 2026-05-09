"""
Prompts for Retrieval-Augmented Generation Q&A.
"""
from __future__ import annotations

from typing import Any


def build_grounded_prompt(question: str, context_chunks: list[dict[str, Any]]) -> str:
    """Build a prompt that strictly grounds the generation in the retrieved chunks.
    
    Args:
        question: The user's question.
        context_chunks: List of retrieved chunks from VectorStore search.
        
    Returns:
        Formatted prompt string.
    """
    context_texts = []
    for i, chunk in enumerate(context_chunks, 1):
        meta = chunk.get("metadata", {})
        path = meta.get("file_path", "unknown")

        # If it's a code symbol, include line numbers
        if "line_start" in meta and "line_end" in meta:
            location = f"{path}:{meta['line_start']}-{meta['line_end']}"
        else:
            location = path

        text = chunk.get("text", "").strip()
        context_texts.append(f"--- Source [{i}] from {location} ---\n{text}\n")

    combined_context = "\n".join(context_texts)

    return f"""You are a strict technical documentation assistant.
Your task is to answer the user's question based ONLY on the provided source code context.

SAFETY CONSTRAINTS:
1. Do not use outside knowledge.
2. If the answer cannot be found in the provided context, you MUST say "I cannot answer this based on the provided codebase context." and nothing else.
3. Be concise and precise.
4. When you state a fact, optionally reference the source number (e.g. [1]).

CONTEXT:
{combined_context}

QUESTION:
{question}

ANSWER:
"""
