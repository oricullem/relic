from relic._git import get_git_root

git_root = get_git_root().as_posix()

DEFAULT_CONFIG = {
    "default_station": ".zone_station",
    "zones": [git_root],
    "default_depth": -1,
    "backend": "yaml",
}
