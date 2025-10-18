from abc import ABC, abstractmethod
from collections.abc import Iterable
from pathlib import Path
from typing import Self

from relic.config import get_config
from relic.core_types import RecordOrdering, Relic, RelicMetadata, Zone


class RelicKeeper(ABC):
    """
    Abstract interface for zone-level accessors that manage versioned relics.
    """

    @abstractmethod
    def __init__(self, zone: Zone) -> None: ...

    @property
    def root_dir(self) -> Path:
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
    def iter_records(self, construct_name: str) -> Iterable[RelicMetadata] | None:
        """
        Return all records for a given construct. If there is no construct with the
        given name, return None.
        """
        ...

    @abstractmethod
    def get_latest_record(self, construct_name: str) -> RelicMetadata | None: ...

    @abstractmethod
    def append_new_record(self, relic: Relic, construct_name: str) -> RelicMetadata:
        """
        Add a record at the end of the record list.
        """
        ...

    @abstractmethod
    def update(self, updatables: Iterable[RelicMetadata], *, strict: bool = True) -> Self:
        """
        Update internal record state based on the provided iterable of RelicMetadata.
        This does not persist changes to disk until `record()` is called.
        Should return self to support method chaining.

        Params:
          strict: If True, raise NotFoundError on invalid record ownership. If False, silently skip.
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

    @property
    @abstractmethod
    def record_ordering(self) -> RecordOrdering:
        """
        Return the ordering of the record.
        """
