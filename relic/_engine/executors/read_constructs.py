import os
from collections import defaultdict

import yaml

from relic.config import get_config
from relic.core_types import Construct, Zone
from relic.error_types import AccessError

from ..actions import ReadConstructs
from ..engine_types import ExecutionResult, PureEffect
from .base import Executor


class YAML(Executor[ReadConstructs, dict[str, Construct]]):

    def _read_constructs(self, zone: Zone) -> dict[str, Construct]:

        station_dir = get_config().root / zone.zone_site / zone.station_name
        self.station_dir = station_dir

        constructs: defaultdict[str, Construct] = defaultdict(Construct)
        if not station_dir.exists():
            return constructs
        for p in station_dir.glob("*.yaml"):

            try:
                filename_without_extension = os.path.splitext(p.name)[0]
                yaml_struct = yaml.safe_load(p.read_text(encoding="utf-8"))
                constructs[filename_without_extension] = Construct.from_dict(yaml_struct)
            except Exception as e:
                raise AccessError(None, "can't read construct data", f"reading file {p}") from e

        return constructs


class YAMLDry(YAML):

    def execute(self, action: ReadConstructs) -> ExecutionResult[dict[str, Construct]]:
        constructs = self._read_constructs(action.zone)

        effect = PureEffect(action, f"read constructs in path `{self.station_dir.as_posix()}`")

        return ExecutionResult(effect, constructs)


class YAMLReal(YAML):

    def execute(self, action: ReadConstructs) -> ExecutionResult[dict[str, Construct]]:
        constructs = self._read_constructs(action.zone)

        effect = PureEffect(action, f"read constructs in path `{self.station_dir.as_posix()}`")

        return ExecutionResult(effect, constructs)
