import typer

from .check import main as check
from .register import main as register

app = typer.Typer(help="Relic: Git-aware registry manager for metadata tracking.")

app.command(name="register")(register)
app.command(name="check")(check)
