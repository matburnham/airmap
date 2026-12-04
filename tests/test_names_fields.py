"""Water names over water, aerodrome field outlines, short strips (round 3)."""
from shapely.geometry import LineString, Point, Polygon, box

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


def _box(a, p):
    lines = a["name"].split("\n")
    w = max(map(len, lines)) * C.NAME_CHAR_M / 2
    h = len(lines) * C.NAME_LINE_M / 2
    return box(p.x - w, p.y - h, p.x + w, p.y + h)


def test_neighbouring_bay_names_do_not_overlap_or_swap():
    """Freshwater Bay lies north-west of Compton Bay on a coast running south-east:
    its name must stay on that side (organiser, round 3)."""
    land = Polygon([(0, 6500), (12000, 2500), (12000, 12000), (0, 12000)])
    got = dict((a["name"], p) for a, p in C.place_over_water(
        [({"name": "Freshwater Bay"}, Point(4585, 4970)),
         ({"name": "Compton Bay"}, Point(6396, 4370))], land))
    f, c = got["Freshwater\nBay"], got["Compton\nBay"]
    assert f.x < c.x and f.y > c.y
    assert not _box({"name": "Freshwater\nBay"}, f).intersects(_box({"name": "Compton\nBay"}, c))


def test_long_private_road_kept_outside_urban_only():
    road = [("Long Drive", LineString([(0, 0), (1500, 0)])),
            ("Short Close", LineString([(0, 500), (300, 500)]))]
    got = C.long_named(road, None)
    assert [round(l.length) for l in got] == [1500]
    assert C.long_named(road, box(-10, -10, 1000, 10)) == []   # 500 m left outside town


def test_old_railway_fragments_dropped_and_gaps_bridged():
    pieces = [LineString([(0, 0), (1200, 0)]), LineString([(1500, 0), (2600, 0)]),
              LineString([(9000, 0), (9500, 0)])]
    assert sorted(round(l.length) for l in C.long_runs(pieces)) == [1100, 1200]


def test_bay_name_is_not_moved_across_a_headland():
    """Alum Bay's name must not end up south of the Needles ridge (round 3)."""
    ridge = box(-5000, -700, 5000, 0)
    sea_taken = [box(-5000, 0, 5000, 5000)]          # nothing free on the bay's side
    assert C.place_over_water([({"name": "North Bay"}, Point(0, 10))], ridge, sea_taken) == []
