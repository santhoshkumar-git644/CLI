"""
SymbolRepository — CRUD operations for extracted AST symbols.
"""
from __future__ import annotations

import logging
from typing import Any

from storage.database import Database

log = logging.getLogger(__name__)


class SymbolRepository:
    """Provides access to the ``symbols`` table."""

    def __init__(self, db: Database) -> None:
        self._db = db

    def insert_symbols(self, file_id: int, symbols: list[dict[str, Any]]) -> None:
        """Insert a batch of symbols for a given file_id.

        Args:
            file_id: The SQLite row ID of the file.
            symbols: List of dicts, each with keys:
                     name, kind, line_start, line_end, signature, docstring
        """
        if not symbols:
            return

        sql = """
            INSERT INTO symbols (
                file_id, name, kind, line_start, line_end, signature, docstring
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        params = [
            (
                file_id,
                sym["name"],
                sym["kind"],
                sym["line_start"],
                sym["line_end"],
                sym.get("signature", ""),
                sym.get("docstring", ""),
            )
            for sym in symbols
        ]

        with self._db.transaction():
            self._db.executemany(sql, params)

    def delete_by_file_id(self, file_id: int) -> None:
        """Delete all symbols for a specific file.

        Normally CASCADE DELETE handles this when a file is removed,
        but this is useful during re-indexing (upserting a file).
        """
        with self._db.transaction():
            self._db.execute("DELETE FROM symbols WHERE file_id = ?", (file_id,))

    def get_by_file_id(self, file_id: int) -> list[dict[str, Any]]:
        """Retrieve all symbols for a specific file."""
        rows = self._db.execute(
            "SELECT * FROM symbols WHERE file_id = ? ORDER BY line_start",
            (file_id,)
        ).fetchall()

        return [dict(row) for row in rows]
