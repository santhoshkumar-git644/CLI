"""
Chunker — splits text into overlapping chunks for embedding.

This implementation is complete and does not require Phase 2 extras.
"""
from __future__ import annotations


class Chunker:
    """Splits text into overlapping fixed-size chunks."""

    def chunk(
        self,
        text: str,
        chunk_size: int = 512,
        overlap: int = 64,
    ) -> list[str]:
        """Split *text* into chunks of *chunk_size* words with *overlap* word overlap.

        Args:
            text: Input text to chunk.
            chunk_size: Target chunk size in words.
            overlap: Number of words to overlap between consecutive chunks.

        Returns:
            List of text chunks.
        """
        words = text.split()
        if not words:
            return []
        chunks: list[str] = []
        step = max(1, chunk_size - overlap)
        start = 0
        while start < len(words):
            chunk = words[start : start + chunk_size]
            chunks.append(' '.join(chunk))
            start += step
        return chunks
