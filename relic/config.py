import tomllib
from functools import lru_cache
from pathlib import Path
from typing import Any

from .core_types import Zone
from .git import get_git_root

DEFAULT_CONFIG = {"default_unit_subdir": ".local_units", "zones": [], "default_depth": -1}


class _RelicConfig:
    """Don't init this manually. Use `get_config()`."""

    def __init__(self, root: Path | None = None):
        if root is None:
            root = get_git_root()
        self.root = root
        self._raw = self._load_pyproject()

    def _load_pyproject(self) -> dict[str, Any]:
        path = self.root / "pyproject.toml"
        pyproject_data = tomllib.loads(path.read_text(encoding="utf-8"))

        tool_section = pyproject_data.get("tool", {})
        if isinstance(tool_section, dict):
            relic_section = tool_section.get("relic", {})
            if isinstance(relic_section, dict):
                return relic_section

        return {}

    def _get_config_value(self, key: str) -> Any:
        return self._raw.get(key, DEFAULT_CONFIG.get(key))

    @property
    def zones(self) -> list[Zone]:
        dirs = self._get_config_value("zones")
        if not isinstance(dirs, list):
            raise ValueError("[config] `zones` must be a list, " f"but got: {type(dirs).__name__}")

        converted = []
        for item in dirs:
            if isinstance(item, dict):
                converted.append(Zone.from_dict(item))
            elif isinstance(item, str):
                zone = Zone(item, self._get_config_value("default_depth"))
                converted.append(zone)

        return converted

    @property
    def default_unit_subdir(self) -> str:
        result = self._get_config_value("default_unit_subdir")
        if not isinstance(result, str):
            raise ValueError(
                "[config] `default_unit_subdir` must be a string, "
                f"but got: {type(result).__name__}"
            )
        return result

    @property
    def default_depth(self) -> int:
        return int(self._get_config_value("default_depth"))


@lru_cache
def get_config(root: Path | None = None) -> _RelicConfig:
    return _RelicConfig(root)


def get_default_unit_subdir(root: Path | None = None) -> str:
    return get_config(root).default_unit_subdir


def get_zone_dirs(root: Path | None = None) -> list[Path]:
    return [zone.zone_dir for zone in get_config(root).zones]
