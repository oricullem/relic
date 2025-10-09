import typer

from ..common_options import CommonOptions
from ..orchestration.zone import ZoneCLIOrchestrator


def main(verbose: bool = CommonOptions.verbose) -> None:

    ZoneCLIOrchestrator.check_zone_statuses(verbose=verbose)


if __name__ == "__main__":
    typer.run(main)
