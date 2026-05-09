"""
FileRecord — per-file metadata stored in the index.

This is the primary data transfer object between Storage ↔ Core ↔ Services.
All fields are immutable once created; updates produce new instances.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class FileRecord:
    """Complete metadata for a single indexed file.

    Attributes:
        id: Database row ID. None for records not yet persisted.
        name: Filename without directory (e.g. ``main.py``).
        extension: Lowercase extension including dot (e.g. ``".py"``). Empty
            string for files with no extension.
        absolute_path: Canonicalised absolute path as a string.
        size: File size in bytes.
        hash: SHA-256 hex digest of file contents.
        mime_type: MIME type string (e.g. ``"text/x-python"``).
        language: Detected programming language name, or ``None`` if not
            a recognised source file.
        owner: Username of the file owner (best-effort; may be empty on
            platforms where ownership is unavailable).
        permissions: Octal permission string (e.g. ``"644"``).
        created_at: File creation timestamp (ctime). On Linux this is the
            inode-change time; use ``modified_at`` for change detection.
        modified_at: Last-modified timestamp (mtime).
        last_indexed_at: When this record was written to the index.
    """

    id: int | None
    name: str
    extension: str
    absolute_path: str
    size: int
    hash: str
    mime_type: str
    language: str | None
    owner: str
    permissions: str
    created_at: datetime
    modified_at: datetime
    last_indexed_at: datetime = field(default_factory=datetime.utcnow)

    # ------------------------------------------------------------------
    # Convenience properties
    # ------------------------------------------------------------------

    @property
    def path(self) -> Path:
        """Return ``absolute_path`` as a :class:`pathlib.Path`."""
        return Path(self.absolute_path)

    @property
    def is_text(self) -> bool:
        """Return ``True`` if the MIME type indicates a text file."""
        return self.mime_type.startswith("text/") or self.mime_type in {
            "application/json",
            "application/xml",
            "application/javascript",
            "application/x-sh",
            "application/x-python",
        }

    def to_dict(self) -> dict[str, object]:
        """Serialise to a plain dictionary for JSON/logging use."""
        return {
            "id": self.id,
            "name": self.name,
            "extension": self.extension,
            "absolute_path": self.absolute_path,
            "size": self.size,
            "hash": self.hash,
            "mime_type": self.mime_type,
            "language": self.language,
            "owner": self.owner,
            "permissions": self.permissions,
            "created_at": self.created_at.isoformat(),
            "modified_at": self.modified_at.isoformat(),
            "last_indexed_at": self.last_indexed_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> FileRecord:
        """Deserialise from a plain dictionary (e.g. from a database row)."""

        def _parse_dt(v: object) -> datetime:
            if isinstance(v, datetime):
                return v
            return datetime.fromisoformat(str(v))

        return cls(
            id=data.get("id"),  # type: ignore[arg-type]
            name=str(data["name"]),
            extension=str(data["extension"]),
            absolute_path=str(data["absolute_path"]),
            size=int(data["size"]),  # type: ignore[arg-type]
            hash=str(data["hash"]),
            mime_type=str(data["mime_type"]),
            language=data.get("language"),  # type: ignore[arg-type]
            owner=str(data.get("owner", "")),
            permissions=str(data.get("permissions", "")),
            created_at=_parse_dt(data["created_at"]),
            modified_at=_parse_dt(data["modified_at"]),
            last_indexed_at=_parse_dt(data.get("last_indexed_at", datetime.utcnow())),
        )

    def __repr__(self) -> str:
        return f"FileRecord(name={self.name!r}, path={self.absolute_path!r}, size={self.size})"
