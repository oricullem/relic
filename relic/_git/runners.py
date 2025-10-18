import re
import subprocess  # noqa: S404
from pathlib import Path
from shutil import which

_GIT = which("git")
if _GIT is None:
    raise RuntimeError("git not found in PATH")
GIT: str = _GIT


def get_git_root() -> Path:
    result = subprocess.run(  # noqa: S603
        [GIT, "rev-parse", "--show-toplevel"], capture_output=True, text=True
    )
    return Path(result.stdout.strip())


def get_git_head_commit_hash() -> str:
    result = subprocess.run(  # noqa: S603
        [GIT, "rev-parse", "HEAD"], capture_output=True, text=True
    )
    return result.stdout.strip()


def get_git_head_file_bytes(file_path: Path) -> bytes:

    file_path_str = file_path.as_posix()

    if not re.fullmatch(r"[a-zA-Z0-9_/\.\-]+", file_path_str):
        raise ValueError(f"Unsafe file path: {file_path_str}")

    result = subprocess.run(  # noqa: S603
        [GIT, "show", f"HEAD:{file_path_str}"],
        capture_output=True,
        text=False,
        check=True,
    )
    return result.stdout


def get_git_tracked_paths_z(target_dir: Path) -> bytes:
    """
    returning \\0 seperated bytes
    """
    target_dir_str = target_dir.as_posix()

    if not re.fullmatch(r"[a-zA-Z0-9_/\.\-]+", target_dir_str):
        raise ValueError(f"Unsafe file path: {target_dir_str}")

    file_paths = subprocess.run(  # noqa: S603
        [GIT, "ls-files", "--full-name", "-z", target_dir_str],
        capture_output=True,
        text=False,
        check=True,
    ).stdout

    return file_paths


def get_git_root_status_z(root_dir: Path) -> bytes:

    # We can't limit the scope here to a subdirectory;
    # we have to run the command from the Git root instead.
    #
    # Reason 1: if a renamed file's source and target are not both within the scope,
    # Git will report it as an "added" file instead of a "renamed" one.
    #
    # Reason 2: if we run Git from within a subdirectory, Git will output relative paths.
    # That breaks our depth calculation, which expects paths relative to the project root.
    #
    # To ensure consistency, we only filter entries by `target_dir` after collecting all results.
    return subprocess.run(  # noqa: S603
        [
            GIT,
            "status",
            "--porcelain=v2",
            "-z",
            "--untracked-files=all",
            root_dir.as_posix(),
        ],
        capture_output=True,
        text=False,
        check=True,
    ).stdout
