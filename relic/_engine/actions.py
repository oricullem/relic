from pathlib import PurePath


class Action:
    pass


class WriteAction(Action):
    file_site: PurePath
    content: str
