from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path, PurePath
from typing import overload

from relic.config import get_config
from relic.core_types import RelicMetadata, Zone
from relic.error_types import PathError, RelicError
from relic.zone import ActionRequired, Trace, ZoneWarden


class FrontDesk:

    @staticmethod
    def register(
        file_site: PurePath, construct_name: str, version: str, notes: str
    ) -> RelicMetadata:

        warden = ZoneCoordinator(file_site).warden
        metadata = warden.register(file_site, construct_name, version, notes)

        return metadata

    @staticmethod
    def check_zone_statuses(zones: list[Zone]) -> dict[ActionRequired, list[Trace]]:

        wardens = [ZoneWarden.from_zone(zone) for zone in zones]

        assessed_traces = defaultdict(list)
        for warden in wardens:
            trace_lists = warden.check_status()

            for action_required, metadata_list in trace_lists.items():
                assessed_traces[action_required].extend(metadata_list)

        return assessed_traces

    @overload
    @staticmethod
    def get_construct_records(
        site: PurePath, construct_name: str
    ) -> Iterable[RelicMetadata] | None: ...
    @overload
    @staticmethod
    def get_construct_records(
        site: PurePath, construct_name: None
    ) -> dict[str, Iterable[RelicMetadata] | None]: ...
    @staticmethod
    def get_construct_records(
        site: PurePath, construct_name: str | None = None
    ) -> dict[str, Iterable[RelicMetadata] | None] | Iterable[RelicMetadata] | None:

        warden = ZoneCoordinator(site).warden

        if construct_name is not None:
            return warden.iter_records(construct_name)

        return {name: warden.iter_records(name) for name in warden.get_construct_names()}


class ZoneCoordinator:

    def __init__(self, file_site: PurePath):

        self.file_site = file_site
        self._guess_and_set_zone_site()

    def _guess_and_set_zone_site(self) -> None:
        zones = get_config().zones
        self.site_zone_mapping = {zone.zone_site: zone for zone in zones}
        best_zone_site = self._find_best_match_by_parts(
            self.file_site, self.site_zone_mapping.keys()
        )
        if best_zone_site is None:
            raise PathError(
                self.file_site,
                f"can't get zone for file ‵{self.file_site.as_posix()}`",
                "maybe it's not covered by any zone?",
            )
        self._zone_site = best_zone_site

    @staticmethod
    def _find_best_match_by_parts(
        file_site: PurePath, zone_sites: Iterable[PurePath]
    ) -> PurePath | None:
        parts = file_site.parts

        for i in range(len(parts), 0, -1):
            prefix = Path(*parts[:i])

            if prefix in zone_sites:
                return prefix
        return None

    @property
    def zone_site(self) -> PurePath:
        if self._zone_site is None:
            raise RelicError("Fail to get zone_site")
        return self._zone_site

    @property
    def warden(self) -> ZoneWarden:
        if not hasattr(self, "_warden"):
            self._warden = ZoneWarden.from_zone(self.site_zone_mapping[self.zone_site])
        return self._warden
