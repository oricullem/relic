import typer

from .. import help_texts
from . import list_zones, register, show_zone, status, update

app = typer.Typer(help="Manage tracking zones and relics(records).")

app.command(name="register", help=help_texts.ZONE_REGISTER)(register.main)
app.command(name="update", help=help_texts.ZONE_UPDATE)(update.main)
app.command(name="list", help=help_texts.ZONE_LIST)(list_zones.main)
app.command(name="show", help=help_texts.ZONE_SHOW)(show_zone.main)
app.command(name="status", help=help_texts.ZONE_STATUS)(status.main)
