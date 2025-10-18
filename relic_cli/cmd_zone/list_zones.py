import typer

from ..orchestration.zone import ZoneCLIOrchestrator


def main() -> None:

    ZoneCLIOrchestrator.list_zones()


if __name__ == "__main__":
    typer.run(main)
