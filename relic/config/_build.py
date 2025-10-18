import tomllib
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from relic._git import get_git_root
from relic.core_types import Zone

from ..error_types import RelicError
from ._defaults import DEFAULT_CONFIG
from ._zone_mapper import ZoneDraft, ZoneMapper


def find_repo_root() -> Path | None:
    cur = Path.cwd()
    for parent in [cur] + list(cur.parents):
        if (parent / "pyproject.toml").exists():
            return parent
    # Can't find pyproject.toml
    return None


class RelicConfig:

    def __init__(self, raw: dict[str, Any]):
        self._raw = raw

        root = find_repo_root()
        if root is None:
            root = get_git_root()
        self.root = root.resolve()

        self._zones = list(self._get_zones())

    def __getattr__(self, name: str) -> Any | None:
        return self._raw.get(name)

    def _get_zones(self) -> Iterator[Zone]:
        dirs = self._raw.get("zones")
        if not isinstance(dirs, list):
            raise ValueError("[config] `zones` must be a list, " f"but got: {type(dirs).__name__}")

        converted = []
        for item in dirs:
            if isinstance(item, dict):
                converted.append(ZoneDraft.from_dict(item))
            elif isinstance(item, str):
                zone = ZoneDraft(
                    item, self._raw.get("default_depth"), self._raw.get("default_station")
                )
                converted.append(zone)

        return ZoneMapper(converted, self.root).map()

    @property
    def zones(self) -> list[Zone]:
        return self._zones

    @property
    def default_station_name(self) -> str:
        result = self._raw.get("default_station")
        if not isinstance(result, str):
            raise ValueError(
                "[config] `default_station` must be a string, " f"but got: {type(result).__name__}"
            )
        return result

    @property
    def default_depth(self) -> int:
        return int(self._raw.get("default_depth"))


class TomlResolver:
    """Don't init this manually. Use `get_config()`."""

    def __init__(self):

        root = find_repo_root()
        if root is None:
            root = get_git_root()
        self.root = root.resolve()

        self._raw = self._load_pyproject()

        if root is None:
            raise RelicError("Can't load toml config.")
        self.root = root

    def _load_pyproject(self) -> dict[str, Any]:
        path = self.root / "pyproject.toml"
        if not path.exists():
            return {}

        pyproject_data = tomllib.loads(path.read_text(encoding="utf-8"))
        tool_section = pyproject_data.get("tool", {})
        if isinstance(tool_section, dict):
            relic_section = tool_section.get("relic", {})
            if isinstance(relic_section, dict):
                return relic_section

        return {}

    def resolve(self) -> RelicConfig:
        return RelicConfig(DEFAULT_CONFIG | self._raw)
