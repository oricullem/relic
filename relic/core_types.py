from collections.abc import Iterable
from dataclasses import InitVar, dataclass, field, replace
from pathlib import PurePath
from typing import Self


@dataclass(frozen=True)
class Relic:
    timestamp: str
    registered_site: str
    registered_commit: str
    registered_relic_fingerprint: str
    latest_site: str
    latest_available_commit: str
    relic_version: str | None = None
    notes: str | None = None

    def to_dict(self) -> dict[str, str | None]:
        ordered_keys = [
            "relic_version",
            "notes",
            "timestamp",
            "registered_site",
            "registered_commit",
            "registered_relic_fingerprint",
            "latest_site",
            "latest_available_commit",
        ]
        return dict((k, getattr(self, k)) for k in ordered_keys)

    @classmethod
    def from_dict(cls: type[Self], d: dict[str, str]) -> Self:
        return cls(
            timestamp=d["timestamp"],
            registered_site=d["registered_site"],
            registered_commit=d["registered_commit"],
            registered_relic_fingerprint=d["registered_relic_fingerprint"],
            latest_site=d["latest_site"],
            latest_available_commit=d["latest_available_commit"],
            relic_version=d["relic_version"],
            notes=d["notes"],
        )


@dataclass(frozen=True)
class RelicMetadata:
    relic: Relic
    zone_site: PurePath
    construct_name: str
    record_index: int

    def update(self, latest_site: str, latest_available_commit: str) -> Self:
        """
        Update the record's latest_site and fingerprint.
        Use this when a newer version of the same relicType is detected.
        """
        new_relic = replace(
            self.relic, latest_site=latest_site, latest_available_commit=latest_available_commit
        )
        return replace(self, relic=new_relic)


@dataclass(frozen=True)
class Zone:
    zone_site: PurePath
    depth: int
    station_name: PurePath
    excluded_subpaths_input: InitVar[Iterable[PurePath]]
    excluded_subpaths: frozenset[PurePath] = field(init=False)

    def __post_init__(self, excluded_subpaths_input: Iterable[PurePath]) -> None:
        unique_subpaths = set(excluded_subpaths_input)
        object.__setattr__(
            self, "excluded_subpaths", frozenset(unique_subpaths | {self.station_name})
        )
