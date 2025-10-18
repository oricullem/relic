from typing import Any

from relic.error_types import ParsingError

from .._core.keepers import RelicKeeper, YamlRelicKeeper


class KeeperFactory:

    @staticmethod
    def instantiate(backend: str, args: dict[str, Any]) -> RelicKeeper:

        match backend:

            case "yaml":
                return YamlRelicKeeper(**args)

            case _:
                raise ParsingError(
                    f"Unknown keeper backend: {backend}",
                    "If you've set the backend option in config, " "make sure it's a string.",
                )
