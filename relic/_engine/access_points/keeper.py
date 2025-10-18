from collections import defaultdict
from collections.abc import Iterable
from itertools import chain

from relic.core_types import Construct, RecordOrdering, Relic, Zone
from relic.error_types import RelicError

from ..actions import NewConstruct, NewRecord, ReadConstructs, UpdateConstruct
from ..dispatcher import ActionDispatcher
from ..engine_types import Action, ActionQueue
from .base import AccessPoint


class KeeperAccessPoint(AccessPoint):

    def __init__(self, dispatcher: ActionDispatcher):
        super().__init__(dispatcher)
        self._construct_queues: dict[str, ActionQueue] = defaultdict(ActionQueue)

    def new_construct(
        self,
        zone: Zone,
        construct_name: str,
        record_ordering: RecordOrdering = RecordOrdering.NEWEST_FIRST,
    ) -> None:
        self._construct_queues[construct_name].add(
            NewConstruct(zone, construct_name, record_ordering)
        )

    def new_record(self, zone: Zone, construct_name: str, record: Relic) -> None:
        self._construct_queues[construct_name].add(NewRecord(zone, construct_name, record))

    def update_construct(self, zone: Zone, construct_name: str, construct: Construct) -> None:
        self._construct_queues[construct_name].add(UpdateConstruct(zone, construct_name, construct))

    def read_zone_constructs(self, zone: Zone) -> dict[str, Construct]:
        action = ReadConstructs(zone)
        queued_actions = list(
            chain.from_iterable([queue.take_all() for queue in self._construct_queues.values()])
        )
        results = self._dispatcher.batch_dispatch(queued_actions + [action])
        for result in results:
            last_result = result

        type_fail_error = RelicError("Fail to get results of expected type from the dispatcher.")
        if not isinstance(last_result, dict):
            raise type_fail_error

        return last_result

    def flush(self) -> None:
        flatten_actions: Iterable[Action] = chain.from_iterable(
            [queue.take_all() for queue in self._construct_queues.values()]
        )
        self._dispatcher.batch_dispatch(flatten_actions)
