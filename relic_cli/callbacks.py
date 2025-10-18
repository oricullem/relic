from collections.abc import Collection, Iterable

from ._utils.interactive import confirm


def ask_to_update(relic_metadatas: Collection[RelicMetadata]) -> list[bool]:

    if not relic_metadatas:
        print("✅ relic catalogue are up to date")
        return []

    print(f"📝 {len(relic_metadatas)} records are updatable:")
    for metadata in relic_metadatas:
        relic_info = f"• {metadata['construct_name']} {metadata['relic']['latest_name']}"
        if "new_path" in metadata:
            relic_info += f" -> {metadata['new_path']}"
        print(relic_info)

    decision = confirm("Update all records? y: update & abort, n: skip")

    return [decision] * len(relic_metadatas)


def print_registerables(registerables: Iterable[str]) -> bool:
    aborting = False

    if registerables:
        print("❌ The following records are staged but not registered:\n")
        for f in registerables:
            print(" -", f)
        print("\nPlease run `relic zone register` if you're using relic cli.")

        aborting = True

    return aborting
