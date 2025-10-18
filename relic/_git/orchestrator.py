import hashlib
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path, PurePath

from .git_types import GitStatusEntry
from .loaders import get_git_clean_file_sites, get_git_status_entries
from .runners import get_git_head_commit_hash, get_git_head_file_bytes, get_git_root
from .utils import get_file_hash


class Repo:

    def __init__(self, root_dir: Path | None) -> None:
        if root_dir is None:
            root_dir = get_git_root()

        self.root_dir = root_dir

        self.head = GitHead(root_dir)

    def get_file_hash(self, site: PurePath) -> str:
        return get_file_hash(site, self.root_dir)

    def get_status_entries(
        self, target_site: PurePath, subsite_filter_fn: Callable[[PurePath], bool]
    ) -> Iterator[GitStatusEntry]:
        """
        params:
            subsite_filter_fn: PurePaths relative to `target_site` will be given
        return:
            Iterable[dict[
                "site": file path relative to git root,
                ...
            ]]
        """
        return get_git_status_entries(target_site, subsite_filter_fn, self.root_dir)

    def get_clean_file_sites(
        self,
        dirty_entries: Iterable[GitStatusEntry],
        target_dir: PurePath,
        subpath_filter_fn: Callable[[PurePath], bool] | None = None,
    ) -> Iterable[PurePath]:
        """
        target_dir: dir relative to git root
        subpath_filter_fn: return false to drop the entry with the given subpath
        """
        return get_git_clean_file_sites(dirty_entries, target_dir, self.root_dir, subpath_filter_fn)


class GitHead:

    def __init__(self, root_dir: Path) -> None:
        self.root_dir = root_dir

    def get_commit_hash(self) -> str:
        return get_git_head_commit_hash()

    def get_file_bytes(self, site: PurePath) -> bytes:
        file_path = self.root_dir / site
        return get_git_head_file_bytes(file_path)

    def get_file_hash(self, site: PurePath) -> str:
        file_bytes = self.get_file_bytes(site)
        return hashlib.sha256(file_bytes).hexdigest()
