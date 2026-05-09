"""
FileRepository — CRUD operations for file metadata records.

All queries are parameterised; no string interpolation is used.
"""
from __future__ import annotations

import logging
import sqlite3
from datetime import datetime

from models.file_record import FileRecord
from models.index_stats import IndexStats
from storage.database import Database

log = logging.getLogger(__name__)


class FileRepository:
    """Provides CRUD access to the ``files`` table.

    This class is the single source of truth for file metadata persistence.
    """

    def __init__(self, db: Database) -> None:
        """Args:
            db: The shared :class:`~storage.database.Database` instance.
        """
        self._db = db

    # ------------------------------------------------------------------
    # Write operations
    # ------------------------------------------------------------------

    def upsert(self, record: FileRecord) -> int:
        """Insert or replace a file record. Returns the row ID.

        If a record with the same ``absolute_path`` already exists it is
        replaced. The corresponding FTS entry is also refreshed so that
        content search stays consistent.

        Args:
            record: The :class:`~models.file_record.FileRecord` to persist.

        Returns:
            The SQLite row ID of the inserted/replaced row.
        """
        sql = """
            INSERT INTO files (
                name, extension, absolute_path, size, hash,
                mime_type, language, owner, permissions,
                created_at, modified_at, last_indexed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(absolute_path) DO UPDATE SET
                name            = excluded.name,
                extension       = excluded.extension,
                size            = excluded.size,
                hash            = excluded.hash,
                mime_type       = excluded.mime_type,
                language        = excluded.language,
                owner           = excluded.owner,
                permissions     = excluded.permissions,
                created_at      = excluded.created_at,
                modified_at     = excluded.modified_at,
                last_indexed_at = excluded.last_indexed_at
            RETURNING id
        """
        params = (
            record.name,
            record.extension,
            record.absolute_path,
            record.size,
            record.hash,
            record.mime_type,
            record.language,
            record.owner,
            record.permissions,
            record.created_at.isoformat(),
            record.modified_at.isoformat(),
            record.last_indexed_at.isoformat(),
        )
        with self._db.transaction():
            cursor = self._db.execute(sql, params)
            row = cursor.fetchone()
            row_id: int = row[0] if row else 0

            # Refresh the FTS stub entry (content is updated by SearchRepository)
            self._db.execute(
                "DELETE FROM fts_content WHERE path = ?",
                (record.absolute_path,),
            )
            self._db.execute(
                "INSERT INTO fts_content(path, name, content) VALUES (?, ?, '')",
                (record.absolute_path, record.name),
            )
        return row_id

    def delete_by_path(self, path: str) -> bool:
        """Remove the record for *path*. Returns True if a row was deleted.

        Args:
            path: Absolute filesystem path to remove.
        """
        with self._db.transaction():
            cursor = self._db.execute(
                "DELETE FROM files WHERE absolute_path = ?", (path,)
            )
            self._db.execute(
                "DELETE FROM fts_content WHERE path = ?", (path,)
            )
        deleted: bool = cursor.rowcount > 0
        if deleted:
            log.debug("Deleted record for %s", path)
        return deleted

    def delete_by_prefix(self, path_prefix: str) -> int:
        """Delete all records whose path starts with *path_prefix*.

        Used when removing an entire directory from the index.

        Args:
            path_prefix: Directory path prefix (should end without trailing
                separator to avoid accidental prefix collisions).

        Returns:
            Number of rows deleted.
        """
        # Ensure the prefix ends with the OS separator so we don't accidentally
        # match /foo/bar when prefix is /foo/ba
        prefix = path_prefix.rstrip("/\\") + "/"
        # Also match exact path (single file case)
        with self._db.transaction():
            cursor = self._db.execute(
                "DELETE FROM files WHERE absolute_path LIKE ?",
                (prefix + "%",),
            )
            count: int = cursor.rowcount
            self._db.execute(
                "DELETE FROM fts_content WHERE path LIKE ?",
                (prefix + "%",),
            )
        log.debug("Deleted %d records under %s", count, path_prefix)
        return count

    # ------------------------------------------------------------------
    # Read operations
    # ------------------------------------------------------------------

    def get_by_path(self, path: str) -> FileRecord | None:
        """Fetch a single record by its absolute path.

        Args:
            path: Absolute filesystem path.

        Returns:
            The matching :class:`~models.file_record.FileRecord`, or ``None``.
        """
        row = self._db.execute(
            "SELECT * FROM files WHERE absolute_path = ?", (path,)
        ).fetchone()
        return self._row_to_record(row) if row else None

    def get_by_hash(self, file_hash: str) -> list[FileRecord]:
        """Return all records with the given SHA-256 *file_hash*.

        Args:
            file_hash: Hex digest to look up.
        """
        rows = self._db.execute(
            "SELECT * FROM files WHERE hash = ?", (file_hash,)
        ).fetchall()
        return [self._row_to_record(r) for r in rows]

    def get_all(self) -> list[FileRecord]:
        """Return every indexed file record."""
        rows = self._db.execute("SELECT * FROM files ORDER BY absolute_path").fetchall()
        return [self._row_to_record(r) for r in rows]

    def get_paths_under(self, directory: str) -> list[str]:
        """Return all indexed absolute paths that fall under *directory*.

        Args:
            directory: Root directory path.
        """
        prefix = directory.rstrip("/\\") + "/"
        rows = self._db.execute(
            "SELECT absolute_path FROM files WHERE absolute_path LIKE ?",
            (prefix + "%",),
        ).fetchall()
        return [r[0] for r in rows]

    def exists_with_hash(self, path: str, file_hash: str) -> bool:
        """Return True if *path* is indexed with exactly *file_hash*.

        Used by the incremental updater to skip unchanged files.

        Args:
            path: Absolute filesystem path.
            file_hash: Expected SHA-256 hex digest.
        """
        row = self._db.execute(
            "SELECT 1 FROM files WHERE absolute_path = ? AND hash = ?",
            (path, file_hash),
        ).fetchone()
        return row is not None

    def count(self) -> int:
        """Return the total number of indexed files."""
        row = self._db.execute("SELECT COUNT(*) FROM files").fetchone()
        return int(row[0])

    def get_stats(self) -> IndexStats:
        """Compute and return aggregate index statistics."""
        total = self.count()
        total_size = int(
            self._db.execute(
                "SELECT COALESCE(SUM(size), 0) FROM files"
            ).fetchone()[0]
        )
        lang_rows = self._db.execute(
            """
            SELECT language, COUNT(*) AS cnt
            FROM files
            WHERE language IS NOT NULL
            GROUP BY language
            ORDER BY cnt DESC
            """
        ).fetchall()
        ext_rows = self._db.execute(
            """
            SELECT extension, COUNT(*) AS cnt
            FROM files
            GROUP BY extension
            ORDER BY cnt DESC
            """
        ).fetchall()
        largest = self._db.execute(
            "SELECT absolute_path, size FROM files ORDER BY size DESC LIMIT 10"
        ).fetchall()
        last_indexed_raw = self._db.execute(
            "SELECT MAX(last_indexed_at) FROM files"
        ).fetchone()[0]
        unique_hashes = int(
            self._db.execute("SELECT COUNT(DISTINCT hash) FROM files").fetchone()[0]
        )
        return IndexStats(
            total_files=total,
            total_size_bytes=total_size,
            language_breakdown={r[0]: r[1] for r in lang_rows},
            extension_breakdown={r[0]: r[1] for r in ext_rows},
            largest_files=[(r[0], r[1]) for r in largest],
            last_indexed_at=(
                datetime.fromisoformat(last_indexed_raw) if last_indexed_raw else None
            ),
            total_unique_hashes=unique_hashes,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _row_to_record(row: sqlite3.Row) -> FileRecord:
        """Convert a DB row to a :class:`~models.file_record.FileRecord`."""
        return FileRecord(
            id=row["id"],
            name=row["name"],
            extension=row["extension"],
            absolute_path=row["absolute_path"],
            size=row["size"],
            hash=row["hash"],
            mime_type=row["mime_type"],
            language=row["language"],
            owner=row["owner"],
            permissions=row["permissions"],
            created_at=datetime.fromisoformat(row["created_at"]),
            modified_at=datetime.fromisoformat(row["modified_at"]),
            last_indexed_at=datetime.fromisoformat(row["last_indexed_at"]),
        )
