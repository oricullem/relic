import tomllib
from collections.abc import Iterator
from enum import Enum
from pathlib import Path
from typing import Any, TypeVar

from relic._git import get_git_root
from relic.core_types import ExecutionMode, RecordBackend, Zone

from ..error_types import ParsingError, RelicError
from ._defaults import RelicDefaults
from ._zone_mapper import ZoneDraft, ZoneMapper

E = TypeVar("E", bound=Enum)


def find_repo_root() -> Path | None:
    cur = Path.cwd()
    for parent in [cur] + list(cur.parents):
        if (parent / "pyproject.toml").exists():
            return parent
    # Can't find pyproject.toml
    return None


def option_value_to_enum(settings: RelicDefaults, config_option: str, enum_class: type[E]) -> E:

    value = settings.__getattribute__(config_option)

    try:
        enum_instance = enum_class(value)
    except ValueError as e:
        type_values = [enum_type.value for enum_type in enum_class]
        raise ParsingError(
            f"option `{value}` for {config_option} in config is not appropriate",
            f"expecting one of {type_values}",
        ) from e

    return enum_instance


class RelicConfig:

    def __init__(self, raw: dict[str, Any] | None = None):

        self._settings = RelicDefaults(**raw) if raw is not None else RelicDefaults()

        root = find_repo_root()
        if root is None:
            root = get_git_root()
        self.root = root.resolve()

        self._zones = list(self._get_zones())

    def _get_zones(self) -> Iterator[Zone]:
        dirs = self._settings.zones
        if not isinstance(dirs, list):
            raise ValueError("[config] `zones` must be a list, " f"but got: {type(dirs).__name__}")

        converted = []
        for item in dirs:
            if isinstance(item, dict):
                converted.append(ZoneDraft.from_dict(item))
            elif isinstance(item, str):
                zone = ZoneDraft(item, self._settings.default_depth, self._settings.default_station)
                converted.append(zone)

        return ZoneMapper(converted, self.root).get_zones()

    @property
    def zones(self) -> list[Zone]:
        return self._zones

    @property
    def default_station_name(self) -> str:
        result = self._settings.default_station
        if not isinstance(result, str):
            raise ValueError(
                "[config] `default_station` must be a string, " f"but got: {type(result).__name__}"
            )
        return result

    @property
    def default_depth(self) -> int:
        return self._settings.default_depth

    @property
    def debug(self) -> bool:
        return self._settings.debug

    @property
    def mode(self) -> ExecutionMode:
        return option_value_to_enum(self._settings, "mode", ExecutionMode)

    @property
    def record_backend(self) -> RecordBackend:
        return option_value_to_enum(self._settings, "record_backend", RecordBackend)


class TomlResolver:
    """Don't init this manually. Use `get_config()`."""

    def __init__(self) -> None:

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

    def resolve(self, overwrites: dict[str, Any] | None = None) -> RelicConfig:
        if overwrites is None:
            overwrites = {}
        return RelicConfig(self._raw | overwrites)
