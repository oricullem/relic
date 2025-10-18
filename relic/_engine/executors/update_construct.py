from ..actions import UpdateConstruct
from ..engine_types import ExecutionResult, PureEffect
from .base import Executor


class YAMLDry(Executor[UpdateConstruct, bool]):

    def execute(self, action: UpdateConstruct) -> ExecutionResult[bool]:
        effect = PureEffect(action, f"update construct `{action.construct_name}`")

        return ExecutionResult(effect, True)


class YAMLReal(Executor[UpdateConstruct, bool]):

    def execute(self, action: UpdateConstruct) -> ExecutionResult[bool]:

        effect = PureEffect(action, f"update construct `{action.construct_name}`")

        return ExecutionResult(effect, True)
