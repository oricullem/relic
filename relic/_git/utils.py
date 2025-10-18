import hashlib
from pathlib import Path, PurePath


def get_file_hash(site: PurePath, git_root_dir: Path) -> str:
    path = git_root_dir / site
    return hashlib.sha256(path.read_bytes()).hexdigest()
