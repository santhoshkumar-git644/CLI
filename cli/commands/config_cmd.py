"""
Config Command — CLI command to manage configuration.
"""
import typer

from cli.ui.console import console
from core.config.loader import ConfigLoader
from core.config.schema import DevSearchConfig

app = typer.Typer(help="Manage DevSearch configuration.")


@app.command("init")
def init_config():
    """Create a default configuration file."""
    if ConfigLoader.DEFAULT_CONFIG_PATH.exists():
        console.print(f"[yellow]Config file already exists at {ConfigLoader.DEFAULT_CONFIG_PATH}[/yellow]")
        return

    config = DevSearchConfig()
    ConfigLoader.save(config)
    console.print(f"[bold green]Default config created at {ConfigLoader.DEFAULT_CONFIG_PATH}[/bold green]")


@app.command("show")
def show_config():
    """Display the current configuration."""
    config = ConfigLoader.load()
    console.print(config.to_display_dict())
