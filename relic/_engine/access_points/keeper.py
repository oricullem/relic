from enum import Enum

from .base import AccessPoint, Request, WritePayload


class KeeperRequestType(Enum):
    WRITE_CONSTRUCT = "write_construct"


class KeeperAccessPoint(AccessPoint):

    def __init__(self, buffer: list[str]):
        self.buffer = buffer

    def submit(self, request: Request[KeeperRequestType, WritePayload]):

        match request.request_type:

            case KeeperRequestType.WRITE_CONSTRUCT:
                self.buffer.append(request.request_payload)

    @property
    def request_types(self) -> KeeperRequestType:
        return KeeperRequestType
