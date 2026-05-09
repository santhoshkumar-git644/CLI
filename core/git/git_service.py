"""
Git Service for analyzing repository history and authors.
"""
from __future__ import annotations

import logging
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)


@dataclass
class GitAnalytics:
    """Snapshot of git analytics for a repository."""
    is_git_repo: bool
    branch: str = ""
    commit_count: int = 0
    author_count: int = 0
    recent_commits: list[dict[str, str]] = None
    top_authors: list[dict[str, Any]] = None
    repo_age_days: int = 0
    most_modified_files: list[dict[str, Any]] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "is_git_repo": self.is_git_repo,
            "branch": self.branch,
            "commit_count": self.commit_count,
            "author_count": self.author_count,
            "recent_commits": self.recent_commits or [],
            "top_authors": self.top_authors or [],
            "repo_age_days": self.repo_age_days,
            "most_modified_files": self.most_modified_files or []
        }


class GitService:
    """Executes git commands via subprocess to gather analytics."""

    def __init__(self, repo_path: Path | str) -> None:
        self.repo_path = Path(repo_path)
        self._is_git = self._check_is_git()

    def _check_is_git(self) -> bool:
        """Verify if the directory is a git repository."""
        if not (self.repo_path / ".git").exists():
            return False
        try:
            self._run_git(["status"])
            return True
        except Exception:
            return False

    def _run_git(self, args: list[str]) -> str:
        """Run a git command in the repo directory and return stdout."""
        cmd = ["git"] + args
        result = subprocess.run(
            cmd,
            cwd=str(self.repo_path),
            capture_output=True,
            text=True,
            check=True,
            encoding="utf-8",
            errors="ignore"
        )
        return result.stdout.strip()

    def get_analytics(self) -> GitAnalytics:
        """Gather all git analytics for the repository."""
        if not self._is_git:
            return GitAnalytics(is_git_repo=False)

        analytics = GitAnalytics(is_git_repo=True)

        try:
            # Branch
            analytics.branch = self._run_git(["rev-parse", "--abbrev-ref", "HEAD"])

            # Commit Count
            count_out = self._run_git(["rev-list", "--count", "HEAD"])
            analytics.commit_count = int(count_out) if count_out.isdigit() else 0

            # Repo Age
            first_commit_date = self._run_git(["log", "--reverse", "--format=%ct", "--max-parents=0", "HEAD"])
            if first_commit_date:
                first_ts = int(first_commit_date.splitlines()[0])
                import time
                analytics.repo_age_days = max(1, int((time.time() - first_ts) / 86400))

            # Recent Commits
            # Format: hash|author|date|message
            log_out = self._run_git(["log", "-n", "5", "--format=%h|%an|%cr|%s"])
            analytics.recent_commits = []
            for line in log_out.splitlines():
                parts = line.split("|", 3)
                if len(parts) == 4:
                    analytics.recent_commits.append({
                        "hash": parts[0],
                        "author": parts[1],
                        "date": parts[2],
                        "message": parts[3]
                    })

            # Authors
            shortlog = self._run_git(["shortlog", "-sn", "--all"])
            authors = []
            for line in shortlog.splitlines():
                line = line.strip()
                if not line:
                    continue
                parts = line.split(maxsplit=1)
                if len(parts) == 2:
                    try:
                        commits = int(parts[0])
                        author = parts[1]
                        authors.append({"name": author, "commits": commits})
                    except ValueError:
                        pass
            analytics.author_count = len(authors)
            analytics.top_authors = authors[:5]

            # Most modified files
            # numstat log
            numstat = self._run_git(["log", "--pretty=format:", "--name-only"])
            file_counts = {}
            for fname in numstat.splitlines():
                fname = fname.strip()
                if fname:
                    file_counts[fname] = file_counts.get(fname, 0) + 1

            sorted_files = sorted(file_counts.items(), key=lambda x: x[1], reverse=True)
            analytics.most_modified_files = [
                {"file": k, "modifications": v} for k, v in sorted_files[:10]
            ]

        except Exception as e:
            log.debug("Error computing git analytics: %s", e)

        return analytics
