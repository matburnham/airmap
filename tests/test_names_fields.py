"""Water names over water, aerodrome field outlines, short strips (round 3)."""
from shapely.geometry import LineString, Point, box

from airmap.aero import aerodromes as AD
from airmap.build import candidates as C


def test_bay_name_moves_off_the_coast():
    land = box(0, 0, 10000, 10000)
    (a, p), = C.place_over_water([({"name": "Test Bay"}, Point(5000, 10000))], land)
    w = len("Test Bay") * C.NAME_CHAR_M / 2
    assert not box(p.x - w, p.y - 300, p.x + w, p.y + 300).intersects(land)
    assert p.distance(Point(5000, 10000)) < 1000


def test_bay_name_without_water_is_dropped():
    assert C.place_over_water([({"name": "Lost Bay"}, Point(0, 0))],
                              box(-1e5, -1e5, 1e5, 1e5)) == []


def test_field_outline_matched_to_aerodrome():
    a = AD.Aerodrome("Strip", -1.0, 51.0, "unlicensed")
    d = AD.Aerodrome("Gone", -1.0, 51.0, "disused")
    near = box(-1.004, 50.997, -0.996, 51.003)
    far = box(-1.2, 51.0, -1.19, 51.01)
    got = AD.fields([a, d], [far, near])
    assert AD.fields([a], [box(-1.0005, 50.9997, -0.9995, 51.0003)]) == []   # too small
    assert [(x.name, g.equals(near)) for x, g in got] == [("Strip", True)]


def test_short_untagged_military_strip_is_not_hard():
    mil = AD.Aerodrome("Down", -1.2, 51.0, "military")
    AD.add_osm_runways([mil], [({}, LineString([(-1.2, 50.997), (-1.2, 51.003)]))])  # 670 m
    assert not mil.runways


def test_neighbouring_bay_names_do_not_overlap():
    land = box(0, 0, 10000, 10000)
    got = C.place_over_water([({"name": "Freshwater Bay"}, Point(5000, 10000)),
                              ({"name": "Compton Bay"}, Point(6000, 10000))], land)
    boxes = [box(p.x - len(a["name"]) * C.NAME_CHAR_M / 2, p.y - C.NAME_LINE_M / 2,
                 p.x + len(a["name"]) * C.NAME_CHAR_M / 2, p.y + C.NAME_LINE_M / 2)
             for a, p in got]
    assert len(got) == 2 and not boxes[0].intersects(boxes[1])
