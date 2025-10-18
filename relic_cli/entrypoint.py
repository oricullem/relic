import typer

from relic_cli import cmd_zone

app = typer.Typer()
app.add_typer(cmd_zone.app, name="zone")


def main():
    app()
