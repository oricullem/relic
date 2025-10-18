# relic/cli/orchestration/zone.py

from pathlib import Path, PurePath

from rich.table import Table

from relic.chapter.frontdesk import FrontDesk
from relic.config import get_config
from relic.zone import ZoneWarden

from .printer import CliPrinter
from .utils import cli_entry, init_relic


class ZoneCLIOrchestrator:

    @staticmethod
    @cli_entry(init=True)
    def run_register(file_path: PurePath, construct_name: str, version: str, notes: str) -> None:
        cwd = Path.cwd()
        config = get_config()
        file_site = (cwd / file_path).relative_to(config.root)
        metadata = FrontDesk.register(file_site, construct_name, version, notes)

    @staticmethod
    @cli_entry(init=True)
    def run_update(target_commit_hash: str | None = None) -> None:

        config = get_config()
        wardens = [ZoneWarden.from_zone(zone) for zone in config.zones]

        for warden in wardens:
            warden.update(target_commit_hash)

    @staticmethod
    def list_zones() -> None:
        init_relic(dry=True)
        config = get_config()

        table = Table(title="Zones")
        table.add_column("zone site", justify="left")
        table.add_column("station name")
        table.add_column("depth")
        table.add_column("#constructs")

        for zone in config.zones:
            construct_names = ZoneWarden.from_zone(zone).get_construct_names()
            table.add_row(
                zone.zone_site.as_posix(),
                zone.station_name.as_posix(),
                str(zone.depth),
                str(len(list(construct_names))),
            )

        printer = CliPrinter()
        printer.console.print(table)

    @staticmethod
    def show_zone(relative_path: str) -> None:
        init_relic(dry=True)
        config = get_config()

        printer = CliPrinter()

        abs_path = (Path.cwd() / relative_path).resolve()

        for zone in config.zones:

            if abs_path == (config.root / zone.zone_site).resolve():

                warden = ZoneWarden.from_zone(zone)

                table = Table(title=f"Zone: {zone.zone_site}")
                table.add_column("construct name", justify="left")
                table.add_column("#records")
                table.add_column("latest version")
                table.add_column("latest site")

                for construct_name in warden.get_construct_names():
                    records = warden.iter_records(construct_name)
                    latest_metadata = warden.get_latest_record(construct_name)
                    table.add_row(
                        construct_name,
                        str(len(list(records))),
                        latest_metadata.relic.relic_version,
                        latest_metadata.relic.latest_site,
                    )

                printer.console.print(table)

    @staticmethod
    def run_status() -> None:
        pass
