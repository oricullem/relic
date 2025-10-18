from dataclasses import dataclass

from ..dispatcher import ActionDispatcher


@dataclass
class AccessPoint:
    """
    An AccessPoint translates user-level requests into environment-independent `Action`s.
    It may optionally maintain a local queue for batching actions before dispatching them.

    AccessPoints must remain independent of global states such as configuration or runtime mode.
    All execution logic is delegated to the injected `ActionDispatcher`.

    When ready, actions can be submitted via `self._dispatcher.dispatch()` or
    `self._dispatcher.batch_dispatch()`. The dispatcher determines the actual
    scheduling and execution strategy (e.g., immediate execution or global queuing),
    but must preserve the ordering of submitted actions from the AccessPoint's perspective.
    """

    _dispatcher: ActionDispatcher
