from abc import ABC, abstractmethod
from collections.abc import Iterable
from typing import Any

from .engine_types import Action, ActionEffect
from .executors.base import Executor


class ActionDispatcher(ABC):

    executors: dict[type[Action], Executor[Action, Any]]
    effects: list[ActionEffect]

    @abstractmethod
    def dispatch(self, action: Action) -> Any: ...

    @abstractmethod
    def batch_dispatch(self, actions: Iterable[Action]) -> Iterable[Any]: ...


class ImmediateDispatcher(ActionDispatcher):

    def __init__(self, executors: dict[type[Action], Executor[Action, Any]]):
        self.executors = executors
        self.effects: list[ActionEffect] = []

    def dispatch(self, action: Action) -> Any:
        result = self.executors[type(action)].execute(action)
        self.effects.append(result.effect)
        return result.result

    def batch_dispatch(self, actions: Iterable[Action]) -> Iterable[Any]:
        results = []
        for action in actions:
            results.append(self.dispatch(action))
        return results
