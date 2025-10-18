from ..common_options import CommonOptions


def main(dry: bool = CommonOptions.dry) -> None:

    from ..orchestration.zone import ZoneCLIOrchestrator

    ZoneCLIOrchestrator.run_update(dry=dry)
