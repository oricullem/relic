import os
from abc import ABC, abstractmethod
from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path, PurePath
from typing import Self

import yaml

from relic.config import get_config
from relic.core_types import Relic, RelicMetadata, Zone
from relic.error_types import AccessorError

from .examiners import RelicExaminer
from .zone_types import Construct, RecordOrdering


@dataclass
class RelicCatalog:
    """
    Storing info for a zone. Usually reference the same Relic dataclasses
    in the two structure. A spcific record can be found via metadata_index
    and the fingerprint of the relic.
    """

    constructs: defaultdict[str, Construct]  # yaml_file_name -> loaded_yaml
    zone_site: PurePath
    metadata_index: dict[str, RelicMetadata] = field(init=False)  # file_hash -> metadata

    def __post_init__(self) -> None:
        self.metadata_index = {
            relic.registered_relic_fingerprint: RelicMetadata(
                relic=relic,
                zone_site=self.zone_site,
                construct_name=construct_name,
                record_index=idx,
            )
            for construct_name, construct in self.constructs.items()
            for idx, relic in enumerate(construct.records)
        }

    def replace_metadata(self, metadata: RelicMetadata) -> None:
        records = self.constructs[metadata.construct_name].records
        records[metadata.record_index] = metadata.relic


class RelicKeeper(ABC):
    """
    Abstract interface for zone-level accessors that manage versioned relics.
    """

    @property
    def root_dir(self):
        return get_config().root

    @abstractmethod
    def find_record(self, fingerprint: str) -> RelicMetadata | None:
        """
        Find a registered RelicMetadata by file_hash. If not found, return None.
        """
        ...

    def has_record(self, fingerprint: str) -> bool:
        """
        Check if a record with the given file hash exists in the current accessor.
        """

        record = self.find_record(fingerprint)
        return record is not None

    @abstractmethod
    def get_construct_names(self) -> Iterable[str]:
        """Return all construct names recorded in this zone."""
        ...

    @abstractmethod
    def get_records(self, construct_name: str) -> Iterable[RelicMetadata] | None:
        """
        Return all records for a given construct. If there is no construct with the
        given name, return None.
        """
        ...

    @abstractmethod
    def update(self, updatables: Iterable[RelicMetadata], *, strict: bool = True) -> Self:
        """
        Update internal record state based on the provided iterable of RelicMetadata.
        This does not persist changes to disk until `flush()` is called.
        Should return self to support method chaining.

        Params:
          strict: If True, raise AccessorError on invalid record ownership. If False, silently skip.
        """
        ...

    @property
    @abstractmethod
    def dirty(self) -> bool:
        """
        Indicates whether the accessor contains unflushed updates.
        """
        ...

    @abstractmethod
    def record(self) -> bool:
        """
        Persist all in-memory updates to the underlying storage (e.g., YAML, database).
        Return True if flush is successful.
        """
        ...


class LinearRelicKeeper(RelicKeeper):

    @property
    @abstractmethod
    def dirty(self) -> bool:
        """
        Indicates whether the accessor contains unflushed updates.
        Also, return true if new record is added.
        """
        ...

    @abstractmethod
    def append_new_record(self, relic: Relic, construct_name: str) -> RelicMetadata:
        """
        Add a record at the end of the record list.
        """
        ...

    @property
    @abstractmethod
    def record_ordering(self):
        """
        Return the ordering of the record.
        """


class YamlRelicKeeper(LinearRelicKeeper):

    def __init__(self, zone: Zone):
        """
        root_dir: the base path of the zone
        """
        self.zone = zone
        self._catalog = self._read()
        self._constructs_to_overwrite: set[str] = set()

    def _read(self) -> RelicCatalog:
        constructs = self._read_zone_constructs()
        return RelicCatalog(constructs, self.zone.zone_site)

    def _read_zone_constructs(self) -> dict[str, Construct]:
        """
        return: dict[construct_name, relicConstruct]
        """
        abs_station_dir = self.root_dir / self.zone.zone_site / self.zone.station_name

        constructs: defaultdict[str, Construct] = defaultdict(Construct)
        if not abs_station_dir.exists():
            return constructs
        for p in abs_station_dir.glob("*.yaml"):
            try:
                filename_without_extension = os.path.splitext(p.name)[0]
                yaml_struct = yaml.safe_load(p.read_text(encoding="utf-8"))
                constructs[filename_without_extension] = Construct.from_dict(yaml_struct)
            except Exception as e:
                raise AccessorError(None, "can't read construct data", f"reading file {p}") from e

        return constructs

    @property
    def record_ordering(self) -> str:
        return RecordOrdering.NEWEST_FIRST.value

    def find_record(self, fingerprint: str) -> RelicMetadata | None:
        return self._catalog.metadata_index.get(fingerprint)

    def get_construct_names(self) -> Iterator[str]:
        yield from self._catalog.constructs.keys()

    def get_records(self, construct_name: str) -> Iterator[RelicMetadata] | None:
        construct = self._catalog.constructs.get(construct_name)

        if construct is None:
            return None

        records = construct.records if RecordOrdering.NEWEST_FIRST else reversed(construct.records)
        return (
            RelicMetadata(relic, self.zone.zone_site, construct_name, i)
            for i, relic in enumerate(records)
        )

    def update(self, updatables: Iterable[RelicMetadata], *, strict: bool = True) -> Self:
        constructs_to_overwrite: set[str] = set()
        self._last_invalids = []

        for metadata in updatables:

            if not RelicExaminer.check_relic_ownership(metadata, self.zone):
                if strict:
                    raise AccessorError(
                        metadata.zone_site, f"Invalid ownership of record `{metadata}`"
                    )
                self._last_invalids.append(metadata)
                continue

            self._catalog.replace_metadata(metadata)
            constructs_to_overwrite.add(metadata.construct_name)

        self._constructs_to_overwrite = self._constructs_to_overwrite.union(constructs_to_overwrite)

        return self

    def append_new_record(self, relic: Relic, construct_name: str) -> RelicMetadata:
        construct = self._catalog.constructs[construct_name]

        records = construct.records
        if construct.record_ordering == RecordOrdering.NEWEST_FIRST:
            records.insert(0, relic)
        else:
            records.append(relic)

        self._constructs_to_overwrite.add(construct_name)
        return RelicMetadata(relic, self.zone.zone_site, construct_name, len(records) - 1)

    @property
    def dirty(self) -> bool:
        return bool(self._constructs_to_overwrite)

    def record(self) -> bool:
        """
        Flush.
        """
        if not self.dirty:
            return True

        for construct_name in self._constructs_to_overwrite:
            construct = self._catalog.constructs[construct_name]
            abs_construct_path = self.get_abs_construct_path(construct_name)
            abs_construct_path.parent.mkdir(parents=True, exist_ok=True)
            abs_construct_path.write_text(
                yaml.dump(
                    construct.to_dict(),
                    sort_keys=False,
                    allow_unicode=True,
                ),
                encoding="utf-8",
            )

        self.reread()
        return True

    def get_abs_construct_path(self, construct_name: str) -> Path:
        abs_station_dir = self.root_dir / self.zone.zone_site / self.zone.station_name
        return abs_station_dir / f"{construct_name}.yaml"

    def reread(self) -> None:
        self._catalog = self._read()
        self._constructs_to_overwrite = set()
