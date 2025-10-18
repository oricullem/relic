from typing import Literal

import typer


def print_message(level: Literal["success", "warn", "error"], message: str):
    prefix = {"success": "✅", "warn": "⚠️ ", "error": "❌"}.get(level, "")
    typer.echo(f"{prefix} {message}")


def print_success(msg: str):
    print_message("success", msg)


def print_warn(msg: str):
    print_message("warn", msg)


def print_error(msg: str):
    print_message("error", msg)
