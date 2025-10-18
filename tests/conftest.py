import os
import subprocess  # noqa: S404
from collections.abc import Generator
from pathlib import Path, PurePath
from typing import Any
from unittest.mock import patch

import pytest
from git import Repo

from relic.config import get_config, init_from_default
from relic.core_types import Zone
from relic.zone import ZoneWarden
from relic.zone._core.keepers import LinearRelicKeeper
from relic.zone._core.keepers.linear import SimpleLinearRelicKeeper
from tests.utils import temporary_config_toml


@pytest.fixture
def patch_config_and_chdir(tmp_path: Path) -> Generator[Path, None, None]:
    """
    Patch subprocess.run and chdir into tmp_path automatically.
    Return recorded subprocess calls.
    """
    original_cwd = os.getcwd()
    original_run = subprocess.run
    calls = []

    for key in list(os.environ):
        if key.startswith("GIT_"):
            os.environ.pop(key, None)

    def custom_run(*args: Any, **kwargs: Any) -> subprocess.CompletedProcess[Any]:
        if "cwd" not in kwargs or kwargs["cwd"] is None:
            kwargs["cwd"] = tmp_path
        assert kwargs["cwd"] == tmp_path, f"Expected cwd to be {tmp_path}, got {kwargs.get('cwd')}"
        calls.append((args, kwargs))
        return original_run(*args, **kwargs)

    with patch("relic._git.runners.subprocess.run", side_effect=custom_run):
        try:
            os.chdir(tmp_path)
            init_from_default()
            yield tmp_path

        finally:
            os.chdir(original_cwd)


@pytest.fixture
def fake_a_simple_nested_repo(patch_config_and_chdir: Path) -> Path:
    """
    tmp_path
      └ src
          |- model
          |   └ model1.pt
          └ config.yaml
    """

    # prepare git env
    repo_path = patch_config_and_chdir
    repo = Repo.init(repo_path)

    with repo.config_writer() as git_config:
        git_config.set_value("user", "name", "Your Name")
        git_config.set_value("user", "email", "your.email@example.com")

    src_dir = repo_path / "src"
    src_dir.mkdir(parents=True, exist_ok=True)
    config_file = src_dir / "config.yaml"
    config_file.write_text("lr=0.01")

    model_dir = src_dir / "model"
    model_dir.mkdir(parents=True, exist_ok=True)

    model_file = model_dir / "model1.pt"
    model_file.write_text("from torch import nn")

    repo.index.add([str(config_file), str(model_file)])
    repo.index.commit("commit1")

    return repo_path


@pytest.fixture
def nested_repo_with_toml(
    fake_a_simple_nested_repo: Path,
) -> Generator[dict[str, Any], None, None]:

    repo_path = fake_a_simple_nested_repo

    toml_content = """
        [tool.relic]
        zones = ["src"]
        default_station = ".model_records"
    """
    (repo_path / "pyproject.toml").write_text(toml_content)

    with temporary_config_toml():
        config = get_config()
        zones = list(config.zones)
        default_station_name = config.default_station_name
        zone = zones[0]
        keeper = SimpleLinearRelicKeeper(zone)

        yield {
            "repo_path": repo_path,
            "zones": zones,
            "default_station_name": default_station_name,
            "keeper": keeper,
        }


@pytest.fixture
def nested_repo_toml_record(nested_repo_with_toml: dict[str, Any]) -> dict[str, Any]:

    zone: Zone = nested_repo_with_toml["zones"][0]
    keeper: LinearRelicKeeper = nested_repo_with_toml["keeper"]

    warden = ZoneWarden(zone, keeper)

    site = PurePath("src/model/model1.pt")
    construct_name = "new_model_type"
    version = "v1"
    note = "initial try"
    metadata = warden.register(site, construct_name, version, note)

    return nested_repo_with_toml | {"warden": warden, "metadata": metadata}
