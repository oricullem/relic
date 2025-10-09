from collections.abc import Iterable
from pathlib import Path, PurePath
from typing import cast

from rich.table import Table

from relic.chapter.frontdesk import FrontDesk
from relic.config import get_config
from relic.core_types import Relic, RelicMetadata
from relic.zone import ActionRequired, Trace, ZoneWarden

from ..utils import relative_path_to_site
from .printer import CliPrinter
from .utils import CliEntry


class ZoneCLIOrchestrator:

    @staticmethod
    @CliEntry(printing_effects=True, with_verbose_mode=True)
    def run_register(file_path: PurePath, construct_name: str, version: str, notes: str) -> None:
        file_site = relative_path_to_site(file_path)
        FrontDesk.register(file_site, construct_name, version, notes)

    @staticmethod
    @CliEntry(printing_effects=True, with_verbose_mode=True)
    def run_update(target_commit_hash: str | None = None) -> None:

        config = get_config()
        wardens = [ZoneWarden.from_zone(zone) for zone in config.zones]

        for warden in wardens:
            warden.update(target_commit_hash)

    @staticmethod
    @CliEntry()
    def list_zones() -> None:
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
    @CliEntry()
    def show_zone(relative_path: str) -> None:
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
                    latest_record = warden.get_latest_record(construct_name)
                    table.add_row(
                        construct_name,
                        str(len(list(records))),
                        latest_record.relic.relic_version,
                        latest_record.relic.latest_site,
                    )

                printer.print(table)

    @staticmethod
    @CliEntry(with_verbose_mode=True)
    def check_zone_statuses() -> None:

        assessed_traces = FrontDesk.check_zone_statuses(get_config().zones)

        def print_traces_info(title: str, traces: Iterable[Trace], printer: CliPrinter) -> None:
            if traces:
                printer.print()
                printer.print(title)
                printer.print()
                for trace in traces:
                    printer.print(f"  ({trace.status.value}) {trace.site}")

        printer = CliPrinter()
        print_traces_info("Commit before register:", assessed_traces[ActionRequired.STAGE], printer)
        print_traces_info("Registerable:", assessed_traces[ActionRequired.REGISTER], printer)
        print_traces_info("Updatable:", assessed_traces[ActionRequired.UPDATE], printer)
        printer.print()

    @staticmethod
    @CliEntry()
    def list_construct_records(relative_path: PurePath, construct_name: str | None) -> None:
        """
        The records of the zone that contains the given relative path will be listed.
        """

        def get_construct_table(construct_name: str, records: Iterable[Relic]) -> Table:
            table = Table(title=f"Construct: {construct_name}")
            table.add_column("timestamp", overflow="fold")
            table.add_column("registered site", overflow="fold")
            table.add_column("registered commit", overflow="fold")
            table.add_column("registered fingerprint", overflow="fold")
            table.add_column("latest site", overflow="fold")
            table.add_column("latest commit", overflow="fold")
            table.add_column("version", overflow="fold")
            table.add_column("notes", overflow="fold")

            for record in records:
                table.add_row(
                    record.timestamp,
                    record.registered_site,
                    record.registered_commit,
                    record.registered_relic_fingerprint,
                    record.latest_site,
                    record.latest_available_commit,
                    record.relic_version,
                    record.notes,
                )

            return table

        printer = CliPrinter()
        site = relative_path_to_site(relative_path)
        result = FrontDesk.get_construct_records(site, construct_name)

        if construct_name is not None:
            records = cast(Iterable[RelicMetadata] | None, result)
            if records is not None:
                table = get_construct_table(construct_name, (record.relic for record in records))
                printer.print(table)
            return

        else:
            constructs = cast(dict[str, Iterable[RelicMetadata] | None], result)
            for construct_name, records in constructs.items():
                if records is None:
                    continue

                table = get_construct_table(construct_name, (record.relic for record in records))
                printer.print(table)
