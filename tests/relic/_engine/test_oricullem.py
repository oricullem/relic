from pathlib import Path

from relic._engine import oricullem
from relic._engine.actions import ReadConstructs
from relic._engine.executors.registry import executor_registry
from relic.config import RelicConfig, _init_with_relic_config, get_config, init_from_default
from relic.core_types import ExecutionMode


def test_oricullem_switched_dispatcher_after_mode_changed(patch_and_chdir: Path) -> None:
    init_from_default()
    config = get_config()
    executor_pool = executor_registry.get_pool(config.record_backend, config.mode)
    assert isinstance(
        oricullem.dispatcher.executors[ReadConstructs], type(executor_pool[ReadConstructs])
    )

    modes = list(ExecutionMode)
    another_mode = modes[0] if modes[0] != config.mode else modes[1]
    config = RelicConfig({"mode": another_mode})
    _init_with_relic_config(config)
    executor_pool = executor_registry.get_pool(config.record_backend, config.mode)
    assert isinstance(
        oricullem.dispatcher.executors[ReadConstructs], type(executor_pool[ReadConstructs])
    )
