"""
FileScanner — compute file metadata and SHA-256 hashes.

Security contract: symlink-escape detection prevents directory traversal.
"""
from __future__ import annotations

import hashlib
import logging
import mimetypes
import os
import platform
import stat
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

from core.indexer.ignore import IgnoreRules
from models.file_record import FileRecord

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Extension → language name mapping
# ---------------------------------------------------------------------------
_LANGUAGE_MAP: dict[str, str] = {
    '.py': 'Python', '.pyw': 'Python',
    '.js': 'JavaScript', '.mjs': 'JavaScript', '.cjs': 'JavaScript',
    '.ts': 'TypeScript', '.mts': 'TypeScript',
    '.jsx': 'JavaScript', '.tsx': 'TypeScript',
    '.c': 'C', '.h': 'C',
    '.cpp': 'C++', '.cc': 'C++', '.cxx': 'C++', '.hpp': 'C++', '.hxx': 'C++',
    '.java': 'Java',
    '.go': 'Go',
    '.rs': 'Rust',
    '.rb': 'Ruby',
    '.php': 'PHP',
    '.cs': 'C#',
    '.swift': 'Swift',
    '.kt': 'Kotlin', '.kts': 'Kotlin',
    '.scala': 'Scala',
    '.r': 'R',
    '.sh': 'Shell', '.bash': 'Shell', '.zsh': 'Shell', '.fish': 'Shell',
    '.sql': 'SQL',
    '.html': 'HTML', '.htm': 'HTML',
    '.css': 'CSS', '.scss': 'CSS', '.less': 'CSS', '.sass': 'CSS',
    '.json': 'JSON',
    '.yaml': 'YAML', '.yml': 'YAML',
    '.toml': 'TOML',
    '.xml': 'XML',
    '.md': 'Markdown', '.markdown': 'Markdown',
    '.rst': 'reStructuredText',
    '.txt': 'Text',
    '.csv': 'CSV',
    '.lua': 'Lua',
    '.dart': 'Dart',
    '.ex': 'Elixir', '.exs': 'Elixir',
    '.hs': 'Haskell',
    '.clj': 'Clojure',
    '.vim': 'Vim Script',
}

_NAMED_LANGUAGE_MAP: dict[str, str] = {
    'dockerfile': 'Dockerfile',
    'makefile': 'Makefile',
    'gemfile': 'Ruby',
    'rakefile': 'Ruby',
    'procfile': 'Text',
    'vagrantfile': 'Ruby',
}


class FileScanner:
    """Scans individual files and directory trees, producing :class:`~models.file_record.FileRecord` objects."""

    CHUNK_SIZE: int = 65_536  # 64 KB read buffer for hashing

    def __init__(self, ignore_rules: IgnoreRules | None = None) -> None:
        """Args:
            ignore_rules: Optional ignore ruleset; a default set is used if not given.
        """
        self._ignore = ignore_rules or IgnoreRules()

    def scan_file(self, path: Path, root: Path | None = None) -> FileRecord | None:
        """Scan a single file and return its :class:`~models.file_record.FileRecord`.

        Returns ``None`` if the file cannot be read, is outside *root*
        (symlink escape), or any OS-level error occurs.

        Args:
            path: Path to the file to scan.
            root: If provided, the resolved path must start with this directory.
                Used to detect and block symlink-based directory traversal.
        """
        try:
            real_path = path.resolve()
            if root is not None:
                real_root = root.resolve()
                if not str(real_path).startswith(str(real_root)):
                    log.warning(
                        'Symlink escape detected: %s resolves to %s outside %s',
                        path, real_path, real_root,
                    )
                    return None

            file_stat = path.stat()
            file_hash = self._compute_hash(path)

            mime_type = self._detect_mime(path)
            language = self._detect_language(path)
            owner = self._get_owner(file_stat)
            permissions = oct(stat.S_IMODE(file_stat.st_mode))[-3:]
            created_at = datetime.utcfromtimestamp(file_stat.st_ctime)
            modified_at = datetime.utcfromtimestamp(file_stat.st_mtime)

            return FileRecord(
                id=None,
                name=path.name,
                extension=path.suffix.lower(),
                absolute_path=str(real_path),
                size=file_stat.st_size,
                hash=file_hash,
                mime_type=mime_type,
                language=language,
                owner=owner,
                permissions=permissions,
                created_at=created_at,
                modified_at=modified_at,
            )
        except PermissionError:
            log.warning('Permission denied: %s', path)
            return None
        except OSError as exc:
            log.warning('OS error scanning %s: %s', path, exc)
            return None

    def scan_directory(
        self,
        root: Path,
        ignore_rules: IgnoreRules | None = None,
    ) -> Iterator[FileRecord]:
        """Walk *root* recursively and yield a :class:`~models.file_record.FileRecord` for each file.

        Ignored directories are pruned in-place so ``os.walk`` never
        descends into them.

        Args:
            root: Root directory to scan.
            ignore_rules: Override the instance-level ignore rules.
        """
        rules = ignore_rules or self._ignore
        for dirpath, dirnames, filenames in os.walk(str(root), topdown=True):
            dir_path = Path(dirpath)
            # Prune ignored subdirectories so os.walk skips them entirely
            dirnames[:] = [
                d for d in dirnames
                if not rules.should_ignore_dir(dir_path / d)
            ]
            for filename in filenames:
                file_path = dir_path / filename
                if rules.should_ignore_file(file_path):
                    continue
                record = self.scan_file(file_path, root=root)
                if record is not None:
                    yield record

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _compute_hash(self, path: Path) -> str:
        """Return the SHA-256 hex digest of *path*'s content."""
        sha256 = hashlib.sha256()
        with open(path, 'rb') as fh:
            while chunk := fh.read(self.CHUNK_SIZE):
                sha256.update(chunk)
        return sha256.hexdigest()

    @staticmethod
    def _detect_mime(path: Path) -> str:
        """Guess the MIME type; fall back to a text/binary probe."""
        mime, _ = mimetypes.guess_type(str(path))
        if mime:
            return mime
        # Probe the first 512 bytes to distinguish text from binary
        try:
            with open(path, encoding='utf-8', errors='strict') as fh:
                fh.read(512)
            return 'text/plain'
        except (UnicodeDecodeError, OSError):
            return 'application/octet-stream'

    @staticmethod
    def _detect_language(path: Path) -> str | None:
        """Return the programming language name for *path*, or ``None``."""
        ext = path.suffix.lower()
        if ext in _LANGUAGE_MAP:
            return _LANGUAGE_MAP[ext]
        return _NAMED_LANGUAGE_MAP.get(path.name.lower())

    @staticmethod
    def _get_owner(file_stat: os.stat_result) -> str:
        """Return the file-owner username (cross-platform)."""
        if platform.system() != 'Windows':
            try:
                import pwd
                return pwd.getpwuid(file_stat.st_uid).pw_name
            except (KeyError, ImportError, AttributeError):
                return str(getattr(file_stat, 'st_uid', ''))
        return os.environ.get('USERNAME', '')
