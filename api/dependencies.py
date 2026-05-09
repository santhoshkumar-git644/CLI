"""
FastAPI Dependencies for injecting services.
"""
from __future__ import annotations

from pathlib import Path

from core.analytics.reporter import AnalyticsReporter
from core.config.loader import ConfigLoader
from core.plugins.plugin_manager import PluginManager
from services.index_service import IndexService
from services.search_service import SearchService
from storage.database import Database
from storage.file_repository import FileRepository
from storage.search_repository import SearchRepository
from storage.symbol_repository import SymbolRepository


class AppContext:
    """Holds shared application state."""

    def __init__(self):
        self.config = ConfigLoader.load()
        self.db = Database(self.config.effective_index_path)
        self.file_repo = FileRepository(self.db)
        self.search_repo = SearchRepository(self.db)
        self.symbol_repo = SymbolRepository(self.db)

        # Load Plugins
        self.plugin_manager = PluginManager(self.config.plugin_directory, self.config.enabled_plugins)
        self.plugin_manager.discover_and_load()

        # Semantic/parsing setup
        # For a full implementation, you'd instantiate providers based on config
        self.index_service = IndexService(
            file_repo=self.file_repo,
            search_repo=self.search_repo,
            config=self.config,
            symbol_repo=self.symbol_repo,
        )

        self.search_service = SearchService(
            file_repo=self.file_repo,
            search_repo=self.search_repo,
            config=self.config
        )

        # We need a root directory for analytics, defaulting to the config's first dir or cwd
        self.repo_root = self.config.default_directories[0] if self.config.default_directories else Path.cwd()
        self.analytics_reporter = AnalyticsReporter(self.file_repo, self.symbol_repo, self.repo_root)

_app_context = AppContext()

def get_context() -> AppContext:
    """Dependency injection provider for AppContext."""
    return _app_context
