from dataclasses import dataclass
from enum import Enum
from pathlib import PurePath


class GitFileState(Enum):
    ADDED = "added"
    DELETED = "deleted"
    MODIFIED = "modified"
    STAGED = "staged"
    CLEAN = "clean"
    RENAMED = "renamed"
    COPIED = "copied"
    UNTRACKED = "untracked"
    IGNORED = "ignored"
    UNKNOWN = "unknown"


@dataclass
class GitStatusEntry:
    state: GitFileState
    site: PurePath | None = None
    orig_site: PurePath | None = None
    score: str | None = None
    raw: str | None = None

    def __str__(self) -> str:
        tag = f"GitStatusEntry<state: {self.state.value}"
        if self.site:
            tag += f", path: {self.site}"
        if self.orig_site:
            tag += f", orig_path: {self.orig_site}"
        if self.raw:
            tag += f", raw: {self.raw}"
        tag += ">"
        return tag
