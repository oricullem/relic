from abc import ABC, abstractmethod
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from enum import Enum
from pathlib import PurePath
from typing import Any, Self, TypedDict

import dacite

from relic.core_types import Relic, Zone


class TraceStatus(Enum):
    PENDING = "pending"
    UNTRACKED = "untracked"
    ADDED = "added"
    RENAMED_UNREGISTERED = "renamed, unregistered"
    RENAMED_DIRTY = "renamed, dirty"
    RENAMED_REGISTERED = "renamed, registered"
    REGISTERED = "registered"
    UNREGISTERED = "unregistered"
    DIRTY = "dirty"
    DELETED = "deleted"
    UNKNOWN = "unknown"


@dataclass(order=True)
class Trace:
    """
    A trace is a candidate signal of a possible relic.
    It may be incomplete, noisy, or orphaned.
    Traces are gathered by Scouts and filtered by Curators.
    """

    zone: Zone
    site: PurePath
    status: TraceStatus
    fingerprint: str | None = field(default=None, repr=False)

    def __str__(self) -> str:
        return (
            f"Trace<"
            f"status: {self.status.value}, "
            f"zone: {self.zone.zone_site.as_posix()}, "
            f"site: {self.site}>"
        )

    def update(self, status: TraceStatus, fingerprint: str | None = None) -> None:
        self.status = status
        if fingerprint:
            self.fingerprint = fingerprint


class ActionRequired(Enum):
    REGISTER = "register"  # Files that need to be newly registered.
    UPDATE = "update"  # Relics that exist but require updates due to changes.


@dataclass(frozen=True)
class TraceAnnotation:
    assessor: str
    action_required: ActionRequired
    comment: str


@dataclass
class TraceNote:
    trace: Trace
    annotation: TraceAnnotation


@dataclass
class TraceJournal(TypedDict):
    notes: Iterator[TraceNote] | list[TraceNote]


class RecordOrdering(Enum):
    OLDEST_FIRST = "oldest_first"
    NEWEST_FIRST = "newest_first"


@dataclass
class Construct:
    record_ordering: RecordOrdering = field(default=RecordOrdering.NEWEST_FIRST)
    records: list[Relic] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "record_ordering": self.record_ordering.value,
            "records": [relic.to_dict() for relic in self.records],
        }

    @classmethod
    def from_dict(cls: type[Self], d: dict[str, str]) -> Self:
        return dacite.from_dict(
            Construct, d, dacite.Config(type_hooks={RecordOrdering: RecordOrdering})
        )


class TraceAssessor(ABC):

    def __init__(self, name: str | None = None):
        self.name = name or type(self).__name__

    def assess(self, trace: Trace) -> Iterator[TraceAnnotation]:
        """
        Template method. Calls subclass-defined `decide()` and wraps the result.
        """
        for action, comment in self.decide(trace):
            yield TraceAnnotation(action_required=action, assessor=self.name, comment=comment)

    @abstractmethod
    def decide(self, trace: Trace) -> Iterable[tuple[ActionRequired, str | None]]:
        """
        Subclass should yield (ActionRequired, comment) pairs.
        """
        ...
