import os
from pathlib import Path
from typing import Any

import typer
import yaml

from ..common_options import CommonOptions
from ..utils.auto_completion import make_prompt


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
        return None
    return positionals[0]


def guess_abs_station_dir(file_path: str) -> Path | None:

    from relic.config import get_config, init_from_toml

    init_from_toml()

    abs_path = Path.cwd() / file_path
    config = get_config()
    dir_draft_map = {config.root / zone.zone_site: zone for zone in config.zones}
    best_zone_dir = find_best_match_by_parts(abs_path, set(dir_draft_map.keys()))
    if not best_zone_dir:
        return None
    station_name = dir_draft_map[best_zone_dir].station_name

    return best_zone_dir / station_name


def prompt_constructs(ctx: typer.Context, args: Any, incomplete_word: str) -> list[str]:

    import time

    start = time.time()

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

    print(f"[DEBUG] prompt_constructs takes {time.time() - start:.2f}s")

    return construct_names


def prompt_versions(ctx: typer.Context, args: Any, incomplete_word: str) -> list[str]:
    file_path: str | None = maybe_get_file_path(ctx.args)
    if not file_path:
        return make_prompt("`Invalid numbers of positional arguments. Accept only one file path.`")

    construct_name: str = ctx.params.get("construct_name", None)
    if construct_name is None:
        return make_prompt('`Pass argument "--construct" first to find latest version.`')

    abs_station_dir = guess_abs_station_dir(file_path)
    if abs_station_dir is None:
        return []
    construct_dir = abs_station_dir / (construct_name + ".yaml")

    try:
        construct_dict = yaml.safe_load(construct_dir.read_text())
    except FileNotFoundError:
        return make_prompt(f"`There is no construct with name {construct_name} in the zone.`")

    latest_version = construct_dict["records"][-1]["relic_version"]

    return make_prompt(f"`latest_version: {latest_version}`")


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
        file_path=file_path,
        construct_name=construct_name,
        version=version,
        notes=notes,
        dry=dry,
        verbose=verbose,
    )


if __name__ == "__main__":
    typer.run(main)
