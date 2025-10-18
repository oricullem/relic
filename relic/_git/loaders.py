from collections.abc import Callable, Iterable, Iterator
from pathlib import Path, PurePath

from .git_types import GitStatusEntry
from .parsers import GitPorcelainParser, split_z
from .runners import get_git_root_status_z, get_git_tracked_paths_z


class CleanFilePathFilter:
    """
    Search for clean file paths in the given directory.
    Params:
        all_paths: paths to search, given in the relative path sense with
            respect to a shared root dir.
        dirty_file_paths:
    """

    def __init__(self, all_paths: Iterable[PurePath], dirty_file_paths: set[PurePath]):
        self.all_paths = all_paths
        self.dirty_file_paths = dirty_file_paths

    def get_paths(
        self,
        target_dir: PurePath,
        subpath_filter_fn: Callable[[PurePath], bool] | None = None,
    ) -> Iterator[PurePath]:

        # filter out paths that are in the target_dir
        file_paths = (path for path in self.all_paths if path.is_relative_to(target_dir))

        if subpath_filter_fn is not None:
            file_paths = (
                path
                for path in file_paths
                if subpath_filter_fn(PurePath(path).relative_to(target_dir))
            )

        clean_paths = (name for name in file_paths if name not in self.dirty_file_paths)

        return (PurePath(p) for p in clean_paths)


def get_git_clean_file_sites(
    dirty_entries: Iterable[GitStatusEntry],
    target_site: PurePath,
    git_root_dir: Path,
    subsite_filter_fn: Callable[[PurePath], bool] | None = None,
) -> Iterable[PurePath]:
    """
    params:
        target_site: dir relative to git root
        subsite_filter_fn: subsite_filter_fn: PurePaths relative to `target_site` will be given,
            return false to drop the entry
    """

    dirty_sites = {entry.site for entry in dirty_entries if entry.site}

    raw_bytes: bytes = get_git_tracked_paths_z(git_root_dir)
    all_tracked_sites = (PurePath(b.decode(encoding="utf-8")) for b in split_z(raw_bytes))

    return CleanFilePathFilter(all_tracked_sites, dirty_sites).get_paths(
        target_site, subsite_filter_fn
    )


def get_git_status_entries(
    target_site: PurePath, subsite_filter_fn: Callable[[PurePath], bool], root_dir: Path
) -> Iterator[GitStatusEntry]:
    """
    params:
        subsite_filter_fn: PurePaths relative to `target_site` will be given,
            return false to drop the entry
    return:
        Iterable[dict[
            "site": file path relative to git root,
            ...
        ]]
    """

    git_status_entries = GitPorcelainParser(get_git_root_status_z(root_dir)).parse()

    for entry in git_status_entries:

        site = PurePath(getattr(entry, "site", ""))
        if not site.is_relative_to(target_site):
            continue

        sub_path = site.relative_to(target_site)
        if not subsite_filter_fn(sub_path):
            continue

        yield entry
