import hashlib
from collections.abc import Callable, Iterator
from pathlib import Path, PurePath

from relic._git import (
    get_file_hash,
    get_git_clean_file_paths,
    get_git_file_entries,
    get_git_head_file_bytes,
)
from relic._git.git_types import GitFileEntry, GitFileState
from relic.core_types import Zone
from relic.error_types import ParsingError

from .filters import generate_zone_subpath_filter
from .keepers import RelicKeeper
from .zone_types import Trace, TraceStatus


class RelicScout:

    def __init__(self, zone: Zone, keeper: RelicKeeper):
        self.zone = zone
        self.keeper = keeper

    def scout(self, site_filter: Callable[[PurePath], bool] | None = None) -> Iterator[Trace]:
        """
        Params:
            site_filter: filter for path relative to zone_site, not root_dir
        """

        combined_filter = self._compose_filter(site_filter)

        file_entries: list[GitFileEntry] = list(
            get_git_file_entries(self.zone.zone_site, combined_filter)
        )

        for entry in file_entries:
            trace = self._analyze_git_entry(entry)
            if trace:
                yield trace

        clean_paths: Iterator[PurePath] = get_git_clean_file_paths(
            file_entries, self.zone.zone_site, self.keeper.root_dir, combined_filter
        )

        for clean_path in clean_paths:
            trace = Trace(
                zone=self.zone,
                site=clean_path,
                status=TraceStatus.PENDING,
            )

            file_hash = get_file_hash(Path(clean_path))
            if self.keeper.has_record(file_hash):
                trace.update(TraceStatus.REGISTERED, file_hash)
            else:
                trace.update(TraceStatus.UNREGISTERED, file_hash)

            yield trace

    def _compose_filter(
        self, site_filter: Callable[[PurePath], bool] | None = None
    ) -> Callable[[PurePath], bool]:
        subpath_filter = generate_zone_subpath_filter(self.zone)

        if site_filter is None:
            return subpath_filter

        def relic_scout_composed_filter(path: PurePath) -> bool:
            return subpath_filter(path) and site_filter(path)

        return relic_scout_composed_filter

    def _analyze_git_entry(self, entry: GitFileEntry) -> Trace | None:

        if not entry.path:
            return None

        trace = Trace(
            zone=self.zone,
            site=PurePath(entry.path),
            status=TraceStatus.PENDING,
        )

        match entry.state:
            case GitFileState.UNTRACKED:
                trace.update(TraceStatus.UNTRACKED)

            case GitFileState.RENAMED if entry.score == "R100":
                if entry.orig_path:
                    file_hash = hashlib.sha256(get_git_head_file_bytes(entry.orig_path)).hexdigest()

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
