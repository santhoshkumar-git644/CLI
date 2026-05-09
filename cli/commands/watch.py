"""
CLI command to start the FileWatcher.
"""
from __future__ import annotations

import time
from pathlib import Path

import typer
from rich.console import Console

from api.dependencies import get_context
from core.watcher.file_watcher import FileWatcher

app = typer.Typer(help="Start the file watcher to auto-index changes.")
console = Console()

@app.callback(invoke_without_command=True)
def watch(
    directories: list[Path] = typer.Argument(
        None,
        help="Directories to watch. Defaults to config directories.",
        exists=True,
        file_okay=False,
        dir_okay=True,
        resolve_path=True,
    ),
) -> None:
    """Run the file watcher in the foreground."""
    ctx = get_context()

    dirs_to_watch = directories or ctx.config.default_directories

    if not dirs_to_watch:
        console.print("[bold red]No directories provided to watch.[/bold red]")
        raise typer.Exit(1)

    watcher = FileWatcher(ctx.index_service, ctx.config)

    console.print("[bold green]Starting Watchdog...[/bold green]")
    try:
        watcher.watch(dirs_to_watch)
        console.print("[dim]Press Ctrl+C to stop.[/dim]")
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        console.print("\n[yellow]Stopping watcher...[/yellow]")
        watcher.stop()
        console.print("[bold green]Stopped.[/bold green]")
