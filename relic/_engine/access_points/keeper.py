from collections import defaultdict
from collections.abc import Iterable

from relic.core_types import Construct, RecordOrdering, Relic, RelicMetadata, Zone
from relic.error_types import RelicError

from ..actions import NewConstruct, NewRecord, ReadConstructs, SaveConstruct, UpdateConstruct
from ..dispatcher import ActionDispatcher
from ..engine_types import Action, ActionQueue, RelicCatalog
from .base import AccessPoint


class _ActionManager:

    dirty_actions = (NewConstruct, NewRecord, UpdateConstruct)

    def __init__(self, zone: Zone) -> None:
        self.zone = zone
        self._construct_queues: dict[str, ActionQueue] = defaultdict(ActionQueue)

    def collect_action(self, action: Action, construct_name: str) -> None:
        self._construct_queues[construct_name].add(action)

    def pop_actions(self, target_constructs: dict[str, Construct]) -> list[Action]:

        queued_actions = []
        for construct_name, construct in target_constructs.items():

            actions = self._construct_queues[construct_name].take_all()

            if self._has_dirty_actions(actions):
                actions.append(SaveConstruct(self.zone, construct_name, construct))

            queued_actions.extend(actions)

        return queued_actions

    def _has_dirty_actions(self, actions: list[Action]) -> bool:
        return any(type(action) in self.dirty_actions for action in actions)

    def is_dirty(self, construct_name: str | None = None) -> bool:
        if construct_name is None:
            return any(self.is_dirty(name) for name in self._construct_queues.keys())

        actions = self._construct_queues[construct_name]._buffer
        return self._has_dirty_actions(actions)


class KeeperAccessPoint(AccessPoint):

    _catalog: RelicCatalog
    _action_manager: _ActionManager

    def __init__(self, zone: Zone, dispatcher: ActionDispatcher):
        super().__init__(dispatcher)

        self.zone = zone
        self.load_constructs(zone)

    def ensure_construct(self, construct_name: str) -> Construct:

        construct = self._catalog._constructs.get(construct_name)

        if construct is None:
            construct = Construct()
            self._catalog._constructs[construct_name] = construct

            action = NewConstruct(self.zone, construct_name, RecordOrdering.NEWEST_FIRST)
            self._action_manager.collect_action(action, construct_name)

        return construct

    def load_constructs(self, zone: Zone) -> RelicCatalog:
        if hasattr(self, "_action_manager") and self._action_manager.is_dirty():
            raise RelicError(
                "There are dirty constructs. " "Flush the constructs before reloading them."
            )

        action = ReadConstructs(zone)
        constructs = self._dispatcher.dispatch(action)
        self._catalog = RelicCatalog(zone, constructs)
        self._action_manager = _ActionManager(zone)

        return self._catalog

    def update_constructs(self, updatables: Iterable[RelicMetadata]) -> None:

        construct_names = []
        for metadata in updatables:
            self._catalog._replace_record(metadata)
            construct_names.append(metadata.construct_name)

        unique_construct_names = set(construct_names)
        for name in unique_construct_names:
            self._action_manager.collect_action(UpdateConstruct(self.zone, name), name)

    def append_new_record(self, construct_name: str, record: Relic) -> RelicMetadata:
        construct = self._catalog._constructs.get(construct_name)
        if construct is None:
            raise RelicError(
                f"cound not find construct with name `{construct_name}`",
                "use ensure_construct method first",
            )

        records = construct.records
        if construct.record_ordering == RecordOrdering.NEWEST_FIRST:
            records.insert(0, record)
        else:
            records.append(record)

        self._catalog._reindex()

        action = NewRecord(self.zone, construct_name, record)
        self._action_manager.collect_action(action, construct_name)

        return RelicMetadata(record, self.zone.zone_site, construct_name, len(records) - 1)

    def is_dirty(self) -> bool:
        return self._action_manager.is_dirty()

    def flush(self, construct_name: Iterable[str] | str | None = None) -> None:

        if isinstance(construct_name, str):
            actions = self._action_manager.pop_actions(
                {construct_name: self._catalog._constructs[construct_name]}
            )
        elif isinstance(construct_name, Iterable):
            actions = self._action_manager.pop_actions(
                {name: self._catalog._constructs[name] for name in construct_name}
            )
        elif construct_name is None:
            actions = self._action_manager.pop_actions(self._catalog._constructs)
        else:
            raise TypeError(
                "argument `construct_name` needs to be one of the following types: "
                "Iterable[str] | str | None"
            )

        _ = self._dispatcher.batch_dispatch(actions)
