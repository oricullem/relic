from dataclasses import dataclass
from enum import Enum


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
class GitFileEntry:
    state: GitFileState
    path: str | None = None
    orig_path: str | None = None
    score: str | None = None
    raw: str | None = None
