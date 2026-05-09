"""
Unit tests for IgnoreRules.
"""
from pathlib import Path

from core.indexer.ignore import IgnoreRules


def test_default_ignores():
    rules = IgnoreRules()
    assert rules.should_ignore_dir(Path("node_modules")) is True
    assert rules.should_ignore_dir(Path(".git")) is True
    assert rules.should_ignore_dir(Path("src")) is False

    assert rules.should_ignore_file(Path("test.pyc")) is True
    assert rules.should_ignore_file(Path("test.py")) is False

def test_custom_ignores():
    rules = IgnoreRules(extra_patterns=["*.tmp", "secret_dir"])
    assert rules.should_ignore_file(Path("file.tmp")) is True
    assert rules.should_ignore_dir(Path("secret_dir")) is True
    assert rules.should_ignore_file(Path("file.txt")) is False
