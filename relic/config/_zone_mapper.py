from collections.abc import Iterable, Iterator
from dataclasses import InitVar, dataclass, field
from pathlib import Path, PurePath
from typing import Self

from relic.core_types import Zone
from relic.error_types import RelicPathError
from relic.utils import filter_subpaths_of_target_dir


@dataclass(frozen=True)
class ZoneDraft:
    zone_site_input: InitVar[str | PurePath]
    zone_site: PurePath = field(init=False)
    depth: int
    station_name_input: InitVar[str | PurePath]
    station_name: PurePath = field(init=False)

    def __post_init__(
        self, zone_site_input: str | PurePath, station_name_input: str | PurePath
    ) -> None:
        object.__setattr__(self, "zone_site", PurePath(zone_site_input))
        object.__setattr__(self, "station_name", PurePath(station_name_input))

    @classmethod
    def from_dict(cls: type[Self], d: dict[str, str]) -> Self:
        return cls(
            zone_site_input=d["name"], depth=int(d["depth"]), station_name_input=d["station_name"]
        )


class ZoneMapper:
    def __init__(self, zone_drafts: Iterable[ZoneDraft], root_dir: str | Path):
        self.zone_drafts = list(zone_drafts)

        root_dir_path = Path(root_dir)
        if not root_dir_path.exists():
            raise RelicPathError(root_dir_path, "root_dir doesn't exist.")
        self.root_dir = root_dir_path

        self.excluded_subpaths = self._resolve_excluded_subpaths()

    def map(self) -> Iterator[Zone]:
        for draft in self.zone_drafts:
            yield Zone(
                zone_site=draft.zone_site,
                depth=draft.depth,
                station_name=draft.station_name,
                excluded_subpaths_input=self.excluded_subpaths[draft],
            )

    def _resolve_excluded_subpaths(self) -> dict[ZoneDraft, set[PurePath]]:

        resolved_zone_dirs = []
        for draft in self.zone_drafts:
            zone_site = draft.zone_site
            if not self.is_git_subpath(zone_site):
                raise RelicPathError(
                    zone_site,
                    f"path `{zone_site}` is not a real subpath of " f"git root `{self.root_dir}` .",
                )
            resolved_zone_dirs.append((self.root_dir / zone_site).resolve())

        unique_zone_dirs = set(resolved_zone_dirs)

        seen: dict[Path, PurePath] = {}
        excluded: dict[ZoneDraft, set[PurePath]] = {}
        for draft, resolved_dir in zip(self.zone_drafts, resolved_zone_dirs, strict=False):
            if resolved_dir in seen:
                raise RelicPathError(
                    resolved_dir,
                    f"Duplicate resolved path "
                    f"from both {seen[resolved_dir]} and {draft.zone_site}",
                )

            subpaths = filter_subpaths_of_target_dir(unique_zone_dirs, resolved_dir)
            excluded[draft] = subpaths
            seen[resolved_dir] = draft.zone_site

        return excluded

    def is_git_subpath(self, path: PurePath) -> bool:
        return (self.root_dir / path).exists()
