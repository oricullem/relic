def confirm(prompt: str) -> bool:
    try:
        return input(prompt + " [y/n]: ").strip().lower() == "y"
    except EOFError:
        return False
