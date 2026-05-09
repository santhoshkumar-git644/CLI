"""
Pytest configuration and shared fixtures.
"""
from datetime import datetime
from pathlib import Path

import pytest

from core.config.schema import DevSearchConfig
from models.file_record import FileRecord
from storage.database import Database


@pytest.fixture
def temp_db_path(tmp_path: Path) -> Path:
    """Provide a temporary database file path."""
    return tmp_path / "test_index.db"


@pytest.fixture
def db(temp_db_path: Path) -> Database:
    """Provide a fresh Database instance."""
    database = Database(temp_db_path)
    yield database
    database.close()


@pytest.fixture
def test_config(temp_db_path: Path) -> DevSearchConfig:
    """Provide a test configuration."""
    return DevSearchConfig(index_storage_location=temp_db_path)


@pytest.fixture
def sample_file_record() -> FileRecord:
    """Provide a sample FileRecord for testing."""
    return FileRecord(
        id=None,
        name="test.py",
        extension=".py",
        absolute_path="/dummy/path/test.py",
        size=1024,
        hash="abcd1234efgh5678",
        mime_type="text/x-python",
        language="Python",
        owner="testuser",
        permissions="644",
        created_at=datetime(2023, 1, 1, 12, 0, 0),
        modified_at=datetime(2023, 1, 1, 12, 0, 0),
        last_indexed_at=datetime(2023, 1, 1, 12, 5, 0),
    )
