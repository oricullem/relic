from pathlib import PurePath
from typing import Any

import typer

from relic.error_types import PathError

from ..common_options import CommonOptions
from ..utils import make_prompt, relative_path_to_site


def maybe_get_relative_path(positionals: list[str]) -> str | None:
    """
    Fail to get file path, when numbers of
    """
    if len(positionals) == 0 or len(positionals) > 1:
        return None
    return positionals[0]


def prompt_constructs(ctx: typer.Context, args: Any, incomplete_word: str) -> list[str]:

    relative_path: str | None = maybe_get_relative_path(ctx.args)
    if not relative_path:
        return make_prompt("`Invalid numbers of positional arguments. Accept only one file path.`")

    from relic.chapter.frontdesk import ZoneCoordinator
    from relic.config import init_from_toml

    init_from_toml()

    try:
        warden = ZoneCoordinator(relative_path_to_site(relative_path)).warden
    except PathError as e:
        return make_prompt(f"`{e.reason}`")

    construct_names = list(warden.get_construct_names())

    if not construct_names:
        return make_prompt("`No existed construct in zone.`")
    return construct_names


def prompt_versions(ctx: typer.Context, args: Any, incomplete_word: str) -> list[str]:
    relative_path: str | None = maybe_get_relative_path(ctx.args)
    if not relative_path:
        return make_prompt("`Invalid numbers of positional arguments. Accept only one file path.`")

    construct_name: str = ctx.params.get("construct_name", None)
    if construct_name is None:
        return make_prompt('`Pass argument "--construct" first to find latest version.`')

    from relic.chapter.frontdesk import ZoneCoordinator
    from relic.config import init_from_toml

    init_from_toml()

    try:
        warden = ZoneCoordinator(relative_path_to_site(relative_path)).warden
    except PathError as e:
        return make_prompt(f"`{e.reason}`")

    latest_record = warden.get_latest_record(construct_name)
    if latest_record is None:
        return make_prompt(f"`There is no construct with name {construct_name} in the zone.`")

    return make_prompt(f"`latest_version: {latest_record.relic.relic_version}`")


def main(
    file_path: str = typer.Argument(
        ...,
        file_okay=True,
        dir_okay=False,
        exists=True,
        help="The path to the file to be registered. Must be an existing file.",
    ),
    construct_name: str = typer.Option(
        ...,
        "--construct",
        "-c",
        autocompletion=prompt_constructs,
        help="The construct to which this relic belongs. Must be pre-defined.",
    ),
    version: str = typer.Option(
        ...,
        "--version",
        "-v",
        autocompletion=prompt_versions,
        help="Version identifier for this relic (e.g., 'v1', 'exp_20240601'). "
        "No format restriction, but consistent naming is recommended.",
    ),
    notes: str = typer.Option(
        None, "--message", "-m", help="Optional notes or remarks for this registration."
    ),
    dry: bool = CommonOptions.dry,
    verbose: bool = CommonOptions.verbose,
) -> None:

    from ..orchestration.zone import ZoneCLIOrchestrator

    ZoneCLIOrchestrator.run_register(
        file_path=PurePath(file_path),
        construct_name=construct_name,
        version=version,
        notes=notes,
        dry=dry,
        verbose=verbose,
    )


if __name__ == "__main__":
    typer.run(main)
