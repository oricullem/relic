import pathlib


def fallback_to_filesystem_completion(incomplete: str) -> list[str]:
    return_list = ["fallback:"]
    path = pathlib.Path(incomplete)
    if path.is_dir():
        return return_list + [str(child) for child in path.iterdir()]

    elif path.parent.exists():
        return return_list + [str(child) for child in path.parent.glob(f"{path.name}*")]

    else:
        return return_list


def make_prompt(message: str) -> list[str]:
    """
    Make a prompting message to display on the pty.
    It only works on Typer when incomplete is empty string or
    the message coincides with incomplete word at the begining.
    """
    return [message, "\u2007"]
