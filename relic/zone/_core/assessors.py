from collections.abc import Iterable, Iterator
from pathlib import PurePath

from relic.core_types import RelicMetadata
from relic.error_types import RelicError

from .keepers import RelicKeeper
from .zone_types import ActionRequired, Trace, TraceAnnotation, TraceAssessor, TraceStatus


class CompositeAssessor(TraceAssessor):

    def __init__(self, assessors: Iterable[TraceAssessor]):
        super().__init__()
        self.assessors = assessors

    def assess(self, trace: Trace) -> Iterator[TraceAnnotation]:
        for assessor in self.assessors:
            yield from assessor.assess(trace)

    def decide(
        self, trace: Trace
    ) -> Iterator[tuple[ActionRequired, str | None, RelicMetadata | None]]:
        for annotation in self.assess(trace):
            yield (annotation.action_required, annotation.comment, None)


class RegisterabilityAssessor(TraceAssessor):

    def decide(
        self, trace: Trace
    ) -> Iterable[tuple[ActionRequired, str | None, RelicMetadata | None]]:
        match trace.status:
            case TraceStatus.RENAMED_UNREGISTERED | TraceStatus.UNREGISTERED:
                return [(ActionRequired.REGISTER, trace.status.value, None)]

            # PENDING, ADDED, DIRTY, RENAMED_DIRTY, UNKNOWN, UNTRACKED,
            # RENAMED_REGISTERED, REGISTERED
            case _:
                return []


class CommitBeforeRegisterAssessor(TraceAssessor):

    def decide(self, trace: Trace) -> list[tuple[ActionRequired, str | None, RelicMetadata | None]]:
        match trace.status:
            case TraceStatus.ADDED | TraceStatus.DIRTY | TraceStatus.RENAMED_DIRTY:
                return [(ActionRequired.STAGE, trace.status.value, None)]

            case _:
                return []


class UpdatabilityAssessor(TraceAssessor):

    def __init__(self, keeper: RelicKeeper, target_commit_hash: str, name: str | None = None):
        super().__init__(name)
        self.keeper = keeper
        self.target_commit_hash = target_commit_hash

    def decide(
        self, trace: Trace
    ) -> Iterable[tuple[ActionRequired, str | None, RelicMetadata | None]]:

        match trace.status:
            case TraceStatus.RENAMED_REGISTERED | TraceStatus.REGISTERED:

                if not trace.fingerprint:
                    raise RelicError(
                        f"Can't access fingerprint on trace status {trace.status}",
                        "RelicScout should pass the fingerprint.",
                    )

                metadata = self.keeper.find_record(trace.fingerprint)

                if metadata is None:
                    raise RelicError(
                        "Can't access record of a given fingerprint",
                        "RelicScout passed an invalid fingerprint.",
                    )

                if self._is_updatable(metadata, trace.site):
                    updated_metadata = metadata.update(
                        trace.site.as_posix(), self.target_commit_hash
                    )
                    return [(ActionRequired.UPDATE, trace.status.value, updated_metadata)]
                else:
                    return []

            # PENDING, ADDED, DIRTY, RENAMED_DIRTY, UNKNOWN, UNTRACKED
            case _:
                return []

    def _is_updatable(self, metadata: RelicMetadata, path: PurePath) -> bool:
        updated_name = metadata.relic.latest_site == path.as_posix()
        updated_commit = metadata.relic.latest_available_commit == self.target_commit_hash
        return not updated_name or not updated_commit
