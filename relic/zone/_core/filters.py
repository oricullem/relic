from collections.abc import Callable
from pathlib import PurePath

from relic.core_types import Zone
from relic.utils import is_not_too_deep


def generate_zone_subpath_filter(zone: Zone) -> Callable[[PurePath], bool]:

    def combined_filter_fn(path: PurePath) -> bool:
        is_excluded = any(path.is_relative_to(p) for p in zone.excluded_subpaths)
        return is_not_too_deep(path, zone.depth) and not is_excluded

    return combined_filter_fn
