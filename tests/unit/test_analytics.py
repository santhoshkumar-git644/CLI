from core.analytics.reporter import AnalyticsReporter


class DummyDB:
    def __init__(self, rows):
        self.rows = rows

    def execute(self, query, params=None):
        self._current_query = query
        return self

    def fetchall(self):
        if "GROUP BY language" in self._current_query:
            return [{"language": "python", "c": 10}, {"language": "javascript", "c": 5}]
        if "ORDER BY size DESC" in self._current_query:
            return [{"absolute_path": "big.py", "size": 1000}]
        return []

    def fetchone(self):
        if "ORDER BY created_at ASC" in self._current_query:
            return {"absolute_path": "old.py", "created_at": "2020-01-01T00:00:00"}
        if "ORDER BY created_at DESC" in self._current_query:
            return {"absolute_path": "new.py", "created_at": "2025-01-01T00:00:00"}
        if "MATCH" in self._current_query:
            return {"c": 5}
        if "FROM symbols WHERE docstring" in self._current_query:
            return {"c": 50}
        if "FROM symbols" in self._current_query:
            return {"c": 100}
        return None

class DummyFileRepo:
    def __init__(self):
        self._db = DummyDB([])

    def get_stats(self):
        from datetime import datetime

        from models.index_stats import IndexStats
        return IndexStats(total_files=15, total_size_bytes=15000, last_indexed_at=datetime.now())

class DummySymbolRepo:
    def __init__(self):
        self._db = DummyDB([])

def test_analytics_reporter(tmp_path):
    reporter = AnalyticsReporter(DummyFileRepo(), DummySymbolRepo(), tmp_path)

    # Need to avoid subprocess calls to real git if tmp_path isn't a repo
    # But git_service safely returns is_git_repo=False
    report = reporter.generate_report()

    assert report.total_files == 15
    assert report.total_size_bytes == 15000
    assert report.average_file_size == 1000
    assert report.language_breakdown["python"] == 10
    assert report.largest_files[0]["path"] == "big.py"
    assert report.oldest_file["path"] == "old.py"
    assert report.todo_count == 5

    # health = 100 - min(5, 30) = 95
    # docs_points = int(50/100 * 10) = 5
    # total = 95 + 5 = 100
    assert report.health_score == 100
