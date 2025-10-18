from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import PurePath
from typing import Self

from relic._engine import oricullem
from relic.core_types import Construct, RecordOrdering, Relic, RelicMetadata, Zone

from ..examiners import RelicExaminer
from .bases import LinearRelicKeeper


@dataclass
class RelicCatalog:
    """
    Storing info for a zone. Usually reference the same Relic dataclasses
    in the two structure. A spcific record can be found via metadata_index
    and the fingerprint of the relic.
    """

    constructs: dict[str, Construct]  # yaml_file_name -> loaded_yaml
    zone_site: PurePath
    metadata_index: dict[str, RelicMetadata] = field(init=False)  # file_hash -> metadata

    def __post_init__(self) -> None:
        self.reindex()

    def reindex(self) -> None:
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


class SimpleLinearRelicKeeper(LinearRelicKeeper):

    def __init__(self, zone: Zone):
        """
        root_dir: the base path of the zone
        """
        self.zone = zone
        self.ap = oricullem.get_access_point("keeper", zone)
        self._catalog = self._read()
        self._constructs_to_overwrite: set[str] = set()

    def _read(self) -> RelicCatalog:
        constructs = self._read_zone_constructs()
        return RelicCatalog(constructs, self.zone.zone_site)

    def _read_zone_constructs(self) -> dict[str, Construct]:
        """
        return: dict[construct_name, relicConstruct]
        """
        constructs = self.ap.read_zone_constructs(self.zone)

        return constructs

    @property
    def record_ordering(self) -> RecordOrdering:
        return RecordOrdering.NEWEST_FIRST

    def find_record(self, fingerprint: str) -> RelicMetadata | None:
        return self._catalog.metadata_index.get(fingerprint)

    def get_construct_names(self) -> Iterator[str]:
        yield from self._catalog.constructs.keys()

    def iter_records(self, construct_name: str) -> Iterable[RelicMetadata] | None:
        construct = self._catalog.constructs.get(construct_name)

        if construct is None:
            return None

        records: Iterable[Relic]
        if construct.record_ordering == RecordOrdering.NEWEST_FIRST:
            records = construct.records
        else:
            records = reversed(construct.records)

        return (
            RelicMetadata(relic, self.zone.zone_site, construct_name, i)
            for i, relic in enumerate(records)
        )

    def get_latest_record(self, construct_name: str) -> RelicMetadata | None:
        records = self.iter_records(construct_name)
        if records is None:
            return None
        return next(iter(records))

    def update(self, updatables: Iterable[RelicMetadata], *, strict: bool = True) -> Self:
        constructs_to_overwrite: set[str] = set()
        self._last_invalids = []

        for metadata in updatables:

            if not RelicExaminer.check_relic_ownership(metadata, self.zone, raising=strict):
                self._last_invalids.append(metadata)
                continue

            self._catalog.replace_metadata(metadata)
            constructs_to_overwrite.add(metadata.construct_name)

            self.ap.update_construct(
                self.zone,
                metadata.construct_name,
                self._catalog.constructs[metadata.construct_name],
            )

        self._constructs_to_overwrite = self._constructs_to_overwrite.union(constructs_to_overwrite)

        return self

    def append_new_record(self, relic: Relic, construct_name: str) -> RelicMetadata:
        construct = self._catalog.constructs.get(construct_name)
        if construct is None:
            construct = Construct()
            self._catalog.constructs[construct_name] = construct

            self.ap.new_construct(self.zone, construct_name)

        records = construct.records
        if construct.record_ordering == RecordOrdering.NEWEST_FIRST:
            records.insert(0, relic)
        else:
            records.append(relic)
        self._catalog.reindex()

        self.ap.new_record(self.zone, construct_name, relic)

        self._constructs_to_overwrite.add(construct_name)
        return RelicMetadata(relic, self.zone.zone_site, construct_name, len(records) - 1)

    @property
    def dirty(self) -> bool:
        return bool(self._constructs_to_overwrite)

    def record(self) -> bool:
        """
        Flush.
        """
        self.ap.flush()
        self._constructs_to_overwrite = set()

        return True

    def reread(self) -> None:
        self._catalog = self._read()
        self._constructs_to_overwrite = set()
