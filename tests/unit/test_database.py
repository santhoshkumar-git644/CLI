"""
Unit tests for Database.
"""
def test_database_initialization(db):
    # Should create tables
    cursor = db.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]

    assert "files" in tables
    assert "fts_content" in tables
    assert "schema_version" in tables

def test_database_transaction(db):
    with db.transaction():
        db.execute("CREATE TABLE test_tab (id INTEGER)")
        db.execute("INSERT INTO test_tab VALUES (1)")

    row = db.execute("SELECT * FROM test_tab").fetchone()
    assert row[0] == 1
