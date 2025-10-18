from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from ..engine_types import Action, ExecutionResult, ExecutionResultT

ActionT = TypeVar("ActionT", bound=Action, contravariant=True)


class Executor(ABC, Generic[ActionT, ExecutionResultT]):

    @abstractmethod
    def execute(self, action: ActionT) -> ExecutionResult[ExecutionResultT]: ...
