"""
RankingSystem — normalises disparate scores into a final 0.0–1.0 confidence.
"""
from __future__ import annotations


class RankingSystem:
    """Normalises search scores and calculates a final unified score.

    Currently supports BM25 (from SQLite FTS5) and Semantic (cosine similarity)
    scores. Path/regex matches are treated as exact matches (score 1.0).
    """

    def calculate_final_score(
        self,
        bm25_score: float = 0.0,
        semantic_score: float = 0.0,
        is_exact_match: bool = False,
    ) -> float:
        """Calculate the final confidence score for a search result.

        Args:
            bm25_score: Raw rank from SQLite FTS5.
            semantic_score: Cosine similarity score (0.0 to 1.0).
            is_exact_match: True if matched via filename or regex.

        Returns:
            A float between 0.0 and 1.0.
        """
        if is_exact_match:
            return 1.0

        # Normalise FTS5 score. SQLite FTS5 returns negative values where
        # more negative is better; our SearchRepository already takes the
        # absolute value, so higher is better but unbounded.
        # We squash it into 0..1 using a simple non-linear function.
        norm_bm25 = bm25_score / (bm25_score + 10.0) if bm25_score > 0 else 0.0

        # When both are present, blend them. Otherwise use whichever is non-zero.
        if bm25_score > 0 and semantic_score > 0:
            return (norm_bm25 * 0.6) + (semantic_score * 0.4)
        if semantic_score > 0:
            return semantic_score
        return norm_bm25
