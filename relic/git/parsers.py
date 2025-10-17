from collections.abc import Callable, Iterable, Iterator, Sequence, Set
from pathlib import Path

from .git_types import GitFileEntry, GitFileState
from .runners import get_git_root_porcelain_z, get_git_tracked_paths_z


def _split_z(raw_bytes: bytes) -> Iterable[bytes]:

    stripped = raw_bytes.strip(b"\x00")
    if not stripped:
        return []
    return stripped.split(b"\x00")


def _is_not_too_deep(path: Path, depth: int = 0) -> bool:
    if depth < 0:
        return True
    return path.as_posix().count("/") <= depth


def _generate_path_filter(
    depth: int, excluded_subpaths: Set[Path] | None
) -> Callable[[Path], bool]:
    if excluded_subpaths is None:
        excluded_subpaths = set()

    def combined_filter_fn(path: Path) -> bool:
        is_excluded = any(path.is_relative_to(p) for p in excluded_subpaths)
        return _is_not_too_deep(path, depth) and not is_excluded

    return combined_filter_fn


def get_clean_file_paths(
    target_dir: Path,
    dirty_file_paths: set[str],
    depth: int = 0,
    excluded_subpaths: Set[Path] | None = None,
) -> Iterator[str]:
    """
    Search for clean file paths in the given directory.

    target_dir: dir relative to git root
    depth:
        0 → only current directory
        1 → one level below
        2 → and so on
    """
    raw_bytes: bytes = get_git_tracked_paths_z(target_dir.as_posix())
    paths: Iterator[str] = (b.decode(encoding="utf-8") for b in _split_z(raw_bytes))
    is_desired_path = _generate_path_filter(depth, excluded_subpaths)
    file_paths: Iterable[str] = filter(
        lambda path: is_desired_path(Path(path).relative_to(target_dir)), paths
    )
    clean_paths = filter(lambda name: name not in dirty_file_paths, file_paths)

    return clean_paths


class GitPorcelainParser:
    def __init__(
        self,
        porcelain_z: bytes,
        target_dir: Path,
        depth: int = 0,
        excluded_subpaths: Set[Path] | None = None,
    ):
        self.raw = porcelain_z
        self.target_dir = target_dir
        self.depth = depth
        if excluded_subpaths is None:
            excluded_subpaths = set()
        self.excluded_subpaths = excluded_subpaths
        self.is_desired_subpath: Callable[[Path], bool] = _generate_path_filter(
            depth, excluded_subpaths
        )

    def parse(self) -> Iterable[GitFileEntry]:

        # Parse the output of `git status --porcelain=v2 -z`.
        #
        # Each entry is separated by null bytes.
        # - Lines starting with "1" represent single-file changes and occupy one line.
        # - Lines starting with "2" (renamed or copied files) occupy two lines:
        # the first line contains the status and path,
        # the second line contains the original path.
        entries = _split_z(self.raw)

        return self._parse_status_entries(list(entries))

    def _parse_status_entries(self, entries: Sequence[bytes]) -> Iterable[GitFileEntry]:
        parsed = []
        i = 0
        while i < len(entries):
            line = entries[i]
            if line.startswith(b"1 "):
                entry = self._parse_entry_1(line)
                i += 1
            elif line.startswith(b"2 "):
                if i + 1 >= len(entries):
                    raise ValueError("Incomplete '2 ' entry")
                entry = self._parse_entry_2(entries[i], entries[i + 1])
                i += 2
            elif line.startswith(b"? "):
                entry = self._parse_entry_untracked(line)
                i += 1
            elif line.startswith(b"! "):
                entry = self._parse_entry_ignored(line)
                i += 1
            else:
                entry = self._parse_entry_unknown(line)
                i += 1

            if entry:
                path = Path(getattr(entry, "path", ""))
                if path.is_relative_to(self.target_dir):
                    sub_path = path.relative_to(self.target_dir)

                    if self.is_desired_subpath(sub_path):
                        parsed.append(entry)

        return parsed

    def _parse_entry_1(self, line: bytes) -> GitFileEntry:
        parts = line.split(b" ", 8)
        if len(parts) < 9:
            raise ValueError(f"Incomplete '1 ' entry: {line!r}")
        _, xy, *_rest, path_bytes = parts
        x, y = tuple(xy.decode())
        path = path_bytes.decode("utf-8", errors="replace")

        if x == "A":
            state = GitFileState.ADDED
        elif x == "D" or y == "D":
            state = GitFileState.DELETED
        elif y == "M":
            state = GitFileState.MODIFIED
        elif x == "M":
            state = GitFileState.STAGED
        elif x == "." and y == ".":
            state = GitFileState.CLEAN
        else:
            state = GitFileState.UNKNOWN

        return GitFileEntry(state=state, path=path)

    def _parse_entry_2(self, line: bytes, next_line: bytes) -> GitFileEntry:
        parts = line.split(b" ", 9)
        if len(parts) < 10:
            raise ValueError(f"Incomplete '2 ' entry fields: {line!r} {next_line!r}")
        _, xy, *_rest, score_bytes, path_bytes = parts
        x, _ = tuple(xy.decode())
        path = path_bytes.decode("utf-8", errors="replace")
        orig_path = next_line.decode("utf-8", errors="replace")
        state = (
            GitFileState.RENAMED
            if x == "R"
            else GitFileState.COPIED if x == "C" else GitFileState.UNKNOWN
        )
        return GitFileEntry(state=state, score=score_bytes.decode(), orig_path=orig_path, path=path)

    def _parse_entry_untracked(self, line: bytes) -> GitFileEntry:
        path = line[2:].decode("utf-8", errors="replace")
        return GitFileEntry(state=GitFileState.UNTRACKED, path=path)

    def _parse_entry_ignored(self, line: bytes) -> GitFileEntry:
        path = line[2:].decode("utf-8", errors="replace")
        return GitFileEntry(state=GitFileState.IGNORED, path=path)

    def _parse_entry_unknown(self, line: bytes) -> GitFileEntry:
        return GitFileEntry(state=GitFileState.UNKNOWN, raw=line.decode("utf-8", errors="replace"))


def get_git_file_entries(
    target_dir: Path, depth: int = 0, excluded_subpaths: Set[Path] | None = None
) -> Iterable[GitFileEntry]:
    """
    return:
        Iterable[dict[
            "path": file path relative to git root,
            ...
        ]]
    """

    return GitPorcelainParser(
        get_git_root_porcelain_z(), target_dir, depth, excluded_subpaths
    ).parse()
