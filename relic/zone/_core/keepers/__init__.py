from enum import Enum

from .bases import LinearRelicKeeper, RelicKeeper
from .linear import SimpleLinearRelicKeeper


class Keepers(Enum):
    ALL = [SimpleLinearRelicKeeper]


__all__ = ["RelicKeeper", "LinearRelicKeeper", "Keepers"]
