import pytest
from collections import Counter

from airmap.build import obstacles


@pytest.fixture(scope="module")
def rows():
    try:
        return list(obstacles.parse())
    except IndexError:
        pytest.skip("obstacle dataset not fetched")


def test_no_cranes(rows):
    assert not any(a["type"] == "CRANE" for a, _ in rows)


def test_green_park_turbine_matches_chart(rows):
    # Chart (2023 Sheet 8 and the legend example): 519 (394), single unlit turbine.
    near = [a for a, p in rows if abs(p.y - 51.4187) < 0.001 and abs(p.x + 0.9856) < 0.001]
    assert near and near[0]["elev_ft"] == 519 and near[0]["agl_ft"] == 394
    assert near[0]["cls"] == "turbine" and not near[0]["lit"]


def test_all_at_least_328ft(rows):
    assert min(a["agl_ft"] for a, _ in rows) >= 328


def test_counts(rows):
    c = Counter(a["cls"] for a, _ in rows)
    assert c["turbine"] == 9157 and c["multiple"] > 0 and c["high"] > 0
