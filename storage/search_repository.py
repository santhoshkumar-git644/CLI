"""
SearchRepository — FTS5 full-text search and regex search queries.

All queries are parameterised. This is the only code that issues
FTS5 MATCH queries against the SQLite database.
"""
from __future__ import annotations

import logging
import sqlite3

from storage.database import Database

log = logging.getLogger(__name__)


class SearchRepository:
    """Provides full-text and metadata search queries."""

    def __init__(self, db: Database) -> None:
        """Args:
            db: Shared :class:`~storage.database.Database` instance.
        """
        self._db = db

    # ------------------------------------------------------------------
    # Write operations
    # ------------------------------------------------------------------

    def upsert_content(self, path: str, name: str, content: str) -> None:
        """Store (or replace) the full-text content for *path*.

        Uses a delete-then-insert pattern because FTS5 does not support
        ``ON CONFLICT``.

        Args:
            path: Absolute filesystem path (used as the FTS row key).
            name: Filename, stored unindexed for display.
            content: Full text content to index.
        """
        # Truncate to 1 MB to avoid pathological FTS5 performance
        MAX_CHARS = 1_000_000
        truncated = content[:MAX_CHARS]
        with self._db.transaction():
            self._db.execute("DELETE FROM fts_content WHERE path = ?", (path,))
            self._db.execute(
                "INSERT INTO fts_content(path, name, content) VALUES (?, ?, ?)",
                (path, name, truncated),
            )

    def delete_content(self, path: str) -> None:
        """Remove the FTS entry for *path*.

        Args:
            path: Absolute filesystem path to remove.
        """
        with self._db.transaction():
            self._db.execute("DELETE FROM fts_content WHERE path = ?", (path,))

    # ------------------------------------------------------------------
    # Read operations
    # ------------------------------------------------------------------

    def search_content(
        self, query: str, limit: int = 50
    ) -> list[dict[str, object]]:
        """Full-text search using FTS5 MATCH.

        Args:
            query: FTS5 query string.
            limit: Maximum number of results.

        Returns:
            List of dicts with keys ``path``, ``name``, ``snippet``, ``score``.
            Empty list if the query is invalid or no results found.
        """
        sql = """
            SELECT
                path,
                name,
                snippet(fts_content, 2, '\x01', '\x02', '...', 20) AS snippet,
                rank
            FROM fts_content
            WHERE fts_content MATCH ?
            ORDER BY rank
            LIMIT ?
        """
        try:
            rows = self._db.execute(sql, (query, limit)).fetchall()
        except sqlite3.OperationalError as exc:
            log.warning("FTS5 query failed (query=%r): %s", query, exc)
            return []
        return [
            {
                "path": r["path"],
                "name": r["name"],
                "snippet": r["snippet"] or "",
                # FTS5 rank is negative; convert to a positive score
                "score": abs(float(r["rank"])) if r["rank"] else 0.0,
            }
            for r in rows
        ]

    def search_filename(
        self, pattern: str, limit: int = 50
    ) -> list[str]:
        """Search the ``files`` table by filename using LIKE.

        Args:
            pattern: SQL LIKE pattern (caller adds ``%`` wildcards).
            limit: Maximum number of paths to return.

        Returns:
            List of absolute path strings.
        """
        rows = self._db.execute(
            "SELECT absolute_path FROM files WHERE name LIKE ? LIMIT ?",
            (pattern, limit),
        ).fetchall()
        return [r[0] for r in rows]

    def search_phrase(
        self, phrase: str, limit: int = 50
    ) -> list[dict[str, object]]:
        """Exact phrase search using FTS5 quoted phrase syntax.

        Args:
            phrase: The exact phrase to find.
            limit: Maximum number of results.

        Returns:
            Same format as :meth:`search_content`.
        """
        # Escape any double-quotes in the phrase to avoid injecting FTS5 syntax
        safe_phrase = phrase.replace('"', ' ')
        fts_query = f'"{safe_phrase}"'
        return self.search_content(fts_query, limit)

    def search_regex(
        self, pattern: str, limit: int = 50
    ) -> list[dict[str, object]]:
        """Search file content using the custom ``regexp`` SQLite function.

        The ``regexp`` function is registered by :class:`~storage.database.Database`
        and uses Python’s :func:`re.search` under the hood.

        Args:
            pattern: Regular expression pattern.
            limit: Maximum number of results.

        Returns:
            List of dicts with keys ``path`` and ``name``.
        """
        try:
            rows = self._db.execute(
                "SELECT path, name FROM fts_content WHERE regexp(?, content) LIMIT ?",
                (pattern, limit),
            ).fetchall()
        except sqlite3.OperationalError as exc:
            log.warning("Regex search error (pattern=%r): %s", pattern, exc)
            return []
        return [{"path": r["path"], "name": r["name"]} for r in rows]

    def search_by_metadata(
        self,
        where_clause: str,
        params: tuple,
        limit: int = 50,
    ) -> list[str]:
        """Search the ``files`` table using a pre-built WHERE clause.

        **Security note:** *where_clause* must always originate from
        :meth:`~core.search.filters.SearchFilters.to_sql_where`, never
        from raw user input.

        Args:
            where_clause: SQL WHERE fragment (no ``WHERE`` keyword).
            params: Bound parameters for the clause.
            limit: Maximum rows to return.

        Returns:
            List of absolute path strings.
        """
        sql = f"SELECT absolute_path FROM files WHERE {where_clause} LIMIT ?"
        rows = self._db.execute(sql, (*params, limit)).fetchall()
        return [r[0] for r in rows]
