import typer

from ..orchestration.zone import ZoneCLIOrchestrator


def main(
    zone_path: str = typer.Argument(
        ...,
        file_okay=False,
        dir_okay=True,
        exists=True,
        help=(
            "Relative path of the target zone. "
            "Use `relic zone list` to check available zones, or set new zones in pyproject.toml"
        ),
    )
) -> None:

    ZoneCLIOrchestrator.show_zone(zone_path)


if __name__ == "__main__":
    typer.run(main)
