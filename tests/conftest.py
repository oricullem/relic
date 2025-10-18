from collections.abc import Generator
from pathlib import Path, PurePath
from typing import Any

import pytest

from relic.config import get_config
from relic.core_types import Zone
from relic.zone import ZoneWarden
from tests.utils import temporary_config_toml

pytest_plugins = ["tests.fixtures.utils", "tests.fixtures.git", "tests.fixtures.params"]


@pytest.fixture
def simple_repo_with_toml(
    fake_a_simple_repo: Path,
) -> Generator[Path, None, None]:

    repo_path = fake_a_simple_repo

    toml_content = """
        [tool.relic]
        zones = ["src"]
        default_station = ".model_records"
    """
    (repo_path / "pyproject.toml").write_text(toml_content)

    with temporary_config_toml():
        yield repo_path


@pytest.fixture
def simple_repo_toml_record(
    simple_repo_with_toml: Path,
) -> dict[str, Any]:

    zone: Zone = get_config().zones[0]
    warden = ZoneWarden.from_zone(zone)

    site = PurePath("src/model/model1.pt")
    construct_name = "new_model_type"
    version = "v1"
    note = "initial try"
    metadata = warden.register(site, construct_name, version, note)

    return {
        "repo_path": simple_repo_with_toml,
        "warden": warden,
        "metadata": metadata,
        "construct_name": construct_name,
    }
