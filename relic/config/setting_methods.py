from collections.abc import Callable
from typing import Any

from ._build import RelicConfig, TomlResolver

_global_config: RelicConfig | None = None
_config_listeners: list[Callable[[], None]] = []


def _set_global_config(config: RelicConfig) -> None:

    global _global_config
    if _global_config is not None:
        raise RuntimeError("Global config already set.")

    _global_config = config
    for listener in _config_listeners:
        listener()


def _add_config_listener(fn: Callable[[], None]) -> None:
    _config_listeners.append(fn)


def get_config() -> RelicConfig:
    if _global_config is None:
        raise RuntimeError(
            "Global config not initialized. "
            "Please call `init_from_toml()` or `init_from_default()` in `relic.config` first."
        )
    return _global_config


def _clear_global_config() -> None:
    global _global_config
    _global_config = None


def init_from_toml(overwrites: dict[str, Any] | None = None) -> None:
    _clear_global_config()
    _set_global_config(TomlResolver().resolve(overwrites))


def init_from_default() -> None:
    _clear_global_config()
    _set_global_config(RelicConfig())


def _init_with_relic_config(config: RelicConfig) -> None:
    _clear_global_config()
    _set_global_config(config)
