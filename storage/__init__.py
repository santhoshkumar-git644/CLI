"""
Storage layer — the ONLY code that touches SQLite connections directly.

All other layers must interact with the database through the repository
classes defined here. Direct SQLite imports are forbidden outside this
package.
"""

from storage.database import Database
from storage.file_repository import FileRepository
from storage.search_repository import SearchRepository
from storage.symbol_repository import SymbolRepository

__all__ = ["Database", "FileRepository", "SearchRepository", "SymbolRepository"]
