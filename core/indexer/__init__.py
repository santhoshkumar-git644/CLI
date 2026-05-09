"""
File Indexer — scans directories, detects changes, and maintains the index.

Public interface:
    IgnoreRules        — gitignore-style ignore patterns
    FileScanner        — compute file metadata and SHA-256 hashes
    IncrementalUpdater — detect changed/deleted files without full rescans
"""
from core.indexer.ignore import IgnoreRules
from core.indexer.incremental import IncrementalUpdater
from core.indexer.scanner import FileScanner

__all__ = ["FileScanner", "IgnoreRules", "IncrementalUpdater"]
