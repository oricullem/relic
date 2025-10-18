import typer

from ..orchestration.zone import ZoneCLIOrchestrator


def main(path: str = typer.Argument(..., file_okay=False, dir_okay=True, exists=True)) -> None:

    ZoneCLIOrchestrator.show_zone(path)


if __name__ == "__main__":
    typer.run(main)
