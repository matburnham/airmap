"""Wind farms and inferred cables from the NATS obstacle points."""
import pytest

from airmap.aero import obstacle_groups as G
from airmap.build import obstacles


@pytest.fixture(scope="module")
def rows():
    return list(obstacles.parse())


def test_wind_farms(rows):
    wf = G.wind_farms(rows)
    assert 300 < len(wf) < 700
    assert all(a["n"] >= G.WIND_MIN for a, _ in wf)
    assert sum(a["n"] for a, _ in wf) <= sum(1 for a, _ in rows if a["cls"] == "turbine")


def test_thames_crossing_cable(rows):
    """The Thames crossing pylons (633-640 ft) carry three different remarks but are
    one crossing: they must be joined."""
    spans = [a for a, g in G.cables(rows) if 0.28 < g.centroid.x < 0.31 and 51.45 < g.centroid.y < 51.48]
    assert len(spans) >= 2 and all(a["inferred"] for a in spans)


def test_no_long_spans(rows):
    assert all(a["span_m"] <= G.CABLE_MAX_M for a, _ in G.cables(rows))
