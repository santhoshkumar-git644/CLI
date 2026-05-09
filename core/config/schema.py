"""
DevSearchConfig — Pydantic v2 application configuration model.

Validated on load; clear error messages are produced by ConfigLoader
on any validation failure.
"""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class WatchModeConfig(BaseModel):
    """Settings for filesystem watch mode (implemented in Phase 4)."""

    debounce_seconds: float = Field(default=1.0, ge=0.1, le=60.0)
    recursive: bool = True
    extensions_only: list[str] = Field(default_factory=list)


class QAConfig(BaseModel):
    """Settings for Retrieval-Augmented Generation Q&A."""
    min_relevance: float = Field(default=0.35, ge=0.0, le=1.0)


class DevSearchConfig(BaseModel):
    """Main application configuration.

    Loaded from a TOML file and validated by Pydantic. All fields have
    sensible defaults so the tool works out-of-the-box without a config
    file.
    """

    model_config = {"validate_default": True, "extra": "ignore"}

    # --- Storage ---
    index_path: Path = Field(
        default_factory=lambda: Path.home() / ".devsearch" / "index.db",
        description="Path to the SQLite index database.",
    )
    index_storage_location: Path | None = Field(
        default=None,
        description="Overrides index_path when set.",
    )

    # --- Indexing ---
    default_directories: list[Path] = Field(default_factory=list)
    ignored_folders: list[str] = Field(
        default_factory=lambda: [
            '.git', 'node_modules', '__pycache__', '.venv', 'venv', 'env',
            '.tox', 'dist', 'build', '.eggs', '.pytest_cache', '.ruff_cache',
        ]
    )
    ignored_extensions: list[str] = Field(
        default_factory=lambda: [
            '.pyc', '.pyo', '.pyd', '.class', '.o', '.so', '.dll', '.exe',
        ]
    )
    max_file_size_mb: float = Field(default=5.0, ge=0.1, le=500.0)

    # --- AI (Phase 2) ---
    ai_provider: str = 'local'
    embedding_model: str = 'all-MiniLM-L6-v2'

    @field_validator('ai_provider')
    @classmethod
    def validate_provider(cls, v: str) -> str:
        valid = {'local', 'ollama', 'none'}
        unimplemented = {'gemini', 'openai'}
        if v in unimplemented:
            raise ValueError(f"AI provider '{v}' is not implemented in this build (local-only constraint).")
        if v not in valid:
            raise ValueError(f"AI provider '{v}' is invalid. Must be one of: {', '.join(valid)}")
        return v

    # --- CLI ---
    cli_theme: Literal['dark', 'light', 'auto'] = 'auto'
    max_results: int = Field(default=100, ge=1, le=10_000)

    # --- API (Phase 4) ---
    api_port: int = Field(default=8765, ge=1024, le=65535)
    api_key: str | None = None

    # --- Plugins (Phase 4) ---
    plugin_directory: Path = Field(
        default_factory=lambda: Path.home() / ".devsearch" / "plugins"
    )
    enabled_plugins: list[str] = Field(default_factory=list)

    # --- Watch mode (Phase 4) ---
    watch_mode: WatchModeConfig = Field(default_factory=WatchModeConfig)

    # --- QA (Phase 5) ---
    qa: QAConfig = Field(default_factory=QAConfig)

    # --- Logging ---
    log_level: Literal['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'] = 'INFO'
    log_file: Path | None = None

    # ------------------------------------------------------------------
    # Derived properties
    # ------------------------------------------------------------------

    @property
    def effective_index_path(self) -> Path:
        """Return the database path, honouring ``index_storage_location`` if set."""
        return self.index_storage_location or self.index_path

    @property
    def max_file_size_bytes(self) -> int:
        """Return ``max_file_size_mb`` converted to bytes."""
        return int(self.max_file_size_mb * 1024 * 1024)

    def to_display_dict(self) -> dict[str, object]:
        """Return config as a plain dict with sensitive fields masked."""
        d = self.model_dump(mode='json')
        if d.get('api_key'):
            d['api_key'] = '***'
        return d
