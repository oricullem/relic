from collections.abc import Callable
from functools import wraps
from typing import ParamSpec, TypeVar

from relic._engine import oricullem
from relic._engine.engine_types import SideEffect
from relic.config import init_from_toml
from relic.core_types import ExecutionMode
from relic.error_types import RelicError

from .printer import CliPrinter

P = ParamSpec("P")
R = TypeVar("R")


def init_relic(dry: bool) -> None:
    if dry:
        init_from_toml({"mode": ExecutionMode.DRY.value})
    else:
        init_from_toml()


def cli_entry(init: bool = False) -> Callable[[Callable[P, R]], Callable[..., R]]:

    def decorator(fn: Callable[P, R]) -> Callable[..., R]:

        @wraps(fn)
        def wrapped(
            dry: bool = False, verbose: bool = False, *args: P.args, **kwargs: P.kwargs
        ) -> R:

            printer = CliPrinter()

            try:
                mode = "DryRun." if dry else "Run."

                if init:
                    init_relic(dry)

                result = fn(*args, **kwargs)

                side_effects = filter(
                    lambda effect: isinstance(effect, SideEffect), oricullem.dispatcher.effects
                )
                for effect in side_effects:
                    printer.print_effect(effect, mode)

            except RelicError as e:
                message = e.reason
                if verbose:
                    message += f" ({e.detail})"
                printer.print_failure(message)

            return result

        return wrapped

    return decorator
