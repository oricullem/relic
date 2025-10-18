from collections.abc import Callable, Iterable, Iterator
from pathlib import Path, PurePath

from .git_types import GitFileEntry
from .parsers import GitPorcelainParser, split_z
from .runners import get_git_root_porcelain_z, get_git_tracked_paths_z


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


def get_git_clean_file_paths(
    dirty_file_entries: Iterable[GitFileEntry],
    target_dir: PurePath,
    git_root_dir: Path,
    subpath_filter_fn: Callable[[PurePath], bool] | None = None,
) -> Iterable[PurePath]:
    """
    target_dir: dir relative to git root
    subpath_filter_fn: return false to drop the entry with the given subpath
    """

    dirty_file_paths_str = (
        entry.orig_path or entry.path
        for entry in dirty_file_entries
        if entry.orig_path or entry.path
    )
    dirty_file_paths = {PurePath(p) for p in dirty_file_paths_str}

    raw_bytes: bytes = get_git_tracked_paths_z(git_root_dir.as_posix())
    all_tracked_paths_str = (b.decode(encoding="utf-8") for b in split_z(raw_bytes))
    all_tracked_paths = (PurePath(p) for p in all_tracked_paths_str)

    return CleanFilePathFilter(all_tracked_paths, dirty_file_paths).get_paths(
        target_dir, subpath_filter_fn
    )


def get_git_file_entries(
    target_dir: PurePath, subpath_filter_fn: Callable[[PurePath], bool]
) -> Iterator[GitFileEntry]:
    """
    return:
        Iterable[dict[
            "path": file path relative to git root,
            ...
        ]]
    """

    git_file_entries = GitPorcelainParser(get_git_root_porcelain_z()).parse()

    for entry in git_file_entries:

        path = PurePath(getattr(entry, "path", ""))
        if not path.is_relative_to(target_dir):
            continue

        sub_path = path.relative_to(target_dir)
        if not subpath_filter_fn(sub_path):
            continue

        yield entry
