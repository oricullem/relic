from collections.abc import Generator
from contextlib import contextmanager
from typing import Any

from relic.config import (
    RelicConfig,
    _init_with_relic_config,
    get_config,
    init_from_default,
    init_from_toml,
)


@contextmanager
def temporary_config_toml() -> Generator[None, None, None]:

    original_config = get_config()
    init_from_toml()

    try:
        yield
    finally:
        _init_with_relic_config(original_config)


@contextmanager
def temporary_config_default() -> Generator[None, None, None]:

    original_config = get_config()
    init_from_default()

    try:
        yield
    finally:
        _init_with_relic_config(original_config)


@contextmanager
def temporary_config_custom(d: dict[str, Any]) -> Generator[None, None, None]:

    original_config = get_config()
    _init_with_relic_config(RelicConfig(d))

    try:
        yield
    finally:
        _init_with_relic_config(original_config)
