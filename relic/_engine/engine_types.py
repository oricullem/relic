from dataclasses import dataclass, field
from typing import Generic, TypeVar

ExecutionResultT = TypeVar("ExecutionResultT")


class Action:
    pass


class ActionQueue:
    def __init__(self) -> None:
        self._buffer: list[Action] = []

    def add(self, action: Action) -> None:
        self._buffer.append(action)

    def take_all(self) -> list[Action]:
        actions = self._buffer
        self._buffer = []
        return actions


@dataclass
class ActionEffect:
    action: Action
    expected_effect: str


@dataclass
class PureEffect(ActionEffect):
    def __str__(self) -> str:
        return f"PureEffect< {self.expected_effect} >"


@dataclass
class SideEffect(ActionEffect):
    def __str__(self) -> str:
        return f"SideEffect< {self.expected_effect} >"


@dataclass
class ExecutionResult(Generic[ExecutionResultT]):
    effect: ActionEffect
    result: ExecutionResultT | None = None
    logs: list[str] = field(default_factory=list)
    error: Exception | None = None
