import typer

from . import cmd_zone


def main() -> None:
    app = typer.Typer(
        rich_markup_mode=None,
        help="Relic: Git-aware registry manager for metadata tracking.",
        pretty_exceptions_enable=False,
    )

    app.add_typer(cmd_zone.app, name="zone")

    app()


if __name__ == "__main__":
    main()
