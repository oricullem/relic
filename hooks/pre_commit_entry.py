import sys

from relic.chapter.frontdesk import FrontDesk
from relic.config import get_config, init_from_toml
from relic.zone import ActionRequired


def cli() -> None:

    init_from_toml()
    assessed_traces = FrontDesk.check_zone_statuses(get_config().zones)

    aborting = False
    suggest_actions = [ActionRequired.REGISTER, ActionRequired.UPDATE, ActionRequired.STAGE]
    for action in suggest_actions:
        traces = assessed_traces[action]

        if traces:

            aborting = True

    if aborting:
        print("Suggested actions detected. Run `relic zone check` for details.")
        sys.exit(1)

    return


if __name__ == "__main__":
    cli()
