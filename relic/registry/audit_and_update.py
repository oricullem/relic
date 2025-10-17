import hashlib
from collections import OrderedDict
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path

import yaml

from ..config import get_config, get_default_unit_subdir, get_zone_dirs
from ..core_types import RecordMetadata, TrackedUnit, ZoneAudit, ZoneContext
from ..git import (
    get_clean_file_paths,
    get_git_file_entries,
    get_git_head_commit_hash,
    get_git_head_file_bytes,
    get_git_root,
)
from ..git.git_types import GitFileEntry, GitFileState
from ..utils import filter_subpaths_of_target_dir
from ._utils import get_file_hash, get_zone_units


class ZoneManager:
    def __init__(self, git_root: Path, zone_dirs: Iterable[Path], unit_subdir: str):
        self.git_root = git_root
        self.zone_dirs = zone_dirs
        self.unit_subdir = unit_subdir
        self.module_registries: OrderedDict[Path, ZoneContext] = OrderedDict()

        for zone_dir in zone_dirs:
            abs_unit_subdir = self.git_root / zone_dir / unit_subdir
            zone_units: dict[str, TrackedUnit] = get_zone_units(abs_unit_subdir)
            self.module_registries[zone_dir] = ZoneContext(zone_units, zone_dir)

    def audit(self, target_commit_hash: str, depth: int = -1) -> ZoneAudit:
        registerables: list[Path] = []
        updatables: list[RecordMetadata] = []
        for zone_dir in self.zone_dirs:
            excluded_subpaths = filter_subpaths_of_target_dir(self.zone_dirs, zone_dir) | {
                Path(self.unit_subdir)
            }
            metadata_index = self.module_registries[zone_dir].metadata_index
            file_entries: Iterable[GitFileEntry] = get_git_file_entries(
                zone_dir, depth, excluded_subpaths
            )

            for entry in file_entries:
                if entry.state == GitFileState.UNTRACKED:
                    continue

                elif entry.state == GitFileState.RENAMED:
                    audit = self._handle_renamed_tracked_file(
                        entry, metadata_index, target_commit_hash
                    )

                    registerables += audit["registerables"]
                    updatables += audit["updatables"]
                    continue

                # modified, deleted, staged, ...
                elif not entry.state == GitFileState.ADDED:
                    if not entry.path:
                        continue
                    file_hash = hashlib.sha256(get_git_head_file_bytes(entry.path)).hexdigest()
                    if file_hash not in metadata_index:
                        registerables.append(Path(entry.path))

            dirty_file_paths = set(entry.path for entry in file_entries if entry.path is not None)
            clean_paths = get_clean_file_paths(zone_dir, dirty_file_paths, depth, excluded_subpaths)

            for clean_path in clean_paths:
                audit = self._handle_clean_tracked_file(
                    clean_path, metadata_index, target_commit_hash
                )
                registerables += audit["registerables"]
                updatables += audit["updatables"]

        return {"registerables": registerables, "updatables": updatables}

    def _handle_renamed_tracked_file(
        self,
        entry: GitFileEntry,
        metadata_index: dict[str, RecordMetadata],
        target_commit_hash: str,
    ) -> ZoneAudit:

        if not entry.path or not entry.orig_path:
            return {"registerables": [], "updatables": []}

        file_hash = hashlib.sha256(get_git_head_file_bytes(entry.orig_path)).hexdigest()

        registerables: list[Path] = []
        updatables: list[RecordMetadata] = []
        if entry.score == "R100":
            if file_hash in metadata_index:
                record = metadata_index[file_hash].record
                updated_name = record.latest_name == entry.path
                updated_commit = record.latest_available_commit == target_commit_hash
                if not updated_name or not updated_commit:
                    updatables.append(metadata_index[file_hash] | {"new_path": entry.path})

                return {"registerables": registerables, "updatables": updatables}

        if file_hash not in metadata_index:
            registerables.append(Path(entry.path))

        return {"registerables": registerables, "updatables": updatables}

    def _handle_clean_tracked_file(
        self, path: str, metadata_index: dict[str, RecordMetadata], target_commit_hash: str
    ) -> ZoneAudit:
        file_hash = get_file_hash(Path(path))
        registerables: list[Path] = []
        updatables: list[RecordMetadata] = []
        if file_hash in metadata_index:
            record = metadata_index[file_hash].record
            if not record.latest_available_commit == target_commit_hash:
                updatables.append(metadata_index[file_hash] | {"path": path})
        else:
            registerables.append(Path(path))

        return {"registerables": registerables, "updatables": updatables}

    def update_and_flush(
        self, updatables: Iterable[RecordMetadata], target_commit_hash: str
    ) -> bool:

        units_to_overwrite: set[tuple[Path, str]] = set()

        for metadata in updatables:

            # updatable may not referencing the record linking to yaml structures,
            # find the record that's maintained by this instance
            metadata_index = self.module_registries[metadata.zone_dir].metadata_index
            self_metadata = metadata_index[metadata.record.registered_file_hash]
            record = self_metadata.record

            record.latest_available_commit = target_commit_hash
            record.latest_name = (
                metadata["new_path"] if "new_path" in metadata else metadata["path"]
            )

            units_to_overwrite.add((self_metadata.zone_dir, self_metadata.unit_name))

        for zone_dir, unit_name in units_to_overwrite:
            (self.git_root / zone_dir / self.unit_subdir / f"{unit_name}.yaml").write_text(
                yaml.dump(
                    self.module_registries[zone_dir].units[unit_name],
                    sort_keys=False,
                    allow_unicode=True,
                ),
                encoding="utf-8",
            )

        return True


def main(
    confirm_update_fn: Callable[[Sequence[RecordMetadata]], Sequence[bool] | None] | None = None,
    registerables_handler: Callable[[Iterable[str]], bool | None] | None = None,
    zone_dirs: Iterable[Path] | None = None,
    unit_subdir: str | None = None,
    depth: int | None = None,
) -> bool:
    """

    registerables_handler: you can determine the behaviors for the registerable paths, and return
        whether to abort early or not. If no handler, abort.
    Return True if the process should abort early.
    """

    config = get_config()

    if zone_dirs is None:
        zone_dirs = get_zone_dirs()
    if unit_subdir is None:
        unit_subdir = get_default_unit_subdir()
    if depth is None:
        depth = config.default_depth

    aborting = False
    git_root = get_git_root()
    head_commit_hash = get_git_head_commit_hash()
    record_manager = ZoneManager(git_root, zone_dirs, unit_subdir)
    audit: ZoneAudit = record_manager.audit(head_commit_hash, depth=depth)
    registerables, updatables = audit["registerables"], audit["updatables"]

    if confirm_update_fn:
        decision_bools: Sequence[bool] | None = confirm_update_fn(updatables)
        if decision_bools is None:
            aborting = True
        else:
            if len(decision_bools) != len(updatables):
                raise ValueError(
                    f"Expected {len(updatables)} boolean results, "
                    f"but got {len(decision_bools)} from confirm_update_fn"
                )

            filtered_updatables = (
                r for r, keep in zip(updatables, decision_bools, strict=False) if keep
            )
            record_manager.update_and_flush(filtered_updatables, head_commit_hash)

    if not registerables_handler:
        aborting = True
        return aborting

    decision: bool | None = registerables_handler(str(reg) for reg in registerables)

    aborting = aborting or (True if decision is None else decision)

    return aborting


if __name__ == "__main__":
    main()
