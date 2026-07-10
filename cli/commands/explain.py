"""
CLI Command: devsearch explain
"""
import logging
import os
import sys

import typer
from rich.console import Console

from core.config.loader import ConfigLoader
from core.semantic.providers import OllamaProvider

log = logging.getLogger(__name__)
console = Console()
app = typer.Typer(help="Explain a file or code snippet using the local LLM.")

@app.callback(invoke_without_command=True)
def explain(
    filepath: str = typer.Argument(..., help="The path to the file you want to explain."),
) -> None:
    """Read a file and use the local LLM to explain its purpose and functionality."""
    config = ConfigLoader.load()
    
    if config.ai_provider.lower() != "ollama":
        console.print("[red]Error: The 'explain' command currently requires the 'ollama' AI provider to be configured.[/red]")
        console.print("Run `devsearch config set ai_provider ollama` to enable it.")
        raise typer.Exit(1)
        
    if not os.path.isfile(filepath):
        console.print(f"[red]Error: File '{filepath}' does not exist or is not a regular file.[/red]")
        raise typer.Exit(1)
        
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception as e:
        console.print(f"[red]Failed to read file '{filepath}': {e}[/red]")
        raise typer.Exit(1)
        
    prompt = f"""You are an expert developer. Explain the following code file concisely.
What is its main purpose? What are the key functions/classes?

File Content:
```
{content}
```
"""

    console.print(f"[bold cyan]Asking local LLM to explain {filepath}...[/bold cyan]")
    try:
        provider = OllamaProvider(generate_model=config.generate_model if hasattr(config, 'generate_model') else "llama3")
        response = provider.generate(prompt)
    except Exception as e:
        console.print(f"[red]Failed to generate explanation: {e}[/red]")
        raise typer.Exit(1)
        
    console.print("\n[bold]Explanation:[/bold]")
    console.print(response)
    console.print()
