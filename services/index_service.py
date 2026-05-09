"""
IndexService — orchestrates file scanning and repository updates.
"""
from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

from core.documents.doc_indexer import DocumentParser
from core.indexer.ignore import IgnoreRules
from core.indexer.incremental import IncrementalUpdater
from core.indexer.scanner import FileScanner
from core.ocr.ocr_engine import OCREngine

log = logging.getLogger(__name__)


class IndexService:
    """Provides high-level indexing workflows for the CLI."""

    def __init__(
        self,
        file_repo: Any,
        search_repo: Any,
        config: Any,
        symbol_repo: Any = None,
        vector_store: Any = None,
        embedder: Any = None,
        code_parser: Any = None,
        chunker: Any = None,
    ) -> None:
        self._file_repo = file_repo
        self._search_repo = search_repo
        self._config = config
        self._symbol_repo = symbol_repo
        self._vector_store = vector_store
        self._embedder = embedder
        self._code_parser = code_parser
        self._chunker = chunker

        self._scanner = FileScanner()
        self._updater = IncrementalUpdater(file_repo)
        self._ocr_engine = OCREngine()

    def build_index(
        self,
        directory: Path,
        progress_callback: Callable[[str], None] | None = None,
    ) -> int:
        directory = directory.resolve()
        log.info("Starting index build for %s", directory)

        rules = IgnoreRules(
            extra_patterns=self._config.ignored_folders
            + self._config.ignored_extensions
        )
        rules.load_gitignore(directory)

        files_to_index, paths_to_delete = self._updater.get_changes_fast(
            directory, rules
        )

        # 1. Remove deleted files
        for path in paths_to_delete:
            if progress_callback:
                progress_callback(f"Deleting {Path(path).name}")
            self._file_repo.delete_by_path(path)
            if self._vector_store:
                self._vector_store.delete_by_path(path)
            # Symbol deletion is handled by SQLite CASCADE from files table.

        # 2. Index new/modified files
        count = 0
        max_size = self._config.max_file_size_bytes

        for file_path in files_to_index:
            if progress_callback:
                progress_callback(f"Indexing {file_path.name}")

            record = self._scanner.scan_file(file_path, root=directory)
            if not record:
                continue

            # First, clean up old symbols and chunks if modifying existing file
            if self._vector_store:
                self._vector_store.delete_by_path(record.absolute_path)

            # Upsert metadata
            file_id = self._file_repo.upsert(record)

            # Only index content if it's text, a rich document, or image, and under the size limit
            ext = record.extension.lower()
            is_text = record.mime_type.startswith("text/")
            is_doc = ext in (".pdf", ".docx", ".xlsx", ".pptx", ".csv", ".json", ".xml", ".html", ".htm")
            is_img = ext in (".png", ".jpg", ".jpeg", ".tiff")

            if record.size <= max_size and (is_text or is_doc or is_img):
                try:
                    content = ""
                    if is_img:
                        content = self._ocr_engine.extract_text(file_path)
                    elif is_doc and ext not in (".json", ".xml", ".html", ".htm", ".csv"):
                        # Rich docs (binary)
                        content = DocumentParser.extract_text(file_path)
                    elif is_doc:
                        # Plaintext docs but handled by parser
                        content = DocumentParser.extract_text(file_path)
                    else:
                        content = file_path.read_text(encoding="utf-8", errors="ignore")

                    if content:
                        # Exact text search indexing
                        self._search_repo.upsert_content(
                            path=record.absolute_path,
                            name=record.name,
                            content=content,
                        )

                        # Semantic & AST indexing
                        self._process_semantic(file_id, record, content)

                except OSError as exc:
                    log.warning("Failed to read content for %s: %s", file_path, exc)

            count += 1

        log.info("Indexed %d files in %s", count, directory)
        return count

    def _process_semantic(self, file_id: int, record: Any, content: str) -> None:
        """Parse symbols, chunk content, and embed for semantic search."""
        chunks_to_embed = []
        chunk_metadatas = []

        # 1. AST Parsing
        if self._code_parser and record.language:
            symbols = self._code_parser.parse(content, record.language)
            if symbols and self._symbol_repo:
                self._symbol_repo.insert_symbols(file_id, symbols)

                # Treat symbols as semantic chunks
                for idx, sym in enumerate(symbols):
                    chunk_text = f"Definition of {sym['kind']} {sym['name']}\n{sym['docstring']}\n{sym['signature']}"
                    chunks_to_embed.append(chunk_text)
                    chunk_metadatas.append({
                        "file_path": record.absolute_path,
                        "line_start": sym["line_start"],
                        "line_end": sym["line_end"],
                        "kind": sym["kind"],
                        "name": sym["name"],
                    })

        # 2. Standard chunking for remaining content or non-code files
        if self._chunker:
            text_chunks = self._chunker.chunk(content)
            for chunk_text in text_chunks:
                chunks_to_embed.append(chunk_text)
                chunk_metadatas.append({
                    "file_path": record.absolute_path,
                    "kind": "text_chunk"
                })

        # 3. Vector Embedding
        if chunks_to_embed and self._embedder and self._vector_store:
            embeddings = self._embedder.embed_batch(chunks_to_embed)
            ids = [f"{record.hash}_chunk_{i}" for i in range(len(chunks_to_embed))]
            self._vector_store.add_chunks(chunks_to_embed, embeddings, chunk_metadatas, ids)

    def get_stats(self) -> Any:
        return self._file_repo.get_stats()
