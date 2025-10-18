from pathlib import Path

import pytest

from relic.config._zone_mapper import ZoneDraft, ZoneMapper
from relic.error_types import RelicPathError


def test_duplicate_zone_sites_raise(tmp_path: Path) -> None:
    station_name = ".local_constructs"

    drafts = [
        ZoneDraft("src/a", 1, station_name),
        ZoneDraft("src/a/.", 1, station_name),  # resolves to same as draft1
    ]

    for draft in drafts:
        (tmp_path / draft.zone_site).mkdir(parents=True, exist_ok=True)

    with pytest.raises(RelicPathError) as excinfo:
        _ = ZoneMapper(drafts, tmp_path)

    assert "Duplicate resolved path" in str(excinfo.value)


def test_resolve_excluded_subpaths(tmp_path: Path) -> None:
    station_name = ".local_constructs"

    drafts = [
        ZoneDraft("src", -1, station_name),
        ZoneDraft("src/models", -1, station_name),
        ZoneDraft("src/utils", -1, station_name),
        ZoneDraft("tests", -1, station_name),
    ]

    for draft in drafts:
        (tmp_path / draft.zone_site).mkdir(parents=True)

    mapper = ZoneMapper(drafts, tmp_path)
    zones = list(mapper.map())

    zmap = {z.zone_site: z for z in zones}
    assert zmap[Path("src")].excluded_subpaths == frozenset(
        [Path("models"), Path("utils"), Path(station_name)]
    )
    assert zmap[Path("src/models")].excluded_subpaths == frozenset([Path(station_name)])
    assert zmap[Path("tests")].excluded_subpaths == frozenset([Path(station_name)])
