from .config._config import init_from_default

__version__ = "0.1.0-dev"


try:
    init_from_default()
except RuntimeError:
    pass
