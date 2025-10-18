from collections.abc import Iterable, Iterator, Sequence
from pathlib import PurePath

from .git_types import GitFileState, GitStatusEntry


def split_z(raw_bytes: bytes) -> Iterable[bytes]:

    stripped = raw_bytes.strip(b"\x00")
    if not stripped:
        return []
    return stripped.split(b"\x00")


class GitPorcelainParser:
    def __init__(self, porcelain_z: bytes):
        self.raw = porcelain_z

    def parse(self) -> Iterable[GitStatusEntry]:

        # Parse the output of `git status --porcelain=v2 -z`.
        #
        # Each entry is separated by null bytes.
        # - Lines starting with "1" represent single-file changes and occupy one line.
        # - Lines starting with "2" (renamed or copied files) occupy two lines:
        # the first line contains the status and path,
        # the second line contains the original path.
        entries = split_z(self.raw)

        return self._parse_status_entries(list(entries))

    def _parse_status_entries(self, entries: Sequence[bytes]) -> Iterator[GitStatusEntry]:
        i = 0
        while i < len(entries):
            line = entries[i]
            if line.startswith(b"1 "):
                yield self._parse_entry_1(line)
                i += 1
            elif line.startswith(b"2 "):
                if i + 1 >= len(entries):
                    raise ValueError("Incomplete '2 ' entry")
                yield self._parse_entry_2(entries[i], entries[i + 1])
                i += 2
            elif line.startswith(b"? "):
                yield self._parse_entry_untracked(line)
                i += 1
            elif line.startswith(b"! "):
                yield self._parse_entry_ignored(line)
                i += 1
            else:
                yield self._parse_entry_unknown(line)
                i += 1

    def _parse_entry_1(self, line: bytes) -> GitStatusEntry:
        parts = line.split(b" ", 8)
        if len(parts) < 9:
            raise ValueError(f"Incomplete '1 ' entry: {line!r}")
        _, xy, *_rest, site_bytes = parts
        x, y = tuple(xy.decode())
        site = PurePath(site_bytes.decode("utf-8", errors="replace"))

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

        return GitStatusEntry(state=state, site=site)

    def _parse_entry_2(self, line: bytes, next_line: bytes) -> GitStatusEntry:
        parts = line.split(b" ", 9)
        if len(parts) < 10:
            raise ValueError(f"Incomplete '2 ' entry fields: {line!r} {next_line!r}")
        _, xy, *_rest, score_bytes, site_bytes = parts
        x, _ = tuple(xy.decode())
        site = PurePath(site_bytes.decode("utf-8", errors="replace"))
        orig_site = PurePath(next_line.decode("utf-8", errors="replace"))
        state = (
            GitFileState.RENAMED
            if x == "R"
            else GitFileState.COPIED if x == "C" else GitFileState.UNKNOWN
        )
        return GitStatusEntry(
            state=state, score=score_bytes.decode(), orig_site=orig_site, site=site
        )

    def _parse_entry_untracked(self, line: bytes) -> GitStatusEntry:
        site_str = line[2:].decode("utf-8", errors="replace")
        return GitStatusEntry(state=GitFileState.UNTRACKED, site=PurePath(site_str))

    def _parse_entry_ignored(self, line: bytes) -> GitStatusEntry:
        site_str = line[2:].decode("utf-8", errors="replace")
        return GitStatusEntry(state=GitFileState.IGNORED, site=PurePath(site_str))

    def _parse_entry_unknown(self, line: bytes) -> GitStatusEntry:
        return GitStatusEntry(
            state=GitFileState.UNKNOWN, raw=line.decode("utf-8", errors="replace")
        )
