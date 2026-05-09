"""
SearchResult — a single result returned by any search mode.

Wraps a :class:`~models.file_record.FileRecord` with relevance metadata
produced by the search engine (score, snippet, hit location, match type).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from models.file_record import FileRecord

#: All valid search-mode identifiers.
MatchType = Literal["filename", "content", "phrase", "regex", "fuzzy", "prefix", "metadata"]


@dataclass
class SearchResult:
    """A ranked search hit.

    Attributes:
        file: The matched :class:`~models.file_record.FileRecord`.
        score: Relevance score ≥ 0.0. Higher is more relevant.
            For filename/metadata searches, this is 1.0 when no ranking
            is applied.
        snippet: A short excerpt from the file content around the match,
            or ``None`` for filename/metadata-only matches.
        line_number: 1-based line number of the match inside the file,
            or ``None`` when the match is not line-specific.
        match_type: Which search mode produced this result.
        highlights: List of matched substrings within *snippet* for
            terminal highlighting.
    """

    file: FileRecord
    score: float
    snippet: str | None = None
    line_number: int | None = None
    match_type: MatchType = "content"
    highlights: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        """Serialise to a plain dictionary (JSON-safe)."""
        return {
            "file": self.file.to_dict(),
            "score": self.score,
            "snippet": self.snippet,
            "line_number": self.line_number,
            "match_type": self.match_type,
            "highlights": self.highlights,
        }

    def __repr__(self) -> str:
        return (
            f"SearchResult(file={self.file.name!r}, score={self.score:.4f}, "
            f"match_type={self.match_type!r})"
        )
