"""
Integration tests for CLI commands using Typer's CliRunner.
"""
from typer.testing import CliRunner

from cli.app import app

runner = CliRunner()

def test_cli_help():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "DevSearch AI" in result.stdout
    assert "index" in result.stdout
    assert "search" in result.stdout
