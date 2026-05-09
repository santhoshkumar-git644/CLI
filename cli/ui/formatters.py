"""
Formatters — formats search results and stats for terminal display.
"""
from __future__ import annotations

import os

from rich.markup import escape
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from models.search_result import SearchResult


def format_search_result(result: SearchResult, base_dir: str | None = None) -> Panel:
    """Format a single search result as a Rich Panel."""
    # Try to make the path relative to the current directory or base_dir
    display_path = result.file.absolute_path
    if base_dir:
        try:
            display_path = os.path.relpath(display_path, base_dir)
        except ValueError:
            pass

    title = Text(display_path, style="cyan bold")

    # Add score
    score_text = Text(f" (score: {result.score:.2f})", style="magenta")
    title.append(score_text)

    content = Text()
    if result.snippet:
        # FTS5 returns matches wrapped in \x01 and \x02.
        # Escape the rest of the text so raw brackets don't break markup.
        safe_snippet = escape(result.snippet)
        snippet = safe_snippet.replace("\x01", "[black on yellow]").replace("\x02", "[/]")
        content.append_text(Text.from_markup(snippet))
    else:
        content.append(f"Size: {result.file.size} bytes | ", style="dim")
        content.append(f"Type: {result.file.mime_type}", style="dim")

    return Panel(content, title=title, border_style="blue")


def format_stats_table(stats: dict) -> Table:
    """Format index statistics as a Rich Table."""
    table = Table(title="Index Statistics")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Total Files", str(stats.get("total_files", 0)))
    size_mb = stats.get("total_size_bytes", 0) / (1024 * 1024)
    table.add_row("Total Size", f"{size_mb:.2f} MB")
    if stats.get("last_indexed_at"):
        table.add_row("Last Indexed", str(stats["last_indexed_at"]))

    return table
