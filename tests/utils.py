from collections.abc import Generator
from contextlib import contextmanager

from relic.config import init_from_toml
from relic.config._config import _clear_global_config, init_from_default


@contextmanager
def temporary_config_toml() -> Generator[None, None, None]:

    init_from_toml()
    try:
        yield
    finally:
        _clear_global_config()


@contextmanager
def temporary_config_default() -> Generator[None, None, None]:

    init_from_default()
    try:
        yield
    finally:
        _clear_global_config()
