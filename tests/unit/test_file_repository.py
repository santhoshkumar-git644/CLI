"""
Unit tests for FileRepository.
"""
from storage.file_repository import FileRepository


def test_file_repository_crud(db, sample_file_record):
    repo = FileRepository(db)

    # Create
    row_id = repo.upsert(sample_file_record)
    assert row_id > 0

    # Read
    fetched = repo.get_by_path(sample_file_record.absolute_path)
    assert fetched is not None
    assert fetched.name == "test.py"
    assert fetched.size == 1024

    # Update (Upsert with same path)
    import dataclasses
    sample_file_record = dataclasses.replace(sample_file_record, size=2048)
    repo.upsert(sample_file_record)
    fetched2 = repo.get_by_path(sample_file_record.absolute_path)
    assert fetched2.size == 2048

    # Delete
    deleted = repo.delete_by_path(sample_file_record.absolute_path)
    assert deleted is True
    assert repo.get_by_path(sample_file_record.absolute_path) is None
