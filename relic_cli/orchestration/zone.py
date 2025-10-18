import os
from pathlib import Path, PurePath

from relic.chapter.frontdesk import ZoneCoordinator
from relic.config import get_config
from relic.error_types import RegistrationError
from relic.zone._core.zone_types import ActionRequired

from .._utils.printing import print_error, print_success, print_warn


class ZoneCLIOrchestrator:

    def run_register(
        self,
        file_path: PurePath,
        construct_name: str,
        version: str,
        notes: str,
        force: bool = False,
    ):

        try:
            cwd = os.getcwd()
            config = get_config()
            file_site = Path(cwd / file_path).relative_to(config.root)
            warden = ZoneCoordinator(file_site).warden
            metadata = warden.register(file_site, construct_name, version, notes)

            if action == ActionRequired.REGISTER:
                if not force:
                    print_warn(f"⚠️  Skipped: {trace.site} (use --force to apply)")
                    continue
                warden.register(trace.site)
                print_success(f"✅ Registered: {trace.site}")

            elif action == ActionRequired.UPDATE:
                warden.update(trace.site)
                print_success(f"🔁 Updated: {trace.site}")

            else:
                print_warn(f"🤷 Unhandled action {action.value} for {trace.site}")

        except RegistrationError as e:
            print_error(f"❌ Failed to register {path}: {e}")
