import pytest

from relic._engine import oricullem
from relic._engine.actions import ReadConstructs
from relic._engine.executors.registry import executor_registry
from relic.config import RelicConfig, _init_with_relic_config, get_config, init_from_default
from relic.core_types import ExecutionMode
from relic.error_types import ParsingError
from tests.utils import temporary_config_custom


def test_oricullem_switched_dispatcher_after_mode_changed() -> None:
    init_from_default()
    assert get_config().mode == ExecutionMode.REAL

    mode = "non-existing-mode"
    with pytest.raises(ParsingError) as exc_info:
        _init_with_relic_config(RelicConfig({"mode": mode}))
    assert mode in str(exc_info)

    # cleanup
    init_from_default()
    assert get_config().mode == ExecutionMode.REAL

    # mode `real` is set by default
    mode_enum = ExecutionMode.DRY
    with temporary_config_custom({"mode": mode_enum.value}):
        config = get_config()
        executor_pool = executor_registry.get_pool(config.record_backend, mode_enum)
        assert executor_pool is not None
        assert isinstance(
            oricullem.dispatcher.executors[ReadConstructs], type(executor_pool[ReadConstructs])
        )
