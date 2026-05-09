"""
IndexStats — aggregate statistics about the current index state.

Produced by :class:`~storage.file_repository.FileRepository` and surfaced
via :class:`~services.index_service.IndexService`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class IndexStats:
    """Summary statistics for the file index.

    Attributes:
        total_files: Total number of indexed files.
        total_size_bytes: Combined size of all indexed files in bytes.
        language_breakdown: Mapping of language name → file count.
        extension_breakdown: Mapping of extension (e.g. ``".py"``) → count.
        largest_files: Up to 10 ``(absolute_path, size_bytes)`` tuples,
            descending by size.
        last_indexed_at: Timestamp of the most recent indexing run.
        index_path: Filesystem path of the SQLite index database.
        total_unique_hashes: Count of distinct content hashes (useful for
            spotting duplicate files at a glance).
    """

    total_files: int = 0
    total_size_bytes: int = 0
    language_breakdown: dict[str, int] = field(default_factory=dict)
    extension_breakdown: dict[str, int] = field(default_factory=dict)
    largest_files: list[tuple[str, int]] = field(default_factory=list)
    last_indexed_at: datetime | None = None
    index_path: str = ""
    total_unique_hashes: int = 0

    # ------------------------------------------------------------------
    # Derived helpers
    # ------------------------------------------------------------------

    @property
    def total_size_mb(self) -> float:
        """Return total size in megabytes (2 decimal places)."""
        return round(self.total_size_bytes / (1024 * 1024), 2)

    @property
    def average_file_size_bytes(self) -> float:
        """Return mean file size in bytes, or 0 if no files indexed."""
        if self.total_files == 0:
            return 0.0
        return self.total_size_bytes / self.total_files

    @property
    def duplicate_ratio(self) -> float:
        """Fraction of files that share a hash with at least one other file.

        A value of 0.0 means no duplicates; 1.0 means every file is a copy.
        """
        if self.total_files == 0:
            return 0.0
        duplicates = self.total_files - self.total_unique_hashes
        return duplicates / self.total_files

    def to_dict(self) -> dict[str, object]:
        """Serialise to a plain dictionary (JSON-safe)."""
        return {
            "total_files": self.total_files,
            "total_size_bytes": self.total_size_bytes,
            "total_size_mb": self.total_size_mb,
            "average_file_size_bytes": self.average_file_size_bytes,
            "language_breakdown": self.language_breakdown,
            "extension_breakdown": self.extension_breakdown,
            "largest_files": [
                {"path": p, "size_bytes": s} for p, s in self.largest_files
            ],
            "last_indexed_at": (
                self.last_indexed_at.isoformat() if self.last_indexed_at else None
            ),
            "index_path": self.index_path,
            "total_unique_hashes": self.total_unique_hashes,
            "duplicate_ratio": self.duplicate_ratio,
        }
