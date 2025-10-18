import os
from pathlib import Path, PurePath

from relic.config import get_config
from relic.zone._core.keepers.linear import SimpleLinearRelicKeeper
from relic.zone._core.scouts import RelicScout
from relic.zone._core.zone_types import Trace, TraceStatus


def test_scout_scouting_everywhere(simple_repo_with_toml: Path) -> None:
    """
    To test the scout is scout over the whole zone,
    not only the current cwd.
    """
    zone = get_config().zones[0]
    os.chdir("src/model")  # expect scout to find traces in src too

    # prepare expected result

    trace1 = Trace(
        zone=zone,
        site=PurePath("src/config.yaml"),
        status=TraceStatus.UNREGISTERED,
    )
    trace2 = Trace(
        zone=zone,
        site=PurePath("src/model/model1.pt"),
        status=TraceStatus.UNREGISTERED,
    )

    # test scout

    keeper = SimpleLinearRelicKeeper(zone)
    scout = RelicScout(zone, keeper)
    res = list(scout.scout())

    for test_trace, expected_trace in zip(sorted([trace1, trace2]), sorted(res), strict=True):
        assert test_trace.zone == expected_trace.zone
        assert test_trace.site == expected_trace.site
        assert test_trace.status == expected_trace.status

    # os.rename("dir2/file2.txt", "dir2/file2_renamed.txt")
