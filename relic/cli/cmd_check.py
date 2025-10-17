import sys

import typer

from ..registry import audit_and_update
from .callbacks import ask_to_update, print_registerables


def main(
    ask: bool = typer.Option(True, "--ask/--no-ask", help="Ask user if records are updatable")
) -> None:

    aborting = audit_and_update(
        confirm_update_fn=ask_to_update if ask else None,
        registerables_handler=print_registerables,
    )

    if aborting:
        sys.exit(1)


if __name__ == "__main__":
    typer.run(main)
