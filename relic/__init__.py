from .config._config import init_from_default

__version__ = "0.2.0-archived"


try:
    init_from_default()
except RuntimeError:
    pass
