ZONE_REGISTER = (
    "Register a file as a new relic in the given construct.\n"
    "You must specify --construct and --version.\n"
    "The file must exist. Notes are optional."
)

ZONE_STATUS = (
    "Check all zones for updatable relics.\n" "By default, will ask whether to update each record."
)

ZONE_LIST = "List all registered zones with their configuration and basic state."

ZONE_SHOW = (
    "Display detailed information about a zone based on its path.\n"
    "Useful for debugging or understanding zone structure."
)

ZONE_UPDATE = (
    "Update the record state of all zones.\n"
    "Supports --dry mode to simulate updates without making changes."
)
