"""
Progress — UI progress bars for long-running operations.
"""
from rich.progress import Progress, SpinnerColumn, TextColumn


def create_spinner(text: str) -> Progress:
    """Create a simple spinner progress bar."""
    return Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        transient=True,
    )
