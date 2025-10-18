from typing import Any, Protocol

from rich.console import Console
from rich.text import Text

from relic._engine.engine_types import ActionEffect
from relic.error_types import RelicError


class EffectFormatter(Protocol):
    def format_effect(self, effect: ActionEffect) -> Text: ...
    def format_error(self, error: RelicError) -> Text: ...


class SimpleFormatter(EffectFormatter):
    def format_effect(self, effect: ActionEffect, prefix: str | None = None) -> Text:
        if prefix is None:
            prefix = ""
        return Text.from_markup(f"[bold green]{prefix}[/] {effect.expected_effect}")

    def format_error(self, error: RelicError) -> Text:
        return Text.from_markup(f"[bold red]{error.__class__.__name__}[/] {str(error)}")


class CliPrinter:

    def __init__(self) -> None:
        self.formatter = SimpleFormatter()
        self.console = Console()

    def print(self, text: Any = None) -> None:
        if text is None:
            self.console.print("")
        else:
            self.console.print(text)

    def print_effect(self, effect: ActionEffect, prefix: str) -> None:
        msg = self.formatter.format_effect(effect, prefix)
        self.console.print(msg)

    def print_error(self, error: RelicError) -> None:
        msg = self.formatter.format_error(error)
        self.console.print(msg)

    def print_failure(self, message: str) -> None:
        self.console.print(f"[bold red]Failed.[/] {message}")
