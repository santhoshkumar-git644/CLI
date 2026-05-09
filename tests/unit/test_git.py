from core.git.git_service import GitService


def test_git_service_not_repo(tmp_path):
    service = GitService(tmp_path)
    analytics = service.get_analytics()
    assert analytics.is_git_repo is False

def test_git_service_mocked(tmp_path, monkeypatch):
    service = GitService(tmp_path)

    # Mock to pretend it's a git repo
    service._is_git = True

    def fake_run(args):
        if "rev-parse" in args:
            return "main"
        if "rev-list" in args:
            return "42"
        if "shortlog" in args:
            return "    10\tAlice\n     5\tBob"
        if "--format=%ct" in args:
            return "1600000000"
        if "--format=%h|%an|%cr|%s" in args:
            return "abc1234|Alice|2 days ago|Fix bug"
        if "--name-only" in args:
            return "main.py\nmain.py\nutils.py"
        return ""

    service._run_git = fake_run

    stats = service.get_analytics()
    assert stats.is_git_repo is True
    assert stats.branch == "main"
    assert stats.commit_count == 42
    assert stats.author_count == 2
    assert stats.top_authors[0]["name"] == "Alice"
    assert stats.top_authors[0]["commits"] == 10
    assert stats.recent_commits[0]["hash"] == "abc1234"
    assert stats.most_modified_files[0]["file"] == "main.py"
    assert stats.most_modified_files[0]["modifications"] == 2
