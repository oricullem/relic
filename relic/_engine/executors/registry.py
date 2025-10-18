from typing import Any, TypeAlias

from relic.core_types import ExecutionMode, RecordBackend
from relic.error_types import ParsingError, RegistrationError, RelicError

from ..actions import (
    NewConstruct,
    NewRecord,
    ReadConstructs,
    SaveConstruct,
    UpdateConstruct,
)
from ..engine_types import Action
from . import new_construct, new_record, read_constructs, save_construct, update_construct
from .base import Executor

ExecutorPool: TypeAlias = dict[type[Action], Executor[Action, Any]]


class _ExecutorGroup:

    mode_pool: dict[ExecutionMode, ExecutorPool] = {}

    def register(
        self, mode: ExecutionMode, action_type: type[Action], executor: Executor[Any, Any]
    ) -> None:
        if mode in self.mode_pool:
            if action_type in self.mode_pool[mode]:
                raise RegistrationError(None, "executor has been registered")
            else:
                self.mode_pool[mode][action_type] = executor
        else:
            self.mode_pool[mode] = {action_type: executor}


class ExecutorRegistry:

    def __init__(self) -> None:
        self._backends: dict[RecordBackend, _ExecutorGroup] = {}

    def _register_group(self, group: _ExecutorGroup, backend: RecordBackend) -> None:
        self._backends[backend] = group

    def get_pool(
        self, backend: RecordBackend, mode: ExecutionMode
    ) -> dict[type[Action], Executor[Action, Any]]:

        try:
            executor_group = self._backends[backend]
        except ValueError as e:
            modes = [m.value for m in ExecutionMode]
            raise ParsingError(
                f"option `{mode}` for mode in config is not appropriate",
                f"expecting one of {modes}",
            ) from e

        try:
            mode_pool = executor_group.mode_pool[mode]
        except ValueError:
            RelicError(f"fail to get executor pool with execution mode `{mode}`")

        return mode_pool


yaml_group = _ExecutorGroup()
yaml_group.register(ExecutionMode.DRY, ReadConstructs, read_constructs.YAMLDry())
yaml_group.register(ExecutionMode.DRY, NewConstruct, new_construct.YAML())
yaml_group.register(ExecutionMode.DRY, NewRecord, new_record.YAML())
yaml_group.register(ExecutionMode.DRY, UpdateConstruct, update_construct.YAMLDry())
yaml_group.register(ExecutionMode.DRY, SaveConstruct, save_construct.YAMLDry())
yaml_group.register(ExecutionMode.REAL, ReadConstructs, read_constructs.YAMLReal())
yaml_group.register(ExecutionMode.REAL, NewConstruct, new_construct.YAML())
yaml_group.register(ExecutionMode.REAL, NewRecord, new_record.YAML())
yaml_group.register(ExecutionMode.REAL, UpdateConstruct, update_construct.YAMLReal())
yaml_group.register(ExecutionMode.REAL, SaveConstruct, save_construct.YAMLReal())

executor_registry = ExecutorRegistry()
executor_registry._register_group(yaml_group, RecordBackend.YAML)
