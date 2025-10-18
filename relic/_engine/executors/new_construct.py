from ..actions import NewConstruct
from ..engine_types import ExecutionResult, PureEffect
from .base import Executor


class YAML(Executor[NewConstruct, None]):

    def execute(self, action: NewConstruct) -> ExecutionResult[None]:
        effect = PureEffect(action, f"create new construct `{action.construct_name}`")

        return ExecutionResult(effect)
