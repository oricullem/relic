import os
import subprocess  # noqa: S404
from collections.abc import Generator
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

from relic.config import init_from_default


@pytest.fixture
def patch_and_chdir(tmp_path: Path) -> Generator[Path, None, None]:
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
            yield tmp_path

        finally:
            os.chdir(original_cwd)


@pytest.fixture
def set_test_env(patch_and_chdir: Path) -> Path:
    init_from_default()
    return patch_and_chdir
