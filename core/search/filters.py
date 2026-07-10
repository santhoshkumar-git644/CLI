"""
SearchFilters — converts UI filter parameters into safe SQL WHERE clauses.
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class SearchFilters(BaseModel):
    """Declarative search filter parameters."""

    model_config = ConfigDict(extra="forbid")

    extensions: list[str] | None = Field(
        default=None,
        description="List of file extensions to include (e.g. ['.py', '.js']).",
    )
    language: str | None = Field(
        default=None, description="Exact language match (e.g. 'Python')."
    )
    max_size: int | None = Field(
        default=None, description="Maximum file size in bytes."
    )
    path_includes: str | None = Field(
        default=None, description="Substring that must appear in the path."
    )
    path_excludes: str | None = Field(
        default=None, description="Substring that must NOT appear in the path."
    )
    symbol_type: str | None = Field(
        default=None, description="AST symbol kind (e.g. 'function', 'class')."
    )

    def to_sql_where(self) -> tuple[str, tuple[Any, ...]]:
        """Generate a safe SQLite WHERE clause and parameter tuple.

        Returns:
            A tuple ``(where_clause, params)``. If no filters are active,
            returns ``("1=1", ())``.
        """
        clauses = []
        params = []

        if self.extensions:
            # e.g. extension IN (?, ?)
            placeholders = ", ".join("?" for _ in self.extensions)
            clauses.append(f"extension IN ({placeholders})")
            params.extend(self.extensions)

        if self.language:
            clauses.append("language = ?")
            params.append(self.language)

        if self.max_size is not None:
            clauses.append("size <= ?")
            params.append(self.max_size)

        if self.path_includes:
            clauses.append("absolute_path LIKE ?")
            params.append(f"%{self.path_includes}%")

        if self.path_excludes:
            clauses.append("absolute_path NOT LIKE ?")
            params.append(f"%{self.path_excludes}%")

        if self.symbol_type:
            clauses.append("id IN (SELECT file_id FROM symbols WHERE kind = ?)")
            params.append(self.symbol_type)

        if not clauses:
            return "1=1", ()

        return " AND ".join(clauses), tuple(params)
