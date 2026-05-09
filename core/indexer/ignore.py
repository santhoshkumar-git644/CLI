"""
IgnoreRules — gitignore-style file/directory exclusion rules.

Security contract: patterns are sanitised to prevent directory traversal.
"""
from __future__ import annotations

import fnmatch
import logging
from pathlib import Path

log = logging.getLogger(__name__)


class IgnoreRules:
    """Manages file and directory ignore patterns.

    Patterns follow gitignore-style glob semantics.
    """

    DEFAULT_IGNORE_DIRS: frozenset[str] = frozenset({
        '.git', 'node_modules', '__pycache__', '.venv', 'venv', 'env',
        '.tox', 'dist', 'build', '.eggs', '.pytest_cache', '.ruff_cache',
        'htmlcov', '.mypy_cache', '.idea', '.vscode', 'target', 'out',
        '.gradle', '.mvn', 'coverage', '.nyc_output', 'vendor',
    })

    DEFAULT_IGNORE_EXTENSIONS: frozenset[str] = frozenset({
        '.pyc', '.pyo', '.pyd', '.class', '.o', '.obj', '.so', '.dll',
        '.dylib', '.exe', '.bin', '.a', '.lib', '.out',
        '.gif', '.bmp', '.ico', '.svg', '.webp',
        '.mp3', '.mp4', '.avi', '.mov', '.mkv', '.wav', '.flac',
        '.zip', '.tar', '.gz', '.bz2', '.7z', '.rar', '.xz',
        '.db', '.sqlite', '.sqlite3',
        '.woff', '.woff2', '.ttf', '.otf', '.eot',
    })

    def __init__(self, extra_patterns: list[str] | None = None) -> None:
        """Args:
            extra_patterns: Additional glob patterns to ignore.
        """
        self._patterns: list[str] = []
        if extra_patterns:
            for p in extra_patterns:
                self.add_pattern(p)

    def load_gitignore(self, root: Path) -> None:
        """Read ``.gitignore`` from *root* and add non-comment patterns.

        Args:
            root: Directory that may contain a ``.gitignore`` file.
        """
        gitignore = root / '.gitignore'
        if not gitignore.exists():
            return
        try:
            text = gitignore.read_text(encoding='utf-8', errors='ignore')
            for line in text.splitlines():
                line = line.strip()
                if line and not line.startswith('#'):
                    self.add_pattern(line)
        except OSError as exc:
            log.warning('Could not read .gitignore at %s: %s', root, exc)

    def add_pattern(self, pattern: str) -> None:
        """Add a glob ignore pattern.

        Security: strips ``..`` components to prevent directory traversal.

        Args:
            pattern: Glob pattern string.
        """
        safe = pattern.replace('..', '').strip('/')
        if safe:
            self._patterns.append(safe)

    def should_ignore_dir(self, dir_path: Path) -> bool:
        """Return ``True`` if *dir_path* should be excluded from indexing.

        Args:
            dir_path: Directory path to test.
        """
        name = dir_path.name
        if name in self.DEFAULT_IGNORE_DIRS:
            return True
        return any(self._matches_pattern(dir_path, p) for p in self._patterns)

    def should_ignore_file(self, file_path: Path) -> bool:
        """Return ``True`` if *file_path* should be excluded from indexing.

        Args:
            file_path: File path to test.
        """
        ext = file_path.suffix.lower()
        if ext in self.DEFAULT_IGNORE_EXTENSIONS:
            return True
        return any(self._matches_pattern(file_path, p) for p in self._patterns)

    @staticmethod
    def _matches_pattern(path: Path, pattern: str) -> bool:
        """Check whether *path* matches *pattern* (name or full path)."""
        name = path.name
        path_str = str(path)
        return (
            fnmatch.fnmatch(name, pattern)
            or fnmatch.fnmatch(path_str, pattern)
            or fnmatch.fnmatch(path_str, f'*/{pattern}')
        )
