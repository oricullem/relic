from typing import Any

from relic.config import get_config
from relic.config._defaults import RelicDefaults
from tests.utils import temporary_config_custom, temporary_config_default


def test_can_set_env_anytime(nested_repo_with_toml: dict[str, Any]) -> None:

    original_station_name = get_config().default_station_name

    assert original_station_name != RelicDefaults().default_station

    with temporary_config_default():
        assert get_config().default_station_name == RelicDefaults().default_station

    assert get_config().default_station_name == original_station_name


def test_customized_config(nested_repo_with_toml: dict[str, Any]) -> None:

    original_station_name = get_config().default_station_name

    assert original_station_name != RelicDefaults().default_station

    with temporary_config_custom({"default_station": "temp_station"}):
        assert get_config().default_station_name == "temp_station"

    assert get_config().default_station_name == original_station_name
