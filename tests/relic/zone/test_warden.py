from typing import Any

import yaml

from relic.core_types import Relic, RelicMetadata, Zone
from relic.zone._core.keepers import RelicKeeper
from relic.zone._core.zone_types import Construct


def test_file_registerability(simple_nested_repo_toml_record: dict[str, Any]) -> None:

    zone: Zone = simple_nested_repo_toml_record["zones"][0]
    keeper: RelicKeeper = simple_nested_repo_toml_record["keeper"]
    metadata: RelicMetadata = simple_nested_repo_toml_record["metadata"]

    construct_name = metadata.construct_name
    version = metadata.relic.relic_version
    site = metadata.relic.latest_site
    note = metadata.relic.notes

    # test

    construct_site = zone.zone_site / zone.station_name / (construct_name + ".yaml")
    abs_construct_path = keeper.root_dir / construct_site

    construct_dict = yaml.safe_load(abs_construct_path.read_text())
    construct = Construct.from_dict(construct_dict)
    relic: Relic = construct.records[-1]

    assert relic.relic_version == version
    assert relic.latest_site == site
    assert relic.notes == note
