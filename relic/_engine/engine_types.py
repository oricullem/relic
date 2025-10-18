from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Generic, TypeVar

from relic.core_types import Construct, RecordOrdering, RelicMetadata, Zone
from relic.error_types import RelicError

ExecutionResultT = TypeVar("ExecutionResultT")


class Action:
    pass


class ActionQueue:
    def __init__(self) -> None:
        self._buffer: list[Action] = []

    def add(self, action: Action) -> None:
        self._buffer.append(action)

    def take_all(self) -> list[Action]:
        actions = self._buffer
        self._buffer = []
        return actions


@dataclass
class RelicCatalog:
    """
    Storing info for a zone. Usually reference the same Relic dataclasses
    in the two structure. A spcific record can be found via metadata_index
    and the fingerprint of the relic.
    """

    zone: Zone
    _constructs: dict[str, Construct]  # yaml_file_name -> loaded_yaml
    metadata_index: dict[str, RelicMetadata] = field(init=False)  # file_hash -> metadata

    def __post_init__(self) -> None:
        self._reindex()

    def _reindex(self) -> None:
        self.metadata_index = {
            relic.registered_relic_fingerprint: RelicMetadata(
                relic=relic,
                zone_site=self.zone.zone_site,
                construct_name=construct_name,
                record_index=idx,
            )
            for construct_name, construct in self._constructs.items()
            for idx, relic in enumerate(construct.records)
        }

    def _replace_record(self, metadata: RelicMetadata) -> None:
        records = self._constructs[metadata.construct_name].records
        records[metadata.record_index] = metadata.relic

    def iter_records(
        self, construct_name: str, ordering: RecordOrdering
    ) -> Iterator[RelicMetadata] | None:
        construct = self._constructs.get(construct_name)

        if construct is None:
            return None

        index_record_pairs = list(enumerate(construct.records))
        match (construct.record_ordering, ordering):
            case (RecordOrdering.NEWEST_FIRST, RecordOrdering.NEWEST_FIRST) | (
                RecordOrdering.OLDEST_FIRST,
                RecordOrdering.OLDEST_FIRST,
            ):
                pass

            case (RecordOrdering.NEWEST_FIRST, RecordOrdering.OLDEST_FIRST) | (
                RecordOrdering.OLDEST_FIRST,
                RecordOrdering.NEWEST_FIRST,
            ):
                index_record_pairs = list(reversed(index_record_pairs))

            case _:
                raise RelicError(
                    "Ordering given by data and requirement must be of type RecordOrdering"
                )

        return (
            RelicMetadata(relic, self.zone.zone_site, construct_name, i)
            for i, relic in index_record_pairs
        )


@dataclass
class ActionEffect:
    action: Action
    expected_effect: str


@dataclass
class PureEffect(ActionEffect):
    def __str__(self) -> str:
        return f"PureEffect< {self.expected_effect} >"


@dataclass
class SideEffect(ActionEffect):
    def __str__(self) -> str:
        return f"SideEffect< {self.expected_effect} >"


@dataclass
class ExecutionResult(Generic[ExecutionResultT]):
    effect: ActionEffect
    result: ExecutionResultT | None = None
    logs: list[str] = field(default_factory=list)
    error: Exception | None = None
