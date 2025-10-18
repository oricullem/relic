import os
import shutil
from pathlib import Path, PurePath
from typing import Any

import pytest
import yaml
from git import Repo

from relic.chapter.frontdesk import ZoneCoordinator
from relic.config import get_config
from relic.core_types import Construct, Relic, RelicMetadata
from relic.error_types import ValidationError
from relic.zone._core.keepers import RelicKeeper
from relic.zone._core.warden import ZoneWarden


def test_registerability(simple_repo_with_toml: Path, keeper_types: type[RelicKeeper]) -> None:

    zone = get_config().zones[0]
    warden = ZoneWarden(zone, keeper_types(zone))

    site = PurePath("src/model/model1.pt")
    construct_name = "new_model_type"
    version = "v1"
    note = "initial try"
    metadata = warden.register(site, construct_name, version, note)
    construct_name = metadata.construct_name

    # test

    construct_site = zone.zone_site / zone.station_name / (construct_name + ".yaml")
    abs_construct_path = warden.keeper.root_dir / construct_site

    construct_dict = yaml.safe_load(abs_construct_path.read_text())
    construct = Construct.from_dict(construct_dict)
    relic: Relic = construct.records[-1]

    assert relic.relic_version == metadata.relic.relic_version
    assert relic.latest_site == metadata.relic.latest_site
    assert relic.notes == metadata.relic.notes


def test_raise_when_duplicate_files_are_staged(simple_repo_toml_record: dict[str, Any]) -> None:
    config = get_config()

    metadata: RelicMetadata = simple_repo_toml_record["metadata"]
    station_site = metadata.zone_site / config.default_station_name
    construct_path = config.root / station_site / f"{metadata.construct_name}.yaml"

    warden = ZoneCoordinator(metadata.zone_site).warden

    # test untracked duplicate

    model_dir = PurePath("src/model")
    shutil.copy(model_dir / "model1.pt", model_dir / "model2.pt")
    warden.update()

    construct_yaml = yaml.safe_load(construct_path.read_text())
    assert construct_yaml["records"][0]["latest_site"] == metadata.relic.latest_site

    # test commited duplicate

    repo = Repo(config.root)
    repo.index.add(model_dir / "model2.pt")
    repo.index.commit("commit2")
    with pytest.raises(ValidationError):
        warden.update()

    construct_yaml = yaml.safe_load(construct_path.read_text())
    assert construct_yaml["records"][0]["latest_site"] == metadata.relic.latest_site


def test_updatability_when_deleted(
    simple_repo_toml_record: dict[str, Any], keeper_types: type[RelicKeeper]
) -> None:

    zone = get_config().zones[0]
    metadata: RelicMetadata = simple_repo_toml_record["metadata"]
    fingerprint = metadata.relic.registered_relic_fingerprint

    warden = ZoneWarden(zone, keeper_types(zone))
    assert warden.keeper.has_record(fingerprint)

    os.remove("src/model/model1.pt")
    warden.update()


def test_updatability_when_renamed(
    simple_repo_toml_record: dict[str, Any], keeper_types: type[RelicKeeper]
) -> None:

    repo_path: Path = simple_repo_toml_record["repo_path"]
    zone = get_config().zones[0]
    metadata: RelicMetadata = simple_repo_toml_record["metadata"]

    fingerprint = metadata.relic.registered_relic_fingerprint

    warden = ZoneWarden(zone, keeper_types(zone))
    assert warden.keeper.has_record(fingerprint)

    latest_site = "src/model/model2.pt"
    os.rename("src/model/model1.pt", latest_site)
    repo = Repo.init(repo_path)
    repo.index.add(latest_site)
    repo.index.commit("commit2")
    warden.update()

    warden = ZoneWarden(zone, keeper_types(zone))
    record = warden.keeper.find_record(fingerprint)

    assert record is not None
    assert record.relic.latest_site == latest_site


def test_list_construct_names(
    simple_repo_toml_record: dict[str, Any], keeper_types: type[RelicKeeper]
) -> None:

    zone = get_config().zones[0]
    warden = ZoneWarden(zone, keeper_types(zone))
    construct_names = warden.get_construct_names()

    assert list(construct_names) == ["new_model_type"]


def test_getting_last_record_right(
    simple_repo_toml_record: dict[str, Any], keeper_types: type[RelicKeeper]
) -> None:

    zone = get_config().zones[0]
    repo_path = simple_repo_toml_record["repo_path"]
    construct_name = simple_repo_toml_record["construct_name"]

    new_model_site = Path("src/model/model2.pt")
    # new_model_site.write_text("from torch import nn")
    new_model_site.write_text("import numpy")

    repo = Repo.init(repo_path)
    repo.index.add(new_model_site)
    repo.index.commit("commit2")

    warden = ZoneWarden(zone, keeper_types(zone))
    warden.register(new_model_site, construct_name, "v2", "second version")

    warden = ZoneWarden(zone, keeper_types(zone))
    record = warden.get_latest_record(construct_name)

    assert record is not None
    assert record.relic.relic_version == "v2"
