import pytest

from relic.zone._core.keepers import Keepers, RelicKeeper


@pytest.fixture(params=Keepers.ALL.value)
def keeper_types(request: pytest.FixtureRequest) -> type[RelicKeeper]:
    keeper_cls = request.param
    if not isinstance(keeper_cls, type):
        raise TypeError("got non-type param")
    if not issubclass(keeper_cls, RelicKeeper):
        raise ValueError("got non keeper type param")
    return keeper_cls
