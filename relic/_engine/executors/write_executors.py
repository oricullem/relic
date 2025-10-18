from ..actions import WriteAction
from .base import Executor


class DryRunWriteExecutor(Executor[WriteAction]):

    def execute(self, action: WriteAction):
        print(f"write to file `{action.file_site}`: {action.content}")
