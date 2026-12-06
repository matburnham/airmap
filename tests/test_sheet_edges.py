"""Airspace names and VRP boxes at the edges of a sheet."""
from shapely.geometry import LineString, Point, box

from airmap.render import sheet_edges as E

FRAME = box(-35000, -22000, 35000, 22000)


def region(geom):
    return ({"label": "D 1500'+", "name": "TEST CTA 2", "cls": "D"}, geom)


def test_airspace_covering_the_sheet_is_named_inside():
    """No edge on the sheet, so no edge to carry the name."""
    got = E.inner_names([region(box(-90000, -90000, 90000, 90000))], [], [], FRAME)
    assert len(got) == 1 and FRAME.contains(got[0][1])
    assert got[0][0] == {"label": "D 1500'+", "name": "TEST CTA", "cls": "D",
                         "limits": "1500'+", "stacked": False}


def test_airspace_named_on_a_visible_edge_is_not_named_again():
    r = region(box(-30000, -20000, 30000, 20000))
    edge = LineString([(-29000, 19000), (29000, 19000)])
    assert E.inner_names([r], [edge], [], FRAME) == []
    assert len(E.inner_names([r], [LineString([(-29000, 19000), (-24000, 19000)])], [],
                             FRAME)) == 1                       # too short for the name
    assert E.inner_names([region(box(34000, 0, 80000, 40000))], [], [], FRAME) == []


def test_an_inside_name_lies_wholly_in_its_airspace():
    """A corner of airspace too narrow for the whole name is left unnamed."""
    assert E.inner_names([region(box(-35000, -22000, -31000, 22000))], [], [], FRAME) == []
    wedge = box(-35000, -22000, -10000, 0)
    (_, at), = E.inner_names([region(wedge)], [], [], FRAME)
    w = (E.NAME_CHAR_MM * 17 + E.NAME_EXTRA_MM) * 250
    assert wedge.contains(box(at.x - w / 2, at.y - 600, at.x + w / 2, at.y + 600))


def test_a_name_goes_on_two_lines_to_leave_a_town_clear():
    room = region(box(-35000, -22000, -15000, 22000))           # 80 mm wide
    town = box(-35000, -22000, -25000, 22000)                   # the western half
    (a, at), = E.inner_names([room], [], [], FRAME, [town])
    assert not a["stacked"] and at.x > -26000
    town = box(-35000, -22000, -22000, 22000)                   # leaves 28 mm
    (a, at), = E.inner_names([room], [], [], FRAME, [town])
    assert a["stacked"] and at.x > -22000


def test_vrp_boxes_stay_inside_the_frame():
    """A marker near the right edge, its box placed to the east: moved inside. A marker
    off the map takes its box with it."""
    east = {"name": "SANDBANKS", "aerodrome": "", "label": "SANDBANKS", "dx": 9.0,
            "top": -1.6, "w": 12.0, "h": 3.0}
    got = E.fit_vrps([(east, Point(34000, 0)), (east, Point(36000, 0))], FRAME, {})
    assert len(got) == 1
    a, p = got[0]
    assert FRAME.contains(E.box_of(p, a))


def test_airspace_with_no_placed_name_is_found():
    """A region whose name lines were not placed by QGIS is reported, however many
    names the build planned; one named by a label of its own text is not; slivers at
    the frame are left."""
    named, bare, sliver = (region(box(-30000, -20000, -10000, 0)),
                           region(box(10000, -20000, 30000, 0)),
                           region(box(34400, 0, 40000, 20000)))
    named[0]["label"], bare[0]["label"] = "D 1500'+", "D SFC-2000'"
    placed = [("D 1500'+", LineString([(-25000, -10000), (-15000, -10000)])),
              ("D SFC-2000'", LineString([(-25000, -10000), (-15000, -10000)]))]  # in another
    got = E.unnamed([named, bare, sliver], placed, FRAME)
    assert [a["label"] for a, _ in got] == ["D SFC-2000'"]


def test_name_added_for_a_missing_region(tmp_path):
    big = region(box(-30000, -20000, 30000, 20000))
    (a, seen), = E.unnamed([big], [], FRAME)
    edges = E.Edges(tmp_path / "e.gpkg", lambda x, y: (x / 1e5, y / 1e5), FRAME, [],
                    [big], [])
    assert edges.name_missing([(a, seen)]) == [] and len(edges) == 1
    assert edges.name_missing([(a, box(0, 0, 100, 100))]) == [(a, box(0, 0, 100, 100))]
