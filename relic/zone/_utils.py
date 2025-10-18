from collections.abc import Iterable
from typing import Any


class RecordQuery:
    def __init__(self, records: Iterable):
        self._records = list(records)  # materialize 一次，之後快取用

    def latest(self) -> Any | None:
        return self._records[-1] if self._records else None

    def oldest(self) -> Any | None:
        return self._records[0] if self._records else None

    def sorted_by_commit(self, reverse: bool = False):
        return sorted(self._records, key=lambda r: r.registered_commit, reverse=reverse)

    def filter_by_pred(self, pred_fn):
        return [r for r in self._records if pred_fn(r)]

    def __iter__(self):
        return iter(self._records)

    def __len__(self):
        return len(self._records)
