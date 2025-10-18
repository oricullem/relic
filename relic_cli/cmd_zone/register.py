import os
from pathlib import Path
from typing import Any

import typer
import yaml

from relic.config import get_config
from relic.zone import ZoneWarden

from .._utils.auto_completion import make_prompt


def find_best_match_by_parts(input_path: Path, candidate_subdirs: set[Path]) -> Path | None:
    parts = input_path.parts
    for i in range(len(parts), 0, -1):
        prefix = Path(*parts[:i])
        if prefix in candidate_subdirs:
            return prefix
    return None


def maybe_get_file_path(positionals: list[str]) -> str | None:
    """
    Fail to get file path, when numbers of
    """
    if len(positionals) == 0 or len(positionals) > 1:
        return
    return positionals[0]


def guess_abs_station_dir(file_path: str) -> Path | None:
    cwd = os.getcwd()
    config = get_config()
    abs_path = Path(cwd) / file_path
    dir_draft_map = {config.root_dir / draft.zone_site: draft for draft in config.zone_drafts}
    best_zone_dir = find_best_match_by_parts(abs_path, dir_draft_map.keys())
    if not best_zone_dir:
        return
    station_name = dir_draft_map[best_zone_dir].station_name
    return best_zone_dir / station_name


def prompt_constructs(ctx: typer.Context, args: Any, incomplete_word: str) -> list[str]:

    file_path: str | None = maybe_get_file_path(ctx.args)
    if not file_path:
        return make_prompt("`Invalid numbers of positional arguments. Accept only one file path.`")

    abs_station_dir = guess_abs_station_dir(file_path)
    if abs_station_dir is None:
        # may display only incomplete_word == ""
        return make_prompt("`Not in any zone.`")

    yaml_file_names = [name for name in abs_station_dir.glob("*.yaml")]
    if not yaml_file_names:
        # may display only incomplete_word == ""
        return make_prompt("`No existed construct in zone.`")

    construct_names = [
        os.path.splitext(path.relative_to(abs_station_dir))[0] for path in yaml_file_names
    ]
    return construct_names


def prompt_versions(ctx: typer.Context, args: Any, incomplete_word: str) -> list[str]:
    file_path: str | None = maybe_get_file_path(ctx.args)
    if not file_path:
        return make_prompt("`Invalid numbers of positional arguments. Accept only one file path.`")

    construct_name: str = ctx.params.get("construct_name", None)
    if construct_name is None:
        return make_prompt('`Pass argument "--construct" first to find latest version.`')

    abs_station_dir = guess_abs_station_dir(file_path)
    construct_dir = abs_station_dir / (construct_name + ".yaml")

    try:
        construct_dict = yaml.safe_load(construct_dir.read_text())
    except FileNotFoundError:
        return make_prompt(f"`There is no construct with name {construct_name} in the zone.`")

    latest_version = construct_dict["records"][-1]["relic_version"]

    return make_prompt(f"`latest_version: {latest_version}`")


def main(
    file_path: str = typer.Argument(..., file_okay=True, dir_okay=False, exists=True),
    construct_name: str = typer.Option(..., "--construct", "-c", autocompletion=prompt_constructs),
    version: str = typer.Option(..., "--version", "-v", autocompletion=prompt_versions),
    notes: str = typer.Option(None, "--message", "-m"),
) -> None:

    ZoneWarden()


if __name__ == "__main__":
    typer.run(main)
