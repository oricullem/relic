import pytest

from relic.config import RelicConfig
from relic.error_types import ParsingError


def test_config_catch_invalid_enums() -> None:

    settings = {"record_backend": "123", "mode": "123"}
    config = RelicConfig(settings)

    with pytest.raises(ParsingError):
        _ = config.record_backend

    with pytest.raises(ParsingError):
        _ = config.mode
