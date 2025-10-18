from dataclasses import dataclass

from relic.core_types import Construct, RecordOrdering, Relic, Zone

from .engine_types import Action


@dataclass
class NewConstruct(Action):
    zone: Zone
    construct_name: str
    record_ordering: RecordOrdering


@dataclass
class NewRecord(Action):
    zone: Zone
    construct_name: str
    record: Relic


@dataclass
class ReadConstructs(Action):
    zone: Zone


@dataclass
class UpdateConstruct(Action):
    zone: Zone
    construct_name: str


@dataclass
class SaveConstruct(Action):
    zone: Zone
    construct_name: str
    construct: Construct
