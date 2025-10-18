from ._build import RelicConfig, TomlResolver
from ._defaults import DEFAULT_CONFIG

_global_config: RelicConfig | None = None


def _set_global_config(config: RelicConfig) -> None:
    global _global_config
    if _global_config is not None:
        raise RuntimeError("Global config already set.")

    _global_config = config


def get_config() -> RelicConfig:
    if _global_config is None:
        raise RuntimeError("Global config not initialized. Call `set_global_config()` first.")
    return _global_config


def _clear_global_config():
    global _global_config
    _global_config = None


def init_from_toml():
    _clear_global_config()
    _set_global_config(TomlResolver().resolve())


def init_from_default():
    _clear_global_config()
    _set_global_config(RelicConfig(DEFAULT_CONFIG))
