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


def test_turbines_know_their_farm():
    from shapely.geometry import Point
    from airmap.aero import obstacle_groups as G
    rows = [({"cls": "turbine", "elev_ft": 400 + i, "agl_ft": 330}, Point(-3 + i * 0.005, 55))
            for i in range(12)]
    rows.append(({"cls": "turbine", "elev_ft": 900, "agl_ft": 330}, Point(-2, 55)))
    farms = G.wind_farms(rows)
    assert len(farms) == 1 and farms[0][0]["major"]
    assert all(a["farm"] == 1 and a["farm_major"] for a, _ in rows[:12])
    assert [a["farm_top"] for a, _ in rows[:12]].count(True) == 1 and rows[11][0]["farm_top"]
    assert rows[12][0]["farm"] == 0 and not rows[12][0]["farm_top"]


def test_neighbouring_masts_become_one_multiple_symbol():
    """The two Rowridge masts on the Isle of Wight, about 120 m apart (round 3)."""
    from shapely.geometry import Point
    def mast(elev, lon, lit=False, cls="single", type="TOWER"):
        return ({"cls": cls, "type": type, "elev_ft": elev, "agl_ft": elev - 450, "lit": lit},
                Point(lon, 50.6767))
    rows = [mast(960, -1.3687, lit=True), mast(1080, -1.3704), mast(500, -1.30),
            mast(700, -1.3705, cls="turbine", type="WINDMILL")]
    got, notes = G.combine(rows)
    group = [r for r in got if r[0]["cls"] == "multiple"]
    assert len(got) == 3 and len(notes) == 1
    (a, p), = group
    assert (a["elev_ft"], a["agl_ft"], a["lit"], p.x) == (1080, 630, True, -1.3704)


def test_a_string_of_masts_does_not_chain():
    from shapely.geometry import Point
    def mast(elev, lon):
        return ({"cls": "single", "type": "TOWER", "elev_ft": elev, "agl_ft": 400,
                 "lit": False}, Point(lon, 51.0))
    # about 1.2 km between neighbours: the middle one joins the highest, the third stays
    got, _ = G.combine([mast(900, -1.000), mast(500, -0.983), mast(700, -0.966)])
    assert sorted((a["elev_ft"], a["cls"]) for a, _ in got) == [(700, "single"),
                                                                (900, "multiple")]


def _line_of_turbines(n, spacing_m, ground_ft, x0=400000):
    from shapely.geometry import Point
    return [({"cls": "turbine", "elev_ft": ground_ft + 400, "agl_ft": 400},
             Point(*G.TO_LL.transform(x0 + i * spacing_m, 500000))) for i in range(n)]


def test_offshore_turbines_1500_m_apart_form_a_farm_and_onshore_ones_do_not():
    sea = _line_of_turbines(6, 1500, 0)
    assert len(G.wind_farms(sea)) == 1 and all(a["farm"] == 1 for a, _ in sea)
    land = _line_of_turbines(6, 1500, 400)
    assert G.wind_farms(land) == [] and all(a["farm"] == 0 for a, _ in land)


def test_an_onshore_turbine_does_not_join_an_offshore_farm():
    sea = _line_of_turbines(5, 1500, 0)
    one = _line_of_turbines(1, 1500, 400, x0=400000 + 5 * 1500)
    G.wind_farms(sea + one)
    assert one[0][0]["farm"] == 0 and all(a["farm"] == 1 for a, _ in sea)


def test_sea_farms_3_km_apart_stay_separate():
    a = _line_of_turbines(5, 1500, 0)
    b = _line_of_turbines(5, 1500, 0, x0=400000 + 4 * 1500 + 3000)
    assert len(G.wind_farms(a + b)) == 2
