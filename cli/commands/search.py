"""
Search Command — CLI command to execute searches.
"""
import os
from typing import Annotated

import typer

from cli.ui.console import console
from cli.ui.formatters import format_search_result
from core.config.loader import ConfigLoader
from core.search.filters import SearchFilters
from services.search_service import SearchService
from storage.database import Database
from storage.file_repository import FileRepository
from storage.search_repository import SearchRepository

app = typer.Typer(help="Search the DevSearch index.")


@app.callback(invoke_without_command=True)
def search(
    query: Annotated[str, typer.Argument(help="Search query")],
    query_type: Annotated[str, typer.Option("--type", "-t", help="Search type: content, filename, regex, phrase")] = "content",
    ext: Annotated[list[str], typer.Option("--ext", "-e", help="Filter by extension (e.g. .py)")] = [],
    symbol_type: Annotated[str, typer.Option("--symbol-type", "-s", help="Filter by AST symbol kind (e.g., function, class)")] = None,
    limit: Annotated[int, typer.Option("--limit", "-l", help="Max results")] = 50,
):
    """Execute a search."""
    config = ConfigLoader.load()

    db = Database(config.effective_index_path)
    file_repo = FileRepository(db)
    search_repo = SearchRepository(db)

    semantic_retriever = None
    if config.ai_provider != 'none':
        try:
            from core.semantic.embedder import Embedder
            from core.semantic.providers import LocalProvider, OllamaProvider
            from core.semantic.retriever import SemanticRetriever
            from core.semantic.vector_store import ChromaVectorStore

            chroma_dir = str(config.effective_index_path.parent / "chroma")
            vector_store = ChromaVectorStore(persist_directory=chroma_dir)

            if config.ai_provider == 'local':
                provider = LocalProvider(config.embedding_model)
            elif config.ai_provider == 'ollama':
                provider = OllamaProvider(embed_model=config.embedding_model)
            else:
                raise ValueError(f"Provider {config.ai_provider} not implemented")

            embedder = Embedder(provider)
            semantic_retriever = SemanticRetriever(vector_store, embedder)
        except Exception as e:
            console.print(f"[bold yellow]Warning: Semantic features disabled ({e})[/bold yellow]")

    service = SearchService(
        file_repo=file_repo,
        search_repo=search_repo,
        config=config,
        semantic_retriever=semantic_retriever,
    )

    filters = None
    if ext or symbol_type:
        filters = SearchFilters(extensions=ext or None, symbol_type=symbol_type)

    results = service.execute_search(
        query=query,
        query_type=query_type,
        filters=filters,
        limit=limit,
    )

    if not results:
        console.print("[yellow]No results found.[/yellow]")
        return

    base_dir = os.getcwd()
    for result in results:
        console.print(format_search_result(result, base_dir))

    console.print(f"\n[dim]Found {len(results)} results.[/dim]")
