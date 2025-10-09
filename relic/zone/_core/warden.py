import datetime
from collections import defaultdict
from collections.abc import Iterable, Iterator
from pathlib import PurePath
from typing import Self

from relic._git import Repo
from relic.config import get_config
from relic.core_types import Relic, RelicMetadata, Zone
from relic.error_types import NotFoundError, RegistrationError, RelicError

from .assessors import (
    CommitBeforeRegisterAssessor,
    CompositeAssessor,
    RegisterabilityAssessor,
    UpdatabilityAssessor,
)
from .examiners import DuplicatedFileExaminer, RelicExaminer
from .keepers import RelicKeeper
from .keepers.linear import SimpleLinearRelicKeeper
from .scouts import RelicScout
from .zone_types import ActionRequired, Trace, TraceNote


class ZoneWarden:

    def __init__(self, zone: Zone, keeper: RelicKeeper) -> None:
        self.zone = zone
        self.keeper = keeper
        self.scout = RelicScout(zone, keeper)

        self.repo = Repo(get_config().root)
        self.registrator = RegistrationAssistant(self.zone, self.scout, self.keeper, self.repo)
        self.updater = UpdateAssistant(self.zone, self.scout, self.keeper, self.repo)
        self.checker = CheckStatusAssistant(self.scout, self.keeper, self.repo)

    @classmethod
    def from_zone(cls, zone: Zone) -> Self:
        keeper = SimpleLinearRelicKeeper(zone)
        return cls(zone, keeper)

    def get_construct_names(self) -> Iterable[str]:
        return self.keeper.get_construct_names()

    def iter_records(self, construct_name: str) -> Iterable[RelicMetadata]:
        records = self.keeper.iter_records(construct_name)
        if records is None:
            raise NotFoundError(None, f"no records returned with construct_name `{construct_name}`")
        return records

    def get_latest_record(self, construct_name: str) -> RelicMetadata:
        record = self.keeper.get_latest_record(construct_name)
        if record is None:
            raise NotFoundError(None, f"no records returned with construct_name `{construct_name}`")

        return record

    def iter_all_records(self) -> Iterable[tuple[str, RelicMetadata]]:
        for construct_name in self.keeper.get_construct_names():
            metadata = self.keeper.iter_records(construct_name)
            if metadata is None:
                continue
            for item in metadata:
                if item is not None:
                    yield (construct_name, item)

    def register(
        self, site: PurePath, construct_name: str, version: str, notes: str
    ) -> RelicMetadata:
        return self.registrator.register(site, construct_name, version, notes)

    def update(self, target_commit_hash: str | None = None) -> None:
        self.updater.update(target_commit_hash)

    def check_status(
        self, target_commit_hash: str | None = None
    ) -> dict[ActionRequired, list[Trace]]:
        return self.checker.check(target_commit_hash)


class RegistrationAssistant:

    def __init__(self, zone: Zone, scout: RelicScout, keeper: RelicKeeper, repo: Repo):
        self.zone = zone
        self.scout = scout
        self.keeper = keeper
        self.repo = repo
        self.assessor = RegisterabilityAssessor()

    def register(
        self, site: PurePath, construct_name: str, version: str, notes: str
    ) -> RelicMetadata:

        RelicExaminer.is_file_registerable(site, self.zone, self.keeper.root_dir, raising=True)

        site_rel_to_zone_site = site.relative_to(self.zone.zone_site)
        traces = list(self.scout.scout(subsite_filter=lambda p: p == site_rel_to_zone_site))

        result_length = len(traces)
        if result_length > 1:

            raise RegistrationError(
                site,
                f"Too many matched files for path `{site}`.",
                f"Expect exactly 1 file, but got {result_length}. "
                f"Maybe you're using a directory as input, "
                f"use an exact file path instead. ",
            )
        trace = traces[0]

        trace_notes: Iterator[TraceNote] = self._assess_for_registration(trace)

        if not any(
            note.annotation.action_required == ActionRequired.REGISTER for note in trace_notes
        ):
            raise RegistrationError(site, "not registerable", f"trace status: {trace}")

        relic_draft: dict[str, str] = self._get_autofilled_relic_draft(trace)
        relic_draft["relic_version"] = version
        relic_draft["notes"] = notes
        relic = Relic.from_dict(relic_draft)

        metadata = self.keeper.add_new_record(relic, construct_name)
        self.keeper.record()

        return metadata

    def _get_autofilled_relic_draft(self, trace: Trace) -> dict[str, str]:

        if trace.fingerprint is None:
            raise RegistrationError(
                trace.site, "no fingerprint: cannot continue without a valid fingerprint."
            )

        commit_hash = self.repo.head.get_commit_hash()
        site = trace.site.as_posix()
        fingerprint = trace.fingerprint

        return dict(
            registered_commit=commit_hash,
            registered_site=site,
            registered_relic_fingerprint=fingerprint,
            latest_available_commit=commit_hash,
            latest_site=site,
            timestamp=datetime.datetime.now().isoformat(),
        )

    def _assess_for_registration(self, trace: Trace) -> Iterator[TraceNote]:
        for annotation in self.assessor.assess(trace):
            yield TraceNote(trace, annotation)


class UpdateAssistant:

    def __init__(self, zone: Zone, scout: RelicScout, keeper: RelicKeeper, repo: Repo):
        self.zone = zone
        self.scout = scout
        self.keeper = keeper
        self.repo = repo

    def get_updatable_metadata(self, target_commit_hash: str | None = None) -> list[RelicMetadata]:

        if target_commit_hash is None:
            target_commit_hash = self.repo.head.get_commit_hash()

        file_examiner = DuplicatedFileExaminer()
        assessor = UpdatabilityAssessor(self.keeper, target_commit_hash)

        updatable_metadata = []
        traces = map(file_examiner.validate_fingerprint_uniqueness, self.scout.scout())
        for trace in traces:
            for annotation in assessor.assess(trace):
                if annotation.action_required != ActionRequired.UPDATE:
                    continue

                if annotation.metadata is None:
                    raise RelicError("Assessor should append metadata to TraceAnnotation")

                updatable_metadata.append(annotation.metadata)

        return updatable_metadata

    def update(self, target_commit_hash: str | None = None) -> None:
        metadata = self.get_updatable_metadata(target_commit_hash)

        self.keeper.update(metadata)
        self.keeper.record()


class CheckStatusAssistant:

    def __init__(self, scout: RelicScout, keeper: RelicKeeper, repo: Repo):
        self.scout = scout
        self.keeper = keeper
        self.repo = repo

    def check(
        self, target_commit_hash: str | None = None, ignore_duplicated: bool = False
    ) -> dict[ActionRequired, list[Trace]]:

        if target_commit_hash is None:
            target_commit_hash = self.repo.head.get_commit_hash()

        file_examiner = DuplicatedFileExaminer()
        assessor = CompositeAssessor(
            [
                CommitBeforeRegisterAssessor(),
                RegisterabilityAssessor(),
                UpdatabilityAssessor(self.keeper, target_commit_hash),
            ]
        )

        assessed_traces = defaultdict(list)
        traces = map(file_examiner.validate_fingerprint_uniqueness, self.scout.scout())
        for trace in traces:
            for annotation in assessor.assess(trace):
                match annotation.action_required:

                    case ActionRequired.UPDATE | ActionRequired.REGISTER | ActionRequired.STAGE:

                        assessed_traces[annotation.action_required].append(trace)

                    case _:
                        continue

        return assessed_traces
