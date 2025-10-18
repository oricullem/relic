from collections.abc import Iterable
from pathlib import Path, PurePath

from relic.config import get_config
from relic.core_types import RelicMetadata
from relic.error_types import RegistrationError, RelicError
from relic.zone import ZoneWarden


class FrontDesk:

    @staticmethod
    def register(
        file_site: PurePath, construct_name: str, version: str, notes: str
    ) -> RelicMetadata:

        warden = ZoneCoordinator(file_site).warden
        metadata = warden.register(file_site, construct_name, version, notes)

        return metadata


class ZoneCoordinator:

    def __init__(self, file_site: PurePath):

        self.file_site = file_site
        self._guess_and_set_zone_site()

    def _guess_and_set_zone_site(self) -> None:
        zones = get_config().zones
        site_zone_mapping = {zone.zone_site: zone for zone in zones}
        self.site_zone_mapping = site_zone_mapping
        best_zone_site = self._find_best_match_by_parts(self.file_site, site_zone_mapping.keys())
        if best_zone_site is None:
            raise RegistrationError(
                self.file_site,
                f"can't get zone for file ‵{self.file_site.as_posix()}`",
                "maybe it's not covered by any zone?",
            )
        self._zone_site = best_zone_site

    def _find_best_match_by_parts(
        self, file_site: PurePath, zone_sites: Iterable[PurePath]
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

    def _guess_station_site(self) -> PurePath | None:
        return self.site_zone_mapping[self.zone_site].station_name

    @property
    def warden(self) -> ZoneWarden:
        if not hasattr(self, "_warden"):
            self._warden = ZoneWarden.from_zone(self.site_zone_mapping[self.zone_site])
        return self._warden

    def register(self, construct_name: str, version: str, notes: str) -> RelicMetadata:
        return self.warden.register(self.file_site, construct_name, version, notes)
