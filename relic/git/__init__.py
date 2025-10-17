from .git_types import GitFileEntry
from .parsers import get_clean_file_paths, get_git_file_entries
from .runners import (
    get_git_head_commit_hash,
    get_git_head_file_bytes,
    get_git_root,
    get_git_root_porcelain_z,
    get_git_tracked_paths_z,
)

__all__ = [
    "GitFileEntry",
    "get_clean_file_paths",
    "get_git_file_entries",
    "get_git_head_commit_hash",
    "get_git_head_file_bytes",
    "get_git_root",
    "get_git_root_porcelain_z",
    "get_git_tracked_paths_z",
]


# import sys, inspect

# __all__ = [
#     name for name, obj in inspect.getmembers(sys.modules[__name__])
#     if not name.startswith("_")
#     and hasattr(obj, "__module__")
#     and obj.__module__ == __name__
#     and (inspect.isfunction(obj) or inspect.isclass(obj))
# ]

# del sys, inspect
