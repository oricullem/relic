from collections.abc import Iterator
from pathlib import Path
from typing import Any

from relic.config import get_config
from relic.core_types import Zone


def test_patch_config_and_chdir(patch_config_and_chdir: Path) -> None:

    config = get_config()

    assert config.root == patch_config_and_chdir


def test_if_toml_is_read(simple_nested_repo_with_toml: dict[str, Any]) -> None:

    zones: Iterator[Zone] = simple_nested_repo_with_toml["zones"]
    zone_sites = [zone.zone_site.as_posix() for zone in zones]

    assert zone_sites == ["src"]
    assert simple_nested_repo_with_toml["default_station_name"] == ".model_records"
