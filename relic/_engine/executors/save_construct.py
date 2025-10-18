import yaml

from relic.config import get_config

from ..actions import SaveConstruct
from ..engine_types import ExecutionResult, SideEffect
from .base import Executor


class YAMLDry(Executor[SaveConstruct, None]):

    def execute(self, action: SaveConstruct) -> ExecutionResult[None]:
        station_site = action.zone.zone_site / action.zone.station_name
        file_name = action.construct_name + ".yaml"
        effect = SideEffect(
            action, f"save construct in file `{(station_site / file_name).as_posix()}`"
        )

        return ExecutionResult(effect)


class YAMLReal(Executor[SaveConstruct, None]):

    def execute(self, action: SaveConstruct) -> ExecutionResult[None]:

        station_site = action.zone.zone_site / action.zone.station_name
        station_dir = get_config().root / station_site
        station_dir.mkdir(parents=True, exist_ok=True)

        file_name = action.construct_name + ".yaml"
        text = yaml.safe_dump(action.construct.to_dict())
        (station_dir / file_name).write_text(text)

        effect = SideEffect(
            action, f"save construct in file `{(station_site / file_name).as_posix()}`"
        )

        return ExecutionResult(effect)
