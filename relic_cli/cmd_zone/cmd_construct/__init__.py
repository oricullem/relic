from pathlib import PurePath

import typer

from ... import help_texts as help_texts
from ...orchestration.zone import ZoneCLIOrchestrator

app = typer.Typer(
    help=(
        "Manage constructs. "
        "If neither subcommand nor construct name is given, "
        "the records of the zone that contains current working directory will be listed."
    )
)


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context, construct_name: str = typer.Argument(None)) -> None:

    if ctx.invoked_subcommand is None:
        ZoneCLIOrchestrator.list_construct_records(PurePath("."), construct_name)


# app.command(name="delete", help=help_texts.CONSTRUCT_DELETE)(delete)
