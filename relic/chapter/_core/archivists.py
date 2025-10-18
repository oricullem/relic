from collections.abc import Iterable, Iterator

from relic.core_types import Relic, RelicMetadata, Zone
from relic.zone import ZoneWarden, build_warden_from_config


class TraceArchivist:
    def __init__(self, zones: Iterable[Zone]):
        self.zones = zones
        self.wardens: dict[Zone, ZoneWarden] = {
            zone: build_warden_from_config(zone) for zone in zones
        }

    def get_construct_names(self, zone: str | None = None) -> dict[Zone, Iterable[str]]:
        if zone:
            return {zone: self.wardens[zone].get_construct_names()}
        return {z: w.get_construct_names() for z, w in self.wardens.items()}

    def get_records(
        self, construct_name: str, zone: Zone | None = None
    ) -> dict[Zone, Iterable[Relic] | None]:
        """
        Return the construct of a specific name if it exists.
        """

        if zone is not None:
            return {zone: self.wardens[zone].get_records(construct_name)}

        return {zone: warden.get_records(construct_name) for zone, warden in self.wardens.items()}

    def iter_all_records(self) -> Iterator[tuple[Zone, str, RelicMetadata]]:
        for zone, warden in self.wardens.items():
            for construct_name, relic_metadata in warden.iter_all_records():
                yield (zone, construct_name, relic_metadata)

    def archive(self):
        pass
