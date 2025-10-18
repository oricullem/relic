import argparse
import sys

from relic_cli.callbacks import ask_to_update, print_registerables

from ..config.config import get_config
from ..zone import audit_and_update


def cli() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "-i", "--interactive", action="store_true", help="ask user when records are updatable"
    )
    args = parser.parse_args()

    config = get_config()

    zone_dirs = get_zone_dirs(repo_root_dir)
    unit_subdir = get_default_unit_subdir(repo_root_dir)
    default_depth = config.default_depth

    print("zones: ", zone_dirs)
    print("default_unit_subdir:", unit_subdir)
    print("default_depth:", default_depth)

    aborting = audit_and_update(
        confirm_update_fn=ask_to_update if args.interactive else None,
        registerables_handler=print_registerables,
        zone_dirs=zone_dirs,
        unit_subdir=unit_subdir,
        depth=default_depth,
    )

    if aborting:
        sys.exit(1)

    return


if __name__ == "__main__":
    cli()
