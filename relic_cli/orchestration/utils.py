from collections.abc import Callable, Generator, Iterable
from contextlib import contextmanager
from dataclasses import fields
from functools import wraps
from typing import Any, ParamSpec, TypeVar

from relic._engine import oricullem
from relic._engine.engine_types import ActionEffect, SideEffect
from relic.config import get_config, init_from_toml
from relic.core_types import ExecutionMode
from relic.error_types import RelicError
from relic_cli.common_options import CommonOptions

from .printer import CliPrinter

P = ParamSpec("P")
R = TypeVar("R")


@contextmanager
def calculate_time() -> Generator[None, None, None]:
    import time

    start = time.time()

    yield

    print(f"[DEBUG] prompt_constructs takes {time.time() - start:.2f}s")  # TODO: add debug mode


class CliEntry:

    PRINTING_EFFECT_PREFIX = {ExecutionMode.REAL: "Run.", ExecutionMode.DRY: "DryRun."}

    def __init__(
        self,
        /,
        printing_effects: bool = False,
        with_verbose_mode: bool = False,
        use_verbose_as_detail_bool: bool = False,
    ) -> None:

        self.printing_effects = printing_effects
        self.printer = CliPrinter()
        self.option_manager = OptionManager(with_verbose_mode, use_verbose_as_detail_bool)

    @contextmanager
    def _catch_and_print_errors(
        self, with_detail: bool = True, debugging: bool = False
    ) -> Generator[None, None, None]:
        try:
            yield

        except RelicError as e:
            if debugging:
                raise e from e

            message = e.reason
            if with_detail:
                detail = "" if e.detail is None else e.detail
                message += f" ({detail})"
            self.printer.print_failure(message)

    def _print_effects(self, mode: ExecutionMode, print_all_effects: bool = False) -> None:

        effects: Iterable[ActionEffect] = oricullem.dispatcher.effects
        if not print_all_effects:
            effects = filter(lambda effect: isinstance(effect, SideEffect), effects)

        printing_effect_prefix = self.PRINTING_EFFECT_PREFIX[mode]

        for effect in effects:
            self.printer.print_effect(effect, printing_effect_prefix)

    def __call__(self, fn: Callable[P, R]) -> Callable[..., R]:

        @wraps(fn)
        def wrapped(*args: P.args, **kwargs: P.kwargs) -> R:

            # initializing step
            with self._catch_and_print_errors(with_detail=True, debugging=True):

                self.option_manager.extract_common_options(kwargs)
                with_detail = self.option_manager.with_detail

                init_from_toml(self.option_manager.get_overwriting_configs(self.printing_effects))
                config = get_config()

            # main step
            with self._catch_and_print_errors(with_detail=with_detail, debugging=config.debug):

                result = fn(*args, **kwargs)

                if self.printing_effects:
                    self._print_effects(config.mode, print_all_effects=with_detail)

            return result

        return wrapped


class OptionManager:

    def __init__(
        self, with_verbose_mode: bool = False, use_verbose_as_detail_bool: bool = False
    ) -> None:

        self.with_verbose_mode = with_verbose_mode
        self.use_verbose_as_detail_bool = use_verbose_as_detail_bool

    def extract_common_options(self, kwargs: dict[str, Any]) -> None:

        common_options = {}
        for option_field in fields(CommonOptions):
            name = option_field.name
            if name in kwargs:
                common_options[name] = kwargs.pop(name)

        self.common_options = common_options

    @property
    def with_detail(self) -> bool:
        if self.use_verbose_as_detail_bool:
            with_detail = self._get_or_raise("verbose")
            if not isinstance(with_detail, bool):
                raise ValueError("Expect verbose to be of type bool")
            return with_detail
        return True

    def _get_or_raise(self, key: str) -> Any:
        if key not in self.common_options:
            raise RelicError(
                f"missing argument `{key}`",
                "the argument should be set and given by the command function.",
            )

        return self.common_options.get(key)

    def get_overwriting_configs(self, printing_effects: bool) -> dict[str, str]:
        configs = {}

        if printing_effects:
            dry: bool = self._get_or_raise("dry")
            if dry is not None:
                configs["mode"] = ExecutionMode.DRY.value if dry else ExecutionMode.REAL.value

        return configs
