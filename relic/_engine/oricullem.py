from typing import Generic, TypeVar

from .actions import Action
from .executors import Executor

T = TypeVar("T", bound=Action)


class ActionQueue(Generic[T]):
    def __init__(self):
        self.buffer: list[T] = []

    def push(self, action: T):
        self.buffer.append(action)

    def run(self, executor: Executor[T]):
        for action in self.buffer:
            executor.execute(action)


class Oricullem:

    def __init__(self, executors: dict[Action, Executor]):
        self.executors = executors
        self.queues = {action: ActionQueue() for action in executors.keys()}

    def dispatch(self, action: Action):
        self.queues[type(action)].push(action)
