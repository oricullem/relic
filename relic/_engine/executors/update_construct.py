import yaml

from relic.config import get_config

from ..actions import UpdateConstruct
from ..engine_types import ExecutionResult, SideEffect
from .base import Executor


class YAMLDry(Executor[UpdateConstruct, bool]):

    def execute(self, action: UpdateConstruct) -> ExecutionResult[bool]:
        station_site = action.zone.zone_site / action.zone.station_name
        file_name = action.construct_name + ".yaml"
        effect = SideEffect(
            action, f"update construct in file `{(station_site / file_name).as_posix()}`"
        )

        return ExecutionResult(effect, True)


class YAMLReal(Executor[UpdateConstruct, bool]):

    def execute(self, action: UpdateConstruct) -> ExecutionResult[bool]:

        station_site = action.zone.zone_site / action.zone.station_name
        station_dir = get_config().root / station_site

        file_name = action.construct_name + ".yaml"
        text = yaml.safe_dump(action.construct.to_dict())
        (station_dir / file_name).write_text(text)

        effect = SideEffect(
            action, f"update construct in file `{(station_site / file_name).as_posix()}`"
        )

        return ExecutionResult(effect, True)
