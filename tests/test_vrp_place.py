"""VRP name boxes (round 3): centred, wrapped, moved off airspace lines."""
from shapely.geometry import Point, box

from airmap.aero import vrp_place as V


def test_box_moves_off_an_airspace_band():
    p = Point(0, 0)
    band = box(200, -5000, 1200, 5000)       # just east of the point, where the box would go
    got, = V.place([({"name": "Hurst Castle"}, p)], {"airspace": [band]})
    f = V.footprint(p, got["dx"], got["top"], got["w"], got["h"])
    assert not f.intersects(band)
    assert got["label"] == "HURST\nCASTLE"


def test_neighbouring_boxes_do_not_overlap():
    rows = [({"name": "One"}, Point(0, 0)), ({"name": "Two"}, Point(1200, 0))]
    a, b = V.place(rows, {})
    fa = V.footprint(rows[0][1], a["dx"], a["top"], a["w"], a["h"])
    fb = V.footprint(rows[1][1], b["dx"], b["top"], b["w"], b["h"])
    assert fa.intersection(fb).area == 0


def test_leader_only_for_a_box_far_from_its_marker():
    p = Point(0, 0)
    near = {"dx": 6.5, "top": -2.0, "w": 10.0, "h": 5.0}      # 0.7 mm off the marker
    assert V.leader(p, near) is None
    far = V.leader(p, {**near, "dx": 12.0})
    assert round(far.coords[-1][0]) == 7 * 250


def test_a_vrp_at_an_aerodrome_of_its_name_does_not_repeat_it():
    near = [("Beaulieu", Point(250, 0)), ("Ascot Racecourse", Point(0, 0))]
    assert V.at_own_aerodrome("BEAULIEU (DISUSED AD)", Point(0, 0), near)
    assert not V.at_own_aerodrome("ASCOT", Point(0, 0), near)
    assert not V.at_own_aerodrome("BEAULIEU", Point(5000, 0), near)
    got, = V.place([({"name": "BEAULIEU (DISUSED AD)", "named": True}, Point(0, 0))], {})
    assert got["label"] == "VRP"
