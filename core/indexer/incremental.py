"""
IncrementalUpdater — detects which files need re-indexing.

Compares on-disk mtimes (fast) against the last-indexed timestamp
stored in the database to find new, modified, or deleted files.
"""
from __future__ import annotations

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any

from core.indexer.ignore import IgnoreRules

log = logging.getLogger(__name__)


class IncrementalUpdater:
    """Detects filesystem changes without a full directory scan.

    The updater compares the current on-disk state (by mtime) against
    the index to produce two lists: files that need to be (re-)indexed,
    and paths that have been deleted and should be removed from the index.
    """

    def __init__(self, file_repository: Any) -> None:
        """Args:
            file_repository: A :class:`~storage.file_repository.FileRepository` instance.
        """
        self._repo = file_repository

    def get_changes(
        self,
        root: Path,
        ignore_rules: IgnoreRules | None = None,
        scanner: Any | None = None,
    ) -> tuple[list[Path], list[str]]:
        """Return ``(files_to_index, paths_to_delete)``.

        * ``files_to_index`` — :class:`pathlib.Path` objects for files that
          are new or whose mtime is newer than ``last_indexed_at``.
        * ``paths_to_delete`` — absolute path strings for records in the
          index that no longer exist on disk.

        Args:
            root: Directory to check for changes.
            ignore_rules: Ignore ruleset to apply during the walk.
            scanner: Unused in the current implementation; reserved for
                future hash-based comparison.
        """
        rules = ignore_rules or IgnoreRules()
        rules.load_gitignore(root)

        # Snapshot of paths currently in the index for this root
        indexed_paths: set[str] = set(self._repo.get_paths_under(str(root)))
        seen_paths: set[str] = set()
        files_to_index: list[Path] = []

        for dirpath, dirnames, filenames in os.walk(str(root), topdown=True):
            dir_path = Path(dirpath)
            dirnames[:] = [
                d for d in dirnames
                if not rules.should_ignore_dir(dir_path / d)
            ]
            for filename in filenames:
                file_path = dir_path / filename
                if rules.should_ignore_file(file_path):
                    continue
                try:
                    abs_path = str(file_path.resolve())
                    seen_paths.add(abs_path)
                    file_mtime = datetime.utcfromtimestamp(
                        os.path.getmtime(str(file_path))
                    )
                    if abs_path not in indexed_paths:
                        files_to_index.append(file_path)
                    else:
                        existing = self._repo.get_by_path(abs_path)
                        if existing is None or file_mtime > existing.last_indexed_at:
                            files_to_index.append(file_path)
                except OSError as exc:
                    log.warning('Cannot stat %s: %s', file_path, exc)

        paths_to_delete = list(indexed_paths - seen_paths)
        log.info(
            'Incremental scan root=%s: %d to index, %d to delete, %d unchanged',
            root,
            len(files_to_index),
            len(paths_to_delete),
            len(seen_paths) - len(files_to_index),
        )
        return files_to_index, paths_to_delete

    def get_changes_fast(
        self,
        root: Path,
        ignore_rules: IgnoreRules | None = None,
    ) -> tuple[list[Path], list[str]]:
        """Alias for :meth:`get_changes` — uses mtime only (no hashing)."""
        return self.get_changes(root, ignore_rules)
