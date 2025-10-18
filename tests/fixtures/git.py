from pathlib import Path

import pytest
from git import Repo


@pytest.fixture
def fake_a_simple_repo(set_test_env: Path) -> Path:
    """
    tmp_path
      └ src
          |- model
          |   └ model1.pt
          └ config.yaml
    """

    # prepare git env
    repo_path = set_test_env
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
