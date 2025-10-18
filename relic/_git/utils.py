import hashlib
from pathlib import PurePath

from .._git.runners import get_git_root


def get_file_hash(path: PurePath) -> str:
    path = get_git_root() / path
    return hashlib.sha256(path.read_bytes()).hexdigest()
