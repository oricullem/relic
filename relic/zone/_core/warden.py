import datetime
from collections.abc import Callable, Iterable, Iterator
from pathlib import PurePath

from relic._git import get_git_head_commit_hash
from relic.core_types import Relic, RelicMetadata, Zone
from relic.error_types import RegistrationError

from .assessors import RegisterabilityAssessor
from .examiners import RelicExaminer
from .keepers import LinearRelicKeeper
from .scouts import RelicScout
from .zone_types import ActionRequired, Trace, TraceJournal, TraceNote


class ZoneWarden:

    def __init__(self, zone: Zone, keeper: LinearRelicKeeper) -> None:
        self.zone = zone
        self.keeper = keeper
        self.scout = RelicScout(zone, keeper)
        self.assessor = RegisterabilityAssessor()

    def register(
        self, site: PurePath, construct_name: str, version: str, notes: str
    ) -> RelicMetadata:

        RelicExaminer.validate_site_in_zone(site, self.zone, self.keeper.root_dir)

        site_rel_to_zone_site = site.relative_to(self.zone.zone_site)
        traces = list(self.scout.scout(site_filter=lambda p: p == site_rel_to_zone_site))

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

        trace_notes: Iterator[TraceNote] = self._assess_a_trace(trace)
        if not any(
            note.annotation.action_required == ActionRequired.REGISTER for note in trace_notes
        ):
            raise RegistrationError(site, "not registerable", f"trace status: {trace}")

        relic_draft: dict[str, str] = self._get_autofilled_relic_draft(trace)
        relic_draft["relic_version"] = version
        relic_draft["notes"] = notes
        relic = Relic.from_dict(relic_draft)

        metadata = self.keeper.append_new_record(relic, construct_name)
        self.keeper.record()

        return metadata

    def _get_autofilled_relic_draft(self, trace: Trace) -> dict[str, str]:

        if trace.fingerprint is None:
            raise RegistrationError(
                trace.site, "no fingerprint: cannot continue without a valid fingerprint."
            )

        commit_hash = get_git_head_commit_hash()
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

    def assess(self, subzone: PurePath | None = None) -> TraceJournal:
        if subzone is None:
            traces = self.scout.scout(None)
        else:
            subzone_filter = self._compose_subzone_filter(subzone)
            traces = self.scout.scout(subzone_filter)

        return TraceJournal(
            notes=(note for trace in traces for note in self._assess_a_trace(trace))
        )

    def _assess_a_trace(self, trace: Trace) -> Iterator[TraceNote]:
        for annotation in self.assessor.assess(trace):
            yield TraceNote(trace, annotation)

    def _compose_subzone_filter(self, subzone: PurePath) -> Callable[[PurePath], bool]:
        def zone_auditor_composed_filter(site: PurePath) -> bool:
            return site.is_relative_to(subzone)

        return zone_auditor_composed_filter

    def get_construct_names(self) -> Iterable[str]:
        return self.keeper.get_construct_names()

    def get_records(self, construct_name: str) -> Iterable[RelicMetadata] | None:
        return self.keeper.get_records(construct_name)

    def iter_all_records(self) -> Iterator[tuple[str, RelicMetadata]]:
        for construct_name in self.keeper.get_construct_names():
            for metadata in self.keeper.get_records(construct_name):
                if metadata is not None:
                    yield (construct_name, metadata)
