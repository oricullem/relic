from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from pathlib import PurePath
from typing import Any, Generic, TypeVar

RT = TypeVar("RT", bound=Enum)  # enum of request types
P = TypeVar("P")


@dataclass
class Request(Generic[RT, P]):
    request_type: RT
    request_payload: P


class WritePayload:
    file_site: PurePath
    content: str


class AccessPoint(ABC):

    @abstractmethod
    def submit(self, request: Request[RT, Any]): ...

    @property
    @abstractmethod
    def request_types(self) -> RT: ...
