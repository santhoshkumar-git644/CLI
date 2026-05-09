"""
Console — shared Rich console instance.
"""
import sys

from rich.console import Console

# Force UTF-8 encoding on Windows to avoid UnicodeEncodeError (cp1252)
if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Global console instance used by the CLI for rich output
console = Console()
