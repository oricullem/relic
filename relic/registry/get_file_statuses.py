import hashlib
from collections.abc import Iterable, Iterator
from pathlib import Path

from ..config import get_config, get_default_unit_subdir, get_zone_dirs
from ..core_types import CheckStatus, FileCheckResult, TrackedUnit
from ..git import (
    get_clean_file_paths,
    get_git_file_entries,
    get_git_head_file_bytes,
    get_git_root,
)
from ..git.git_types import GitFileEntry, GitFileState
from ..utils import filter_subpaths_of_target_dir
from ._utils import get_file_hash, get_zone_units


def analyze_git_entry(
    entry: GitFileEntry,
    zone_dir: Path,
    registered_file_hashes: set[str],
    zone_units: dict[str, TrackedUnit],
) -> FileCheckResult | None:

    if not entry.path:
        return None

    check_result = FileCheckResult(
        zone_units=zone_units,
        zone_dir=zone_dir,
        path=entry.path,
        check_status=CheckStatus.PENDING,
    )

    if entry.state == GitFileState.UNTRACKED:
        check_result.update(CheckStatus.UNTRACKED, False)

    elif entry.state == GitFileState.RENAMED:
        if entry.score == "R100":
            if entry.orig_path:
                file_hash = hashlib.sha256(get_git_head_file_bytes(entry.orig_path)).hexdigest()

                if file_hash in registered_file_hashes:
                    # Cannot be registered manually;
                    # records will be updated automatically by pre-commit
                    check_result.update(CheckStatus.RENAMED_REGISTERED, False)
                else:
                    check_result.update(CheckStatus.RENAMED, True, file_hash)
        else:
            check_result.update(CheckStatus.RENAMED_DIRTY, False)

    elif entry.state == GitFileState.UNKNOWN:
        check_result.update(CheckStatus.UNKNOWN, False)

    else:
        check_result.update(CheckStatus.DIRTY, False)

    return check_result


def main(
    zone_dirs: Iterable[Path] | None = None,
    unit_subdir: str | None = None,
    depth: int | None = None,
) -> Iterable[FileCheckResult]:

    config = get_config()

    if zone_dirs is None:
        zone_dirs = get_zone_dirs()
    if unit_subdir is None:
        unit_subdir = get_default_unit_subdir()
    if depth is None:
        depth = config.default_depth

    print(f"{depth=}")
    git_root = get_git_root()

    # Collect all modules from all directories for user selection

    registerables: list[FileCheckResult] = []
    for zone_dir in zone_dirs:

        excluded_subpaths = filter_subpaths_of_target_dir(zone_dirs, zone_dir) | {Path(unit_subdir)}
        abs_unit_subdir = git_root / zone_dir / unit_subdir

        # usage: zone_units[registered_file_name_without_extension] -> zone_unit
        zone_units: dict[str, TrackedUnit] = get_zone_units(abs_unit_subdir)
        registered_file_hashes: set[str] = set(
            [
                record.registered_file_hash
                for content in zone_units.values()
                for record in content.records
            ]
        )

        file_entries: Iterable[GitFileEntry] = get_git_file_entries(
            zone_dir, depth, excluded_subpaths
        )
        for entry in file_entries:
            check_result = analyze_git_entry(entry, zone_dir, registered_file_hashes, zone_units)
            if check_result:
                registerables.append(check_result)

        dirty_file_iter: Iterator[str | None] = map(lambda entry: entry.path, file_entries)
        dirty_file_paths: set[str] = set(path for path in dirty_file_iter if path is not None)

        clean_paths: Iterator[str] = get_clean_file_paths(
            zone_dir, dirty_file_paths, depth, excluded_subpaths
        )

        for clean_path in clean_paths:

            check_result = FileCheckResult(
                zone_units=zone_units,
                zone_dir=zone_dir,
                path=clean_path,
                check_status=CheckStatus.PENDING,
            )

            file_hash = get_file_hash(Path(clean_path))
            if file_hash in registered_file_hashes:
                check_result.update(CheckStatus.REGISTERED, False)
            else:
                check_result.update(CheckStatus.UNREGISTERED, True, file_hash)

            registerables.append(check_result)

    return registerables


if __name__ == "__main__":
    main(get_zone_dirs(), get_default_unit_subdir())
