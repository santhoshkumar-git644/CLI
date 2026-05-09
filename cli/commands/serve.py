"""
CLI command to start the DevSearch REST API.
"""
from __future__ import annotations

import typer
import uvicorn
from rich.console import Console

from core.config.loader import ConfigLoader

app = typer.Typer(help="Start the DevSearch REST API server.")
console = Console()

@app.callback(invoke_without_command=True)
def serve(
    host: str = typer.Option("127.0.0.1", "--host", "-h", help="Bind socket to this host."),
    port: int = typer.Option(None, "--port", "-p", help="Bind socket to this port. Overrides config.")
) -> None:
    """Start the Uvicorn server hosting the FastAPI application."""
    config = ConfigLoader.load()

    bind_port = port or config.api_port

    console.print(f"[bold green]Starting DevSearch API on http://{host}:{bind_port}[/bold green]")
    if config.api_key:
        console.print("[dim]API Key protection is ENABLED.[/dim]")

    # Run uvicorn
    # Important: reload=False for production CLI. We pass the module path as string.
    uvicorn.run(
        "api.main:app",
        host=host,
        port=bind_port,
        log_level=config.log_level.lower()
    )
