from dataclasses import dataclass

import typer


@dataclass
class CommonOptions:

    dry: bool = typer.Option(None, "--dry", help="Run in dry mode (no changes will be made).")
    verbose: bool = typer.Option(
        False,
        "--verbose",
        help="Show detailed execution logs. Useful for debugging or understanding internal steps.",
    )
