from relic.config import get_config
from relic.core_types import Zone
from relic.error_types import ParsingError

from .._core.warden import ZoneWarden
from .factories import KeeperFactory


def build_warden_from_config(zone: Zone) -> ZoneWarden:
    backend = get_config().backend

    if not isinstance(backend, str):
        raise ParsingError("Can't get config `backend`")

    keeper = KeeperFactory.instantiate(backend, {"zone": zone})
    return ZoneWarden(zone, keeper)
