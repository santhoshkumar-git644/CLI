# Architecture

DevSearch AI uses a local-first architecture built around SQLite FTS5.

## Core Components
- **Storage Layer**: Direct SQLite connections. Uses WAL mode for concurrency.
- **Repositories**: `FileRepository` (metadata) and `SearchRepository` (FTS content).
- **Indexer**: Scans file system, computes hashes, checks ignore rules.
- **Search Engine**: Combines FTS5 BM25 scoring with metadata filtering.
- **Services**: Orchestrates operations for the CLI.
- **CLI**: Typer-based interface.
