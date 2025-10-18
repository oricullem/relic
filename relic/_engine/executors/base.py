from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from ..actions import Action

A = TypeVar("A", bound=Action)


class Executor(ABC, Generic[A]):

    @abstractmethod
    def execute(self, action: A): ...
