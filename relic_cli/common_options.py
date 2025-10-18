import typer


class CommonOptions:
    dry = typer.Option(False, "--dry", help="Run in dry mode (no changes will be made).")
    verbose = typer.Option(
        False,
        "--verbose",
        help="Show detailed execution logs. Useful for debugging or understanding internal steps.",
    )
