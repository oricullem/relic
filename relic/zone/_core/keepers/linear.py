from collections.abc import Iterable
from typing import Self

from relic._engine import oricullem
from relic._engine.engine_types import RelicCatalog
from relic.core_types import RecordOrdering, Relic, RelicMetadata, Zone

from ..examiners import RelicExaminer
from .bases import LinearRelicKeeper


class SimpleLinearRelicKeeper(LinearRelicKeeper):

    def __init__(self, zone: Zone):
        """
        root_dir: the base path of the zone
        """
        self.zone = zone
        self.ap = oricullem.get_access_point("keeper", self.zone)
        self._catalog = self._read()

    def _read(self) -> RelicCatalog:
        return self.ap.load_constructs(self.zone)

    @property
    def record_ordering(self) -> RecordOrdering:
        return RecordOrdering.NEWEST_FIRST

    def get_construct_names(self) -> Iterable[str]:
        yield from self._catalog._constructs.keys()

    def find_record(self, fingerprint: str) -> RelicMetadata | None:
        return self._catalog.metadata_index.get(fingerprint)

    def iter_records(self, construct_name: str) -> Iterable[RelicMetadata] | None:
        return self._catalog.iter_records(construct_name, self.record_ordering)

    def get_latest_record(self, construct_name: str) -> RelicMetadata | None:
        records = self.iter_records(construct_name)
        if records is None:
            return None
        return next(iter(records))

    def update(self, updatables: Iterable[RelicMetadata], *, strict: bool = True) -> Self:
        validated_updatables = map(lambda m: self._validate_relic_ownership(m, strict), updatables)
        self.ap.update_constructs(validated_updatables)
        return self

    def _validate_relic_ownership(self, metadata: RelicMetadata, strict: bool) -> RelicMetadata:
        """check if metadata can be handle by this keeper"""
        RelicExaminer.check_relic_ownership(metadata, self.zone, raising=strict)
        return metadata

    def append_new_record(self, relic: Relic, construct_name: str) -> RelicMetadata:
        _ = self.ap.ensure_construct(construct_name)
        metadata = self.ap.append_new_record(construct_name, relic)
        return metadata

    def is_dirty(self) -> bool:
        return self.ap.is_dirty()

    def record(self) -> bool:
        """
        Flush.
        """
        self.ap.flush()
        return True

    def reread(self) -> None:
        self._catalog = self._read()
