from relic.config import _add_config_listener

from .oricullem_core import Oricullem

oricullem = Oricullem()
_add_config_listener(oricullem._set_dispatcher)
