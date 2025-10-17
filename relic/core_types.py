from collections.abc import KeysView
from dataclasses import InitVar, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, NoReturn, Self, TypedDict


@dataclass
class Record:
    timestamp: str
    registered_name: str
    registered_commit: str
    registered_file_hash: str
    latest_name: str
    latest_available_commit: str
    arch_version: str | None = None
    notes: str | None = None

    def __setattr__(self, name: str, value: Any) -> None:
        if name in self.__annotations__ and name in self.__dict__:
            raise AttributeError(f"{name} is read-only after init")
        object.__setattr__(self, name, value)

    def update(self, latest_name: str, latest_available_commit: str) -> None:
        object.__setattr__(self, "latest_name", latest_name)
        object.__setattr__(self, "latest_available_commit", latest_available_commit)

    def to_dict(self) -> dict[str, str | None]:
        ordered_keys = [
            "arch_version",
            "notes",
            "timestamp",
            "registered_name",
            "registered_commit",
            "registered_file_hash",
            "latest_name",
            "latest_available_commit",
        ]
        return dict((k, getattr(self, k)) for k in ordered_keys)

    @classmethod
    def from_dict(cls: type[Self], d: dict[str, str]) -> Self:
        return cls(
            timestamp=d["timestamp"],
            registered_name=d["registered_name"],
            registered_commit=d["registered_commit"],
            registered_file_hash=d["registered_file_hash"],
            latest_name=d["latest_name"],
            latest_available_commit=d["latest_available_commit"],
            arch_version=d["arch_version"],
            notes=d["notes"],
        )


@dataclass
class RecordMetadata:
    record: Record
    zone_dir: Path
    unit_name: str
    record_index: int
    extra: dict[str, Any] = field(default_factory=dict)

    def __getattr__(self, name: str) -> NoReturn:
        raise AttributeError(
            f"{name!r} not found: only dataclass fields are accessible via dot notation."
        )

    def __setattr__(self, name: str, value: Any) -> None:
        if name in self.__annotations__ and name in self.__dict__:
            raise AttributeError(f"{name} is read-only after init")
        elif name in self.__annotations__:
            super().__setattr__(name, value)
        else:
            raise AttributeError(
                f"{name!r} is not a dataclass field; use dict-style assignment for metadata."
            )

    def __or__(self, other: dict[str, Any]) -> Self:
        if not isinstance(other, dict):
            return NotImplemented
        copy_ = type(self)(
            **{k: getattr(self, k) for k in self.__annotations__},
        )
        for k, v in other.items():
            copy_[k] = v

        return copy_

    def __contains__(self, key: str) -> bool:
        return key in self.extra

    def __getitem__(self, key: str) -> Any:
        if key in self.extra:
            return self.extra[key]
        raise KeyError(f"{key!r} not found in RecordMetadata.extra")

    def __setitem__(self, key: str, value: Any) -> None:
        if key in self.__annotations__:
            raise KeyError(
                f"{key!r} is a protected field and cannot be overwritten via dict-style assignment."
            )
        self.extra[key] = value

    def keys(self) -> KeysView[str]:
        return self.extra.keys()

    def update(self, latest_name: str, latest_available_commit: str) -> None:
        """
        Update the record's latest name and commit hash.
        Use this when a newer version of the same module is detected.
        """
        self.record.update(latest_name, latest_available_commit)


@dataclass
class TrackedUnit:
    records: list[Record]

    def to_dict(self) -> dict[str, Any]:
        return {"records": [record.to_dict() for record in self.records]}


@dataclass
class Zone:
    zone_dir_input: InitVar[str | Path]
    zone_dir: Path = field(init=False)
    depth: int

    def __post_init__(self, zone_dir_input: str | Path) -> None:
        self.zone_dir = Path(zone_dir_input)

    @classmethod
    def from_dict(cls: type[Self], d: dict[str, str]) -> Self:
        return cls(zone_dir_input=d["name"], depth=int(d["depth"]))


@dataclass
class ZoneContext:
    """
    Storing info for a zone. Usually reference the same Record dataclasses
    in the two structure. Comparisons or modifications on records can be processed on the
    metadata_index data structure, and the results can be written with the units attribute.
    """

    units: dict[str, TrackedUnit]  # yaml_file_name -> loaded_yaml
    zone_dir: Path
    metadata_index: dict[str, RecordMetadata] = field(init=False)  # file_hash -> metadata

    def __post_init__(self) -> None:
        self.metadata_index = {
            record.registered_file_hash: RecordMetadata(
                record=record, zone_dir=self.zone_dir, unit_name=unit_name, record_index=idx
            )
            for unit_name, tracked_module in self.units.items()
            for idx, record in enumerate(tracked_module.records)
        }


class ZoneAudit(TypedDict):
    """
    Summary of diff results for a zone.

    - `registerables`: Files that need to be newly registered.
    - `updatables`: Records that exist but require updates due to changes.
    """

    registerables: list[Path]
    updatables: list[RecordMetadata]


class CheckStatus(Enum):
    PENDING = "pending"
    UNTRACKED = "untracked"
    RENAMED = "renamed"
    RENAMED_DIRTY = "renamed, dirty"
    RENAMED_REGISTERED = "renamed, registered"
    REGISTERED = "registered"
    UNREGISTERED = "unregistered"
    DIRTY = "dirty"
    UNKNOWN = "unknown"


@dataclass
class FileCheckResult:
    zone_units: dict[str, TrackedUnit] = field(repr=False)
    zone_dir: Path
    path: str
    check_status: CheckStatus
    registerable: bool | None = None
    file_hash: str | None = field(default=None, repr=False)

    def __str__(self) -> str:
        return (
            f"FCR<reg?: {self.registerable}, "
            f"status: {self.check_status.value}, "
            f"zone: {self.zone_dir.as_posix()}, "
            f"name: {self.path}>"
        )

    def update(
        self, check_status: CheckStatus, registerable: bool, file_hash: str | None = None
    ) -> None:
        self.check_status = check_status
        self.registerable = registerable
        if file_hash:
            self.file_hash = file_hash
