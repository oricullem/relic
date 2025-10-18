from typing import Any

import yaml

from relic.core_types import Relic, RelicMetadata, Zone
from relic.zone._core.keepers import YamlRelicKeeper
from relic.zone._core.zone_types import Construct


def test_yaml_linear_keeper_updatability(simple_nested_repo_toml_record: dict[str, Any]) -> None:
    zone: Zone = simple_nested_repo_toml_record["zones"][0]
    keeper: YamlRelicKeeper = simple_nested_repo_toml_record["keeper"]
    metadata: RelicMetadata = simple_nested_repo_toml_record["metadata"]
    assert keeper.has_record(metadata.relic.registered_relic_fingerprint)

    latest_site = "a/b/c/d"
    latest_available_commit = "abc1234"
    updated_metadata = metadata.update(latest_site, latest_available_commit)
    keeper.update([updated_metadata]).record()

    construct_site = zone.zone_site / zone.station_name / (metadata.construct_name + ".yaml")
    abs_construct_path = keeper.root_dir / construct_site

    construct_dict = yaml.safe_load(abs_construct_path.read_text())
    construct = Construct.from_dict(construct_dict)
    relic: Relic = construct.records[0]

    assert relic.latest_site == latest_site
    assert relic.latest_available_commit == latest_available_commit
