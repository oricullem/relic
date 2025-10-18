from pathlib import Path

from relic.config import get_config


def test_patch_config_and_chdir(set_test_env: Path) -> None:

    config = get_config()

    assert config.root == set_test_env


def test_if_toml_is_read(simple_repo_with_toml: Path) -> None:

    config = get_config()
    zone = config.zones[0]

    assert zone.zone_site.as_posix() == "src"
    assert config.default_station_name == ".model_records"
