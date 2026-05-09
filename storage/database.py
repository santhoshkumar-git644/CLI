"""
Database — SQLite connection manager for DevSearch AI.

Handles connection pooling (one per thread), schema creation,
WAL mode, and provides a safe transaction context manager.
This is the ONLY module that imports sqlite3.
"""
from __future__ import annotations

import logging
import re
import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

log = logging.getLogger(__name__)

# Current schema version — increment when adding migrations
_SCHEMA_VERSION = 1


class Database:
    """Thread-safe SQLite connection manager.

    One connection is created per thread and reused across calls.
    WAL mode is enabled for better concurrent read performance.
    """

    def __init__(self, db_path: Path) -> None:
        """Open (or create) the database at *db_path*.

        Args:
            db_path: Filesystem path to the SQLite database file.
                Parent directories are created if they do not exist.
        """
        self._db_path = db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._local = threading.local()
        # Create schema on the calling thread
        self._create_schema()
        log.debug("Database opened at %s", db_path)

    # ------------------------------------------------------------------
    # Connection management
    # ------------------------------------------------------------------

    @property
    def connection(self) -> sqlite3.Connection:
        """Return the thread-local SQLite connection, creating it if needed."""
        if not hasattr(self._local, "conn") or self._local.conn is None:
            conn = sqlite3.connect(
                str(self._db_path),
                check_same_thread=False,
                detect_types=sqlite3.PARSE_DECLTYPES,
            )
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA busy_timeout=5000")
            conn.execute("PRAGMA synchronous=NORMAL")
            # Register custom REGEXP function
            conn.create_function("regexp", 2, _regexp)
            self._local.conn = conn
        return self._local.conn  # type: ignore[return-value]

    def execute(
        self, sql: str, params: tuple = ()
    ) -> sqlite3.Cursor:
        """Execute a single SQL statement with optional parameters.

        Args:
            sql: Parameterised SQL statement.
            params: Positional parameters to bind.

        Returns:
            The resulting cursor.
        """
        try:
            return self.connection.execute(sql, params)
        except sqlite3.Error as exc:
            log.error("SQL error [%s] params=%s: %s", sql[:80], params, exc)
            raise

    def executemany(
        self, sql: str, params_list: list[tuple]
    ) -> sqlite3.Cursor:
        """Execute a statement for each parameter tuple in *params_list*.

        Args:
            sql: Parameterised SQL statement.
            params_list: Sequence of parameter tuples.

        Returns:
            The cursor from the last execution.
        """
        try:
            return self.connection.executemany(sql, params_list)
        except sqlite3.Error as exc:
            log.error("SQL executemany error [%s]: %s", sql[:80], exc)
            raise

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """Context manager that commits on success and rolls back on exception.

        Usage::

            with db.transaction():
                db.execute("INSERT INTO ...")
                db.execute("UPDATE ...")
        """
        conn = self.connection
        try:
            yield
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    def close(self) -> None:
        """Close the thread-local connection, if open."""
        conn = getattr(self._local, "conn", None)
        if conn is not None:
            conn.close()
            self._local.conn = None
            log.debug("Database connection closed.")

    # ------------------------------------------------------------------
    # Schema
    # ------------------------------------------------------------------

    def _create_schema(self) -> None:
        """Create all tables and indexes if they do not already exist."""
        conn = self.connection
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS files (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                name             TEXT    NOT NULL,
                extension        TEXT    NOT NULL,
                absolute_path    TEXT    NOT NULL,
                size             INTEGER NOT NULL,
                hash             TEXT    NOT NULL,
                mime_type        TEXT    NOT NULL DEFAULT '',
                language         TEXT,
                owner            TEXT    NOT NULL DEFAULT '',
                permissions      TEXT    NOT NULL DEFAULT '',
                created_at       TEXT    NOT NULL,
                modified_at      TEXT    NOT NULL,
                last_indexed_at  TEXT    NOT NULL,
                UNIQUE(absolute_path)
            );

            CREATE INDEX IF NOT EXISTS idx_files_extension
                ON files(extension);
            CREATE INDEX IF NOT EXISTS idx_files_modified_at
                ON files(modified_at);
            CREATE INDEX IF NOT EXISTS idx_files_hash
                ON files(hash);
            CREATE INDEX IF NOT EXISTS idx_files_language
                ON files(language);

            CREATE VIRTUAL TABLE IF NOT EXISTS fts_content
                USING fts5(
                    path      UNINDEXED,
                    name      UNINDEXED,
                    content,
                    tokenize  = 'unicode61'
                );

            CREATE TABLE IF NOT EXISTS symbols (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                file_id          INTEGER NOT NULL,
                name             TEXT    NOT NULL,
                kind             TEXT    NOT NULL,
                line_start       INTEGER NOT NULL,
                line_end         INTEGER NOT NULL,
                signature        TEXT    NOT NULL,
                docstring        TEXT    NOT NULL,
                FOREIGN KEY(file_id) REFERENCES files(id) ON DELETE CASCADE
            );
            
            CREATE INDEX IF NOT EXISTS idx_symbols_file_id ON symbols(file_id);
            CREATE INDEX IF NOT EXISTS idx_symbols_name ON symbols(name);

            CREATE TABLE IF NOT EXISTS schema_version (
                version    INTEGER PRIMARY KEY,
                applied_at TEXT    NOT NULL
            );
        """)
        conn.commit()
        log.debug("Schema created/verified.")


# ---------------------------------------------------------------------------
# Helper functions registered as SQLite user-defined functions
# ---------------------------------------------------------------------------


def _regexp(pattern: str, string: str) -> bool:
    """SQLite user-defined REGEXP function.

    Registered as ``regexp(pattern, string)`` so queries can use::

        SELECT * FROM t WHERE regexp(?, column)
    """
    if string is None:
        return False
    try:
        return bool(re.search(pattern, string, re.IGNORECASE))
    except re.error:
        return False
