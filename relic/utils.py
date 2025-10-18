from collections.abc import Iterable
from pathlib import Path, PurePath


def filter_subpaths_of_target_dir(paths: Iterable[Path], target_dir: Path) -> set[PurePath]:
    """
    Params:
        paths, target_dir: paths that are already resolved, no conflicts.
    """

    target_resolved = target_dir.resolve()
    resolved_paths = {p.resolve() for p in paths}

    return {
        p.relative_to(target_resolved)
        for p in resolved_paths
        if p != target_resolved and p.is_relative_to(target_resolved)
    }


def is_not_too_deep(path: PurePath, depth: int = 0) -> bool:
    if depth < 0:
        return True
    return path.as_posix().count("/") <= depth
