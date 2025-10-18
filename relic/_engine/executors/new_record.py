import yaml

from relic.config import get_config
from relic.core_types import Construct, RecordOrdering
from relic.error_types import AccessError

from ..actions import NewRecord
from ..engine_types import ExecutionResult, SideEffect
from .base import Executor


class YAML(Executor[NewRecord, None]):

    def _read_construct(self, action: NewRecord) -> Construct:
        station_site = action.zone.zone_site / action.zone.station_name
        file_name = action.construct_name + ".yaml"
        construct_site = station_site / file_name
        self.construct_site = construct_site
        construct_dir = get_config().root / construct_site
        self.construct_dir = construct_dir

        if not construct_dir.exists():
            raise AccessError(
                action.zone.zone_site,
                "yaml file deos not exist",
                "Create construct file with NewConstruct action first.",
            )

        try:
            yaml_struct = yaml.safe_load(construct_dir.read_text(encoding="utf-8"))
            construct = Construct.from_dict(yaml_struct)
        except Exception as e:
            raise AccessError(
                None, "can't read construct data", f"can't parse file `{construct_dir}`"
            ) from e

        return construct


class YAMLDry(YAML):

    def execute(self, action: NewRecord) -> ExecutionResult[None]:
        construct = self._read_construct(action)

        effect = SideEffect(
            action,
            f"write new record of relic `{action.record.latest_site}` "
            f"in `{self.construct_site.as_posix()}` "
            f"at position {len(construct.records) + 1}",
        )

        return ExecutionResult(effect)


class YAMLReal(YAML):

    def execute(self, action: NewRecord) -> ExecutionResult[None]:
        construct = self._read_construct(action)

        records = construct.records
        if construct.record_ordering == RecordOrdering.NEWEST_FIRST:
            records.insert(0, action.record)
        else:
            records.append(action.record)

        text = yaml.safe_dump(construct.to_dict())
        self.construct_dir.write_text(text)

        effect = SideEffect(
            action,
            f"write new record of relic `{action.record.latest_site}` "
            f"in `{self.construct_site.as_posix()}` "
            f"at position {len(construct.records)}",
        )

        return ExecutionResult(effect)
