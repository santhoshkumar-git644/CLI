"""
Main CLI App — composes all Typer command groups.
"""
import typer

from cli.commands import ask, config_cmd, index, search, serve, watch, explain

# The main Typer application
app = typer.Typer(
    name="devsearch",
    help="DevSearch AI - A local-first developer productivity tool.",
    no_args_is_help=True,
)

# Add sub-commands
app.add_typer(index.app, name="index")
app.add_typer(config_cmd.app, name="config")
app.add_typer(serve.app, name="serve")
app.add_typer(watch.app, name="watch")

# Add the search and ask commands directly to the root
app.command(name="search")(search.search)
app.command(name="ask")(ask.ask)
app.command(name="explain")(explain.explain)


