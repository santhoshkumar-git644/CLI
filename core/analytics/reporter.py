"""
Analytics Reporter for repository health and metrics.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from core.git.git_service import GitService
from storage.file_repository import FileRepository
from storage.symbol_repository import SymbolRepository

log = logging.getLogger(__name__)


@dataclass
class RepositoryReport:
    """Consolidated repository health and analytics report."""
    total_files: int
    total_size_bytes: int
    language_breakdown: dict[str, int]
    largest_files: list[dict[str, Any]]
    oldest_file: Optional[dict[str, Any]]
    newest_file: Optional[dict[str, Any]]
    average_file_size: int
    todo_count: int
    health_score: int
    git_analytics: Optional[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_files": self.total_files,
            "total_size_bytes": self.total_size_bytes,
            "language_breakdown": self.language_breakdown,
            "largest_files": self.largest_files,
            "oldest_file": self.oldest_file,
            "newest_file": self.newest_file,
            "average_file_size": self.average_file_size,
            "todo_count": self.todo_count,
            "health_score": self.health_score,
            "git_analytics": self.git_analytics
        }


class AnalyticsReporter:
    """Generates repository analytics reports."""

    def __init__(
        self,
        file_repo: FileRepository,
        symbol_repo: SymbolRepository,
        repo_root: Path
    ) -> None:
        self._file_repo = file_repo
        self._symbol_repo = symbol_repo
        self._repo_root = repo_root

    def generate_report(self) -> RepositoryReport:
        """Generate a complete repository report."""
        stats = self._file_repo.get_stats()

        # Calculate language breakdown
        langs = self._file_repo._db.execute(
            "SELECT language, count(*) as c FROM files WHERE language IS NOT NULL AND language != '' GROUP BY language ORDER BY c DESC"
        ).fetchall()
        language_breakdown = {row["language"]: row["c"] for row in langs}

        # Largest files
        largest = self._file_repo._db.execute(
            "SELECT absolute_path, size FROM files ORDER BY size DESC LIMIT 10"
        ).fetchall()
        largest_files = [{"path": row["absolute_path"], "size": row["size"]} for row in largest]

        # Oldest and newest files
        oldest_row = self._file_repo._db.execute(
            "SELECT absolute_path, created_at FROM files ORDER BY created_at ASC LIMIT 1"
        ).fetchone()
        newest_row = self._file_repo._db.execute(
            "SELECT absolute_path, created_at FROM files ORDER BY created_at DESC LIMIT 1"
        ).fetchone()

        oldest = {"path": oldest_row["absolute_path"], "date": oldest_row["created_at"]} if oldest_row else None
        newest = {"path": newest_row["absolute_path"], "date": newest_row["created_at"]} if newest_row else None

        # TODO/FIXME count
        # In a real implementation we would query the FTS index for "TODO" or "FIXME".
        todo_count = 0
        try:
            todo_query = self._file_repo._db.execute(
                "SELECT count(*) as c FROM fts_content WHERE content MATCH 'TODO OR FIXME'"
            ).fetchone()
            if todo_query:
                todo_count = todo_query["c"]
        except Exception:
            pass

        total_files = stats.total_files
        avg_size = stats.total_size_bytes // total_files if total_files > 0 else 0

        # Calculate health score (0-100)
        # Base: 100
        # -1 for every TODO/FIXME (up to -30)
        # +10 if we have good language diversity or docs (heuristics)
        health = 100
        health -= min(todo_count, 30)

        # Check docs
        try:
            docs_count = self._symbol_repo._db.execute("SELECT count(*) as c FROM symbols WHERE docstring IS NOT NULL AND docstring != ''").fetchone()["c"]
            total_symbols = self._symbol_repo._db.execute("SELECT count(*) as c FROM symbols").fetchone()["c"]
            if total_symbols > 0:
                doc_ratio = docs_count / total_symbols
                # Add up to 10 points for good docs
                doc_points = int(doc_ratio * 10)
                health = min(100, health + doc_points)
            else:
                health -= 10 # penalty for no symbols/code found
        except Exception:
            pass

        health = max(0, min(100, health))

        # Git Analytics
        git_service = GitService(self._repo_root)
        git_stats = git_service.get_analytics()

        return RepositoryReport(
            total_files=total_files,
            total_size_bytes=stats.total_size_bytes,
            language_breakdown=language_breakdown,
            largest_files=largest_files,
            oldest_file=oldest,
            newest_file=newest,
            average_file_size=avg_size,
            todo_count=todo_count,
            health_score=health,
            git_analytics=git_stats.to_dict() if git_stats.is_git_repo else None
        )
