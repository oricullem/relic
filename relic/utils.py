from collections.abc import Iterable
from pathlib import Path


def filter_subpaths_of_target_dir(paths: Iterable[Path], target_dir: Path) -> set[Path]:
    paths = set(paths)
    no_selfs = paths.difference([target_dir])
    return {p.relative_to(target_dir) for p in no_selfs if p.is_relative_to(target_dir)}
