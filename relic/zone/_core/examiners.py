from pathlib import Path, PurePath
from typing import Self

from relic.core_types import RelicMetadata, Zone
from relic.error_types import ValidationError
from relic.utils import is_not_too_deep


class RelicExaminer:
    @staticmethod
    def check_relic_ownership(metadata: RelicMetadata, zone: Zone) -> bool:
        return metadata.zone_site == zone.zone_site

    @staticmethod
    def is_site_in_zone(path: PurePath, zone: Zone, root_dir: Path) -> bool:
        return (
            (root_dir / path).exists()
            and path.is_relative_to(zone.zone_site)  # is_subpath
            and not any(path.is_relative_to(p) for p in zone.excluded_subpaths)  # is_excluded
            and is_not_too_deep(path, zone.depth)
        )

    @classmethod
    def validate_site_in_zone(cls: type[Self], path: PurePath, zone: Zone, root_dir: Path) -> None:
        if not cls.is_site_in_zone(path, zone, root_dir):
            raise ValidationError(
                path=path,
                reason="File path is not inside the zone",
                detail=f"Expected under {root_dir}",
            )
