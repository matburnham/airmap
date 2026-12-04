"""Roundabouts from Open Roads links (organiser, Phase 3 round 1)."""
from shapely.geometry import Point

from airmap.build import candidates as C
from airmap.build.landmarks import classify


def ring(x, r, cls):
    c = Point(x, 0).buffer(r).exterior.coords
    n = len(c) // 2
    from shapely.geometry import LineString
    return [({"road_classification": cls}, LineString(c[:n + 1])),
            ({"road_classification": "Not Classified"}, LineString(c[n:]))]


def test_touching_links_make_one_roundabout_on_main_roads_only():
    rows = ring(0, 30, "A Road") + ring(500, 30, "Not Classified") + ring(1000, 8, "B Road")
    got = C.roundabout_points(rows)
    assert len(got) == 1                           # minor-only and mini ones dropped
    assert abs(got[0][1].x) < 1 and got[0][0]["diameter_m"] == 60


def test_services_classified():
    assert classify({"highway": "services"}) == "services"


def test_overlapping_roundabouts_keep_the_largest():
    got = C.roundabout_points(ring(0, 20, "A Road") + ring(200, 60, "A Road"))
    assert [a["diameter_m"] for a, _ in got] == [120]
