from pathlib import PurePath

from relic.core_types import Zone

from ..actions import NewRecord
from ..engine_types import ExecutionResult, PureEffect
from .base import Executor


class YAML(Executor[NewRecord, None]):

    @staticmethod
    def _get_construct_site(zone: Zone, construct_name: str) -> PurePath:
        station_site = zone.zone_site / zone.station_name
        file_name = construct_name + ".yaml"
        construct_site = station_site / file_name
        return construct_site

    def execute(self, action: NewRecord) -> ExecutionResult[None]:
        construct_site = self._get_construct_site(action.zone, action.construct_name)

        effect = PureEffect(
            action,
            f"new record of relic `{action.record.latest_site}` "
            f"in `{construct_site.as_posix()}` ",
        )

        return ExecutionResult(effect)
