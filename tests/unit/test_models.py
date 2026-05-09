"""
Unit tests for models.
"""
from datetime import datetime

from models.file_record import FileRecord


def test_file_record_creation(sample_file_record):
    assert sample_file_record.name == "test.py"
    assert sample_file_record.size == 1024
    assert sample_file_record.is_text is True

def test_file_record_is_text():
    record = FileRecord(
        id=None, name="test.bin", extension=".bin", absolute_path="/test.bin",
        size=100, hash="xxx", mime_type="application/octet-stream",
        created_at=datetime.now(), modified_at=datetime.now(),
        last_indexed_at=datetime.now(), owner="", permissions="", language=None
    )
    assert record.is_text is False
