from pathlib import Path, PurePath

from relic.chapter.frontdesk import ZoneCoordinator


def test_zone_coordinator_found_right_zone(simple_repo_with_toml: Path) -> None:
    file_site = PurePath("src/model/model1.pt")
    assert ZoneCoordinator(file_site).zone_site.as_posix() == "src"
