from collections.abc import Callable, Iterable
from pathlib import PurePath

from relic._git import Repo
from relic._git.git_types import GitFileState, GitStatusEntry
from relic.config import get_config
from relic.core_types import Zone
from relic.error_types import ParsingError

from .filters import generate_zone_subsite_filter
from .keepers import RelicKeeper
from .zone_types import Trace, TraceStatus


class RelicScout:

    def __init__(self, zone: Zone, keeper: RelicKeeper):
        self.zone = zone
        self.keeper = keeper
        self.repo = Repo(get_config().root)

    def scout(self, subsite_filter: Callable[[PurePath], bool] | None = None) -> Iterable[Trace]:
        """
        Params:
            subsite_filter: filter for path relative to zone_site, not root_dir
        """

        combined_filter = self._compose_filter(subsite_filter)

        status_entries: list[GitStatusEntry] = list(
            self.repo.get_status_entries(self.zone.zone_site, combined_filter)
        )

        for entry in status_entries:
            trace = self._analyze_git_entry(entry)
            if trace:
                yield trace
        clean_sites: Iterable[PurePath] = self.repo.get_clean_file_sites(
            status_entries, self.zone.zone_site, combined_filter
        )

        for clean_site in clean_sites:
            trace = Trace(
                zone=self.zone,
                site=clean_site,
                status=TraceStatus.PENDING,
            )

            file_hash = self.repo.get_file_hash(clean_site)
            if self.keeper.has_record(file_hash):
                trace.update(TraceStatus.REGISTERED, file_hash)
            else:
                trace.update(TraceStatus.UNREGISTERED, file_hash)

            yield trace

    def _compose_filter(
        self, subsite_filter: Callable[[PurePath], bool] | None = None
    ) -> Callable[[PurePath], bool]:
        zone_subsite_filter = generate_zone_subsite_filter(self.zone)

        if subsite_filter is None:
            return zone_subsite_filter

        def relic_scout_composed_filter(path: PurePath) -> bool:
            return zone_subsite_filter(path) and subsite_filter(path)

        return relic_scout_composed_filter

    def _analyze_git_entry(self, entry: GitStatusEntry) -> Trace | None:

        if not entry.site:
            return None

        trace = Trace(
            zone=self.zone,
            site=PurePath(entry.site),
            status=TraceStatus.PENDING,
        )

        match entry.state:
            case GitFileState.UNTRACKED:
                trace.update(TraceStatus.UNTRACKED)

            case GitFileState.RENAMED if entry.score == "R100":
                if entry.orig_site:
                    file_hash = self.repo.head.get_file_hash(entry.orig_site)
                    if self.keeper.has_record(file_hash):
                        trace.update(TraceStatus.RENAMED_REGISTERED, file_hash)
                    else:
                        trace.update(TraceStatus.RENAMED_UNREGISTERED, file_hash)

                else:
                    raise ParsingError(
                        "Remaned file has no original path.",
                        f"Current checking git_file_entry: {entry}",
                    )

            case GitFileState.RENAMED:
                trace.update(TraceStatus.RENAMED_DIRTY)

            case GitFileState.UNKNOWN:
                trace.update(TraceStatus.UNKNOWN)

            case GitFileState.ADDED:
                trace.update(TraceStatus.ADDED)

            case GitFileState.DELETED:
                trace.update(TraceStatus.DELETED)

            case _:
                trace.update(TraceStatus.DIRTY)

        return trace
