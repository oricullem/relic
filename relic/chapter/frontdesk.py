from pathlib import Path, PurePath

from relic.config import get_config
from relic.core_types import RelicMetadata
from relic.error_types import RelicError
from relic.zone import ZoneWarden


class ZoneCoordinator:

    def __init__(self, file_site: PurePath):
        self.file_site = file_site
        self._guess_and_set_zone_site()

    def _guess_and_set_zone_site(self) -> None:
        zones = get_config().zones
        site_zone_mapping = {zone.zone_site: zone for zone in zones}
        self.site_zone_mapping = site_zone_mapping
        best_zone_site = self._find_best_match_by_parts(site_zone_mapping.keys())
        self._zone_site = best_zone_site

    def _find_best_match_by_parts(self, zone_sites) -> PurePath | None:
        parts = self.file_site.parts

        for i in range(len(parts), 0, -1):
            prefix = Path(*parts[:i])
            if prefix in zone_sites:
                return prefix
        return None

    @property
    def zone_site(self) -> PurePath:
        if self._zone_site is None:
            raise RelicError("Fail to get zone_site")
        return self.zone_site

    def _guess_station_site(self) -> Path | None:
        return self.site_zone_mapping[self.zone_site].station_name

    @property
    def warden(self):
        if self._warden is None:
            self._warden = ZoneWarden(self.site_zone_mapping[self.zone_site])
        return self._warden

    def register(self, construct_name, version, notes) -> RelicMetadata:
        return self.warden.register(self.file_site, construct_name, version, notes)
