import datetime
import os
import subprocess  # noqa: S404
import tempfile
import time
from collections.abc import Collection, Iterable, Sequence

import typer
import yaml

from ..config import get_default_unit_subdir
from ..core_types import FileCheckResult, Record, TrackedUnit
from ..git import get_git_head_commit_hash, get_git_root
from ..registry import get_file_statuses


def print_registerable(candidates: Collection[FileCheckResult]) -> Iterable[FileCheckResult]:
    print("\n📦 Modules to be registered:\n")

    pad = len(str(len([cand for cand in candidates if cand.registerable])))

    numbered: list[FileCheckResult] = []
    option_counter = 0
    for candidate in candidates:
        check_status = candidate.check_status.value
        if candidate.registerable:

            print(f"{option_counter + 1:>{pad}}. ({check_status}) {candidate.path}")
            numbered.append(candidate)
            option_counter += 1
        else:
            print(f"{'':>{pad}}  ({check_status}) {candidate.path}")

    if option_counter == 0:
        print("✅ Nothing to register.")

    return numbered


def pick_candidate(candidates: Sequence[FileCheckResult]) -> FileCheckResult | None:

    num_options = len(candidates)
    idx = input("\nPlease enter the number of the module to register: ")

    return candidates[int(idx) - 1] if idx.isdigit() and int(idx) < num_options else None


def choose_module_line(existing_lines: Sequence[str]) -> str:
    print("\n📘 Registered modules:")
    for i, name in enumerate(existing_lines):
        print(f" {i + 1}. {name}")
    print(f" {len(existing_lines) + 1}. ➕ Add module")
    idx = input("\nEnter the number of the registered module: ")

    return (
        existing_lines[int(idx) - 1]
        if idx.isdigit() and int(idx) - 1 < len(existing_lines)
        else input("Enter the name of the new module: ")
    )


def get_autofilled_partial_record(candidate: FileCheckResult) -> dict[str, str]:

    if candidate.file_hash is None:
        raise ValueError("file_hash is None: cannot continue without a valid file hash.")

    commit_hash = get_git_head_commit_hash()
    file_path = candidate.path
    file_hash = candidate.file_hash

    return dict(
        registered_commit=commit_hash,
        registered_name=file_path,
        registered_file_hash=file_hash,
        latest_available_commit=commit_hash,
        latest_name=file_path,
        timestamp=datetime.datetime.now().isoformat(),
    )


def generate_default_yaml(records: Sequence[Record], autofilled: dict[str, str]) -> str:

    # assume records are already in order (latest last)
    # avoid sorting in case version strings are not semver or inconsistent
    latest_version = records[-1].arch_version if records else "v0.1.0"
    arch_version_prompt = f"(latest version: {latest_version})"

    base_fields = {
        "arch_version": arch_version_prompt,
        "notes": "-",
    }

    autofilled_hint_fields = {key: f"<autofilled> {value}" for key, value in autofilled.items()}

    data = base_fields | autofilled_hint_fields
    return yaml.dump(data, sort_keys=False, allow_unicode=True)


def launch_editor_for_yaml(default_content: str) -> str:
    editor = os.environ.get("EDITOR", "vim")
    with tempfile.NamedTemporaryFile(
        suffix=".yaml", delete=False, mode="w+", encoding="utf-8"
    ) as tf:

        tf.write(default_content)
        tf.flush()
        subprocess.run([editor, tf.name])  # noqa: S603
        try:
            with open(tf.name, encoding="utf-8") as result:
                edited = result.read()
        finally:
            for _ in range(10):
                try:
                    os.unlink(tf.name)
                    break
                except PermissionError:
                    time.sleep(0.1)
    return edited


def main(
    ask: bool = typer.Option(True, "--ask/--no-ask", help="Ask user if records are updatable")
) -> None:

    statuses: list[FileCheckResult] = list(get_file_statuses())

    candidates = list(print_registerable(statuses))

    if not ask or not candidates:
        return

    candidate = pick_candidate(candidates)

    if not candidate:
        return

    # Show registered modules and prompt the user to select one

    existing_module_lines: list[str] = list(candidate.zone_units.keys())
    chosen_unit_name: str = choose_module_line(existing_module_lines)

    if not chosen_unit_name:
        return

    zone_unit: TrackedUnit = candidate.zone_units.get(chosen_unit_name, TrackedUnit([]))

    # Generate a new record, prompt the user to edit, and append it to existing records.

    autofilled_partial_record: dict[str, str] = get_autofilled_partial_record(candidate)
    default_yaml: str = generate_default_yaml(zone_unit.records, autofilled_partial_record)
    edited_yaml: str = launch_editor_for_yaml(default_yaml)
    final_dict = yaml.safe_load(edited_yaml) | autofilled_partial_record
    zone_unit.records.append(Record.from_dict(final_dict))

    # Convert the record list into a YAML string and update the YAML files
    unit_subdir = get_default_unit_subdir()
    abs_unit_subdir = get_git_root() / candidate.zone_dir / unit_subdir
    abs_unit_subdir.mkdir(parents=True, exist_ok=True)
    out_path = abs_unit_subdir / f"{chosen_unit_name}.yaml"

    out_path.write_text(
        yaml.dump(zone_unit.to_dict(), sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
    print(f"\n✅ Saved to: {out_path}")


if __name__ == "__main__":
    typer.run(main)
