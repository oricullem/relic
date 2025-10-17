import hashlib
import os
from pathlib import Path

import yaml
from dacite import from_dict

from ..core_types import TrackedUnit
from ..git.runners import get_git_root


def get_zone_units(unit_subdir: Path) -> dict[str, TrackedUnit]:
    """
    return: dict[unit_name, zone_unit]
    """
    zone_units: dict[str, TrackedUnit] = {}
    if not unit_subdir.exists():
        return zone_units
    for p in unit_subdir.glob("*.yaml"):
        try:
            filename_without_extension = os.path.splitext(p.name)[0]
            yaml_struct = yaml.safe_load(p.read_text(encoding="utf-8"))
            zone_units[filename_without_extension] = from_dict(TrackedUnit, yaml_struct)
        except Exception as e:
            print(e)
            continue
    return zone_units


def get_file_hash(path: Path) -> str:
    path = get_git_root() / path
    return hashlib.sha256(path.read_bytes()).hexdigest()
