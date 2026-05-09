"""
Unit tests for FileScanner.
"""
from core.indexer.scanner import FileScanner


def test_scan_file(tmp_path):
    test_file = tmp_path / "hello.py"
    test_file.write_text('print("hello")')

    scanner = FileScanner()
    record = scanner.scan_file(test_file)

    assert record is not None
    assert record.name == "hello.py"
    assert record.extension == ".py"
    assert record.size > 0
    assert record.language == "Python"
    assert record.mime_type.startswith("text/")
