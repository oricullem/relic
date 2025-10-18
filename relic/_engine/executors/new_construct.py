from pathlib import PurePath

import yaml

from relic.config import get_config
from relic.core_types import Construct, Zone

from ..actions import NewConstruct
from ..engine_types import ExecutionResult, SideEffect
from .base import Executor


class YAML(Executor[NewConstruct, Construct]):
    def get_station_site(self, zone: Zone) -> PurePath:
        return zone.zone_site / zone.station_name

    def prepare_new_construct(self) -> Construct:
        return Construct()


class YAMLDry(YAML):

    def execute(self, action: NewConstruct) -> ExecutionResult[Construct]:
        station_site = self.get_station_site(action.zone)
        file_name = action.construct_name + ".yaml"

        effect = SideEffect(
            action, f"write new construct in file `{(station_site / file_name).as_posix()}`"
        )

        return ExecutionResult(effect, self.prepare_new_construct())


class YAMLReal(YAML):

    def execute(self, action: NewConstruct) -> ExecutionResult[Construct]:

        station_site = self.get_station_site(action.zone)
        station_dir = get_config().root / station_site
        station_dir.mkdir(parents=True, exist_ok=True)

        construct = self.prepare_new_construct()

        file_name = action.construct_name + ".yaml"
        text = yaml.safe_dump(construct.to_dict())
        (station_dir / file_name).write_text(text)

        effect = SideEffect(
            action, f"write new construct in file `{(station_site / file_name).as_posix()}`"
        )

        return ExecutionResult(effect, construct)
