import typer

from .cmd_check import main as check
from .cmd_register import main as register

app = typer.Typer()

app.command(name="check")(check)
app.command(name="register")(register)


def main() -> None:
    app()
