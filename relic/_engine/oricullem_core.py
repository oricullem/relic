from collections import defaultdict
from typing import Any

from relic.config import get_config
from relic.core_types import Zone
from relic.error_types import RelicError

from .access_points.keeper import KeeperAccessPoint
from .dispatcher import ActionDispatcher, ImmediateDispatcher
from .executors.registry import executor_registry

AccessPointUnion = KeeperAccessPoint


class Oricullem:

    def __init__(self) -> None:
        self._access_points: dict[str, dict[Any, AccessPointUnion]] = defaultdict(dict)

    @property
    def dispatcher(self) -> ActionDispatcher:
        if not hasattr(self, "_dispatcher"):
            self._set_dispatcher()
        return self._dispatcher

    def _set_dispatcher(self) -> None:
        config = get_config()
        executor_pool = executor_registry.get_pool(config.record_backend, config.mode)
        self._dispatcher = ImmediateDispatcher(executor_pool)

    def get_access_point(self, role_name: str, zone: Zone | None = None) -> AccessPointUnion:
        match role_name:
            case "keeper":
                if zone is None:
                    raise RelicError(
                        "zone argument must be given when " "getting access point of type `keeper`"
                    )
                ap = self._access_points["keeper"].get(zone)
                if ap is None:
                    ap = KeeperAccessPoint(self.dispatcher)
                    self._access_points["keeper"][zone] = ap
                return ap

            case _:
                raise RelicError(f"Got wrong role name `{role_name}`")
