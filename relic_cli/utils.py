from pathlib import Path, PurePath

from relic.config import get_config


def make_prompt(message: str) -> list[str]:
    """
    Make a prompting message to display on the pty.
    It only works on Typer when incomplete is empty string or
    the message coincides with incomplete word at the begining.
    """
    return [message, "\u2007"]


def relative_path_to_site(file_path: str | PurePath) -> PurePath:
    config = get_config()
    return (Path.cwd() / file_path).resolve().relative_to(config.root)
