from collections.abc import Collection, Iterable

from ..core_types import RecordMetadata
from ._utils import confirm


def ask_to_update(record_metadatas: Collection[RecordMetadata]) -> list[bool]:

    if not record_metadatas:
        print("✅ Module records are up to date")
        return []

    print(f"📝 {len(record_metadatas)} records are updatable:")
    for metadata in record_metadatas:
        record_info = f"• {metadata['unit_name']} {metadata['record']['latest_name']}"
        if "new_path" in metadata:
            record_info += f" -> {metadata['new_path']}"
        print(record_info)

    decision = confirm("Update all records? y: update & abort, n: skip")

    return [decision] * len(record_metadatas)


def print_registerables(registerables: Iterable[str]) -> bool:
    aborting = False

    if registerables:
        print("❌ The following modules are staged but not registered:\n")
        for f in registerables:
            print(" -", f)
        print("\nPlease run `relic register` if you're using relic cli.")

        aborting = True

    return aborting
