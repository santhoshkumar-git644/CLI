"""
CLI Command: devsearch ask
"""
import json
import logging
import sys

import typer
from rich.console import Console
from rich.table import Table

from core.config.loader import ConfigLoader
from core.semantic.providers import LocalProvider, OllamaProvider
from core.semantic.qa import AnswerService
from core.semantic.retriever import SemanticRetriever
from core.semantic.vector_store import ChromaVectorStore

log = logging.getLogger(__name__)
console = Console()
app = typer.Typer(help="Ask questions about your codebase using RAG.")


def _build_answer_service() -> AnswerService:
    config = ConfigLoader.load()

    # 1. Setup Vector Store
    vector_store = ChromaVectorStore(
        persist_directory=str(config.effective_index_path.parent / "chroma")
    )

    # 2. Setup Provider
    provider_name = config.ai_provider.lower()
    if provider_name == "ollama":
        provider = OllamaProvider()
        embedder = provider
    elif provider_name == "local":
        provider = LocalProvider(config.embedding_model)
        embedder = provider
    else:
        # Fallback or disabled
        console.print(f"[red]Error: AI provider '{provider_name}' is not supported for Q&A.[/red]")
        sys.exit(1)

    # 3. Setup Retriever
    retriever = SemanticRetriever(vector_store, embedder)

    # 4. Setup Service
    return AnswerService(retriever, provider, config)


@app.callback(invoke_without_command=True)
def ask(
    question: str = typer.Argument(..., help="The question to ask about your codebase."),
    as_json: bool = typer.Option(False, "--json", help="Output result as JSON"),
) -> None:
    """Answer a question directly, grounded in the indexed codebase."""
    try:
        service = _build_answer_service()
    except Exception as e:
        console.print(f"[red]Failed to initialize AnswerService: {e}[/red]")
        raise typer.Exit(1)

    try:
        answer = service.ask(question)
    except NotImplementedError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"[red]Failed to execute ask: {e}[/red]")
        raise typer.Exit(1)

    if as_json:
        console.print(json.dumps(answer.to_dict(), indent=2))
        return

    if not answer.grounded:
        console.print("[yellow]Nothing found in the indexed codebase to answer this question.[/yellow]")
        return

    # Print answer
    console.print("\n[bold]Answer:[/bold]")
    console.print(answer.text)
    console.print()

    # Print sources table
    table = Table(title="Sources", show_header=True, header_style="bold magenta")
    table.add_column("Relevance", justify="right", style="cyan", no_wrap=True)
    table.add_column("Path", style="green")
    table.add_column("Kind", style="blue")
    table.add_column("Name", style="yellow")

    for src in sorted(answer.sources, key=lambda s: s.relevance, reverse=True):
        table.add_row(
            f"{src.relevance:.2f}",
            src.path,
            src.kind,
            src.name or "-",
        )

    console.print(table)
