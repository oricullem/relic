from dataclasses import dataclass, field


@dataclass
class RelicDefaults:
    default_station: str = ".zone_station"
    zones: list[str] = field(default_factory=lambda: ["."])
    default_depth: int = -1
    record_backend: str = "yaml"  # see relic.core_types: RecordBackend
    mode: str = "Real"  # see relic.core_types: ExecutionMode
    debug: bool = False
