from collections.abc import Callable
from functools import wraps
from pathlib import Path, PurePath
from typing import Literal, ParamSpec, TypeAlias

from relic.core_types import RelicMetadata, Zone
from relic.error_types import RelicError, ValidationError
from relic.utils import is_not_too_deep

PS = ParamSpec("PS")
TrueOrError: TypeAlias = Literal[True] | RelicError


class AddRaiseOption:
    """
    Either give a static error in constructor, or return error when the
    statement if false.
    """

    def __init__(self, error_proto: ValidationError | str | None = None) -> None:
        self.error_proto = error_proto

    def get_error(self, fn: Callable[..., bool | RelicError]) -> RelicError:
        if isinstance(self.error_proto, RelicError):
            error = self.error_proto
        elif isinstance(self.error_proto, str):
            error = ValidationError(None, self.error_proto)
        else:
            error = ValidationError(None, f"raised by examine function `{fn.__name__}`")

        return error

    def __call__(self, fn: Callable[PS, bool | RelicError]) -> Callable[..., bool]:

        @wraps(fn)
        def wrapped(*args: PS.args, **kwargs: PS.kwargs) -> bool:
            raising = kwargs.pop("raising", False)
            result = fn(*args, **kwargs)
            if raising:
                if isinstance(result, Exception):
                    raise result
                elif not result:
                    raise self.get_error(fn)
            elif isinstance(result, Exception):
                return False
            return result

        return wrapped


class RelicExaminer:
    @staticmethod
    @AddRaiseOption()
    def check_relic_ownership(metadata: RelicMetadata, zone: Zone) -> TrueOrError:
        valid = metadata.zone_site == zone.zone_site

        if not valid:
            return ValidationError(metadata.zone_site, f"Invalid ownership of record `{metadata}`")

        return valid

    @classmethod
    @AddRaiseOption()
    def is_file_registerable(
        cls, file_site: PurePath, zone: Zone, root_dir: Path
    ) -> bool | ValidationError:

        if not (root_dir / file_site).exists():
            return ValidationError(file_site, "file not existed")

        return cls.is_site_in_zone(file_site, zone)

    @staticmethod
    @AddRaiseOption()
    def is_site_in_zone(file_site: PurePath, zone: Zone) -> TrueOrError:

        is_site_in_zone = (
            file_site.is_relative_to(zone.zone_site)  # is_subpath
            and not any(file_site.is_relative_to(p) for p in zone.excluded_subpaths)  # is_excluded
            and is_not_too_deep(file_site, zone.depth)
        )

        if not is_site_in_zone:
            return ValidationError(
                file_site,
                "file is not in zone",
                "make sure the file is not excluded by the zone and is not too deep",
            )

        return is_site_in_zone
