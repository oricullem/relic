import typer

from .. import help_texts
from .list_zones import main as list_zones
from .register import main as register
from .show_zone import main as show_zone
from .update import main as update

app = typer.Typer(help="Manage tracking zones and relics(records).")

app.command(name="register", help=help_texts.ZONE_REGISTER)(register)
app.command(name="update", help=help_texts.ZONE_UPDATE)(update)
app.command(name="list", help=help_texts.ZONE_LIST)(list_zones)
app.command(name="show", help=help_texts.ZONE_SHOW)(show_zone)
