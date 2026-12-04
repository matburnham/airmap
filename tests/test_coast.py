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


def test_unresolvable_cases_keep_the_chord_and_are_reported(coastal):
    statuses = [c["status"] for _, _, r in coastal["RAASAY"] for c in r]
    assert any(s.startswith("chord kept") for s in statuses)
    (_, _, r), = coastal["CAPE WRATH (SOUTH EAST)"]
    assert r[0]["status"].startswith("chord kept")
