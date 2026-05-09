"""
Index Command — CLI command to build the index.
"""
from pathlib import Path
from typing import Annotated

import typer

from cli.ui.console import console
from cli.ui.progress import create_spinner
from core.config.loader import ConfigLoader
from services.index_service import IndexService
from storage.database import Database
from storage.file_repository import FileRepository
from storage.search_repository import SearchRepository

app = typer.Typer(help="Manage the DevSearch index.")


@app.command("build")
def build_index(
    directory: Annotated[
        Path,
        typer.Argument(
            help="Directory to index",
            exists=True,
            file_okay=False,
            dir_okay=True,
            resolve_path=True,
        ),
    ] = Path("."),
):
    """Scan a directory and add its files to the index."""
    config = ConfigLoader.load()

    db = Database(config.effective_index_path)
    file_repo = FileRepository(db)
    search_repo = SearchRepository(db)

    # Initialize semantic components if enabled
    symbol_repo = None
    vector_store = None
    embedder = None
    code_parser = None
    chunker = None

    if config.ai_provider != 'none':
        try:
            from core.parser.code_parser import TreeSitterParser
            from core.semantic.chunker import Chunker
            from core.semantic.embedder import Embedder
            from core.semantic.providers import LocalProvider, OllamaProvider
            from core.semantic.vector_store import ChromaVectorStore
            from storage.symbol_repository import SymbolRepository

            symbol_repo = SymbolRepository(db)

            # Persist vector store in the same directory as the SQLite DB
            chroma_dir = str(config.effective_index_path.parent / "chroma")
            vector_store = ChromaVectorStore(persist_directory=chroma_dir)

            if config.ai_provider == 'local':
                provider = LocalProvider(config.embedding_model)
            elif config.ai_provider == 'ollama':
                provider = OllamaProvider(embed_model=config.embedding_model)
            else:
                raise ValueError(f"Provider {config.ai_provider} not implemented")

            embedder = Embedder(provider)
            code_parser = TreeSitterParser()
            chunker = Chunker()

        except Exception as e:
            console.print(f"[bold yellow]Warning: Semantic features disabled ({e})[/bold yellow]")

    service = IndexService(
        file_repo=file_repo,
        search_repo=search_repo,
        config=config,
        symbol_repo=symbol_repo,
        vector_store=vector_store,
        embedder=embedder,
        code_parser=code_parser,
        chunker=chunker,
    )

    console.print(f"[bold green]Indexing {directory}...[/bold green]")

    # We use a spinner to show progress
    with create_spinner("Scanning files...") as progress:
        task = progress.add_task("scanning")

        def update_progress(msg: str):
            progress.update(task, description=msg)

        count = service.build_index(directory, progress_callback=update_progress)

    console.print(f"[bold green]Successfully indexed {count} new/updated files.[/bold green]")


@app.command("stats")
def show_stats():
    """Show statistics about the current index."""
    from cli.ui.formatters import format_stats_table

    config = ConfigLoader.load()
    db = Database(config.effective_index_path)
    file_repo = FileRepository(db)

    stats = file_repo.get_stats()

    # get_stats returns a namedtuple or dataclass, we need it as a dict for our formatter
    if hasattr(stats, "__dict__"):
        stats_dict = stats.__dict__
    else:
        # Fallback if it's a namedtuple
        stats_dict = stats._asdict()

    console.print(format_stats_table(stats_dict))
