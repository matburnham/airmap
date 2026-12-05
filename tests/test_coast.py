"""Trap 2: coast-following boundaries stored as chords (PLAN 5.6), on real features."""
import pytest
from shapely.geometry import LineString, Point

from airmap.aero import aixm, coast
from airmap.aero import select as S


@pytest.fixture(scope="module")
def coastal():
    out = {}
    for a in aixm.parse():
        if S.layer(a) and any(coast.COAST_NOTE.search(v.note)
                              for s in a.segments for v in s.vertices):
            fx = coast.CoastFixer(a.name)
            out.setdefault(a.name, []).append((a, aixm.polygon(a, fx), fx.report))
    return out


def test_coast_notes_detected(coastal):
    assert {"PORTLAND", "SHOEBURYNESS", "LYME BAY NORTH", "RAASAY",
            "CAPE WRATH (SOUTH EAST)"} <= set(coastal)


def test_portland_follows_the_coast(coastal):
    """St Alban's Head to Durlston: the chord is replaced by the coast, and every
    replacement point lies on the Zoomstack coastline (within simplification)."""
    (a, poly, report), = coastal["PORTLAND"]
    (case,) = report
    assert case["status"] == "coast"
    coords = list(poly.exterior.coords)[:-1]  # open ring
    def idx(pt):
        return min(range(len(coords)), key=lambda i: (coords[i][0] - pt[0]) ** 2
                   + (coords[i][1] - pt[1]) ** 2)
    i, j = idx(case["from"]), idx(case["to"])
    run = coords[i:j + 1] if i < j else coords[i:] + coords[:j + 1]
    assert len(run) > 20  # the coast, not a two-point chord
    pts = [Point(coast.TO_BNG.transform(*c)) for c in run]
    b = (min(p.x for p in pts) - 2000, min(p.y for p in pts) - 2000,
         max(p.x for p in pts) + 2000, max(p.y for p in pts) + 2000)
    land = coast.unary_union([g for _, g in coast.read(coast.ZS, "land", b)])
    assert max(land.boundary.distance(p) for p in pts[1:-1]) < 2 * coast.SIMPLIFY_M + 1
    chord = LineString([case["from"], case["to"]])
    assert poly.is_valid and chord.length > 0


def test_islands_and_inlets_follow_the_coast_generically(coastal):
    """Raasay/Rona (two islands: walk one, cross Caol Rona, walk the other) and Cape
    Wrath SE (literally round Loch Eriboll) follow the coast with no hand tracing, and
    are listed for checking against the chart."""
    raasay = [c for _, _, r in coastal["RAASAY"] for c in r if "Rona" in c["note"]]
    (case,) = raasay
    assert case["status"] == "coast" and "crosses" in case["check"]
    assert 33000 < case["coast_m"] < 37000
    (a, poly, r), = coastal["CAPE WRATH (SOUTH EAST)"]
    assert r[0]["status"] == "coast" and "longer" in r[0]["check"]
    assert 90000 < r[0]["coast_m"] < 100000
    assert all(p.is_valid for _, p, _ in coastal["RAASAY"]) and poly.is_valid


def test_east_coast_picks_the_east_side_of_an_island():
    island = coast.Point(0, 0).buffer(1000)
    p, q = coast.Point(0, -1000), coast.Point(0, 1000)
    frame = coast.box(-5000, -5000, 5000, 5000)
    for word, sign in (("east", 1), ("west", -1)):
        path, hop = coast.coast_path(island, p, q, frame, word)
        assert hop == 0 and path.centroid.x * sign > 500


def _coastal(a):
    return any(coast.COAST_NOTE.search(v.note) for s in a.segments for v in s.vertices)


def test_other_along_notes_are_reported():
    """'then along the river' (Ballykinler, NI) is not walked, but it is listed."""
    (a,) = [a for a in aixm.parse() if a.name.strip() == "BALLYKINLER"]
    fx = coast.CoastFixer(a.name)
    aixm.polygon(a, fx)
    (case,) = fx.report
    assert "river" in case["note"] and case["status"].startswith("chord kept")


def test_no_land_near_the_vertices_is_reported(monkeypatch):
    monkeypatch.setattr(coast, "read", lambda *a, **k: [])
    (a,) = [a for a in aixm.parse() if a.name.strip() == "PORTLAND" and _coastal(a)]
    fx = coast.CoastFixer(a.name)
    aixm.polygon(a, fx)
    assert fx.report[0]["status"] == "chord kept: no land near the vertices"


def test_repaired_ring_is_reported():
    """Shoeburyness: the coast walk leaves a sliver; the area dropped is reported."""
    (a,) = [a for a in aixm.parse() if a.name.strip() == "SHOEBURYNESS" and _coastal(a)]
    repairs = []
    poly = aixm.polygon(a, coast.CoastFixer(a.name), repairs)
    assert poly.is_valid
    (r,) = repairs
    assert r["airspace"] == "SHOEBURYNESS" and r["km2_dropped"] < 0.05
