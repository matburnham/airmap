from shapely.geometry import LineString, box

from airmap.build.candidates import coastal_cliffs

CLIP = box(0, 0, 10000, 10000)
LAND = box(0, 5000, 10000, 10000)  # coast along y = 5000


def test_coastal_cliff_kept_with_direction():
    out = coastal_cliffs([LineString([(1000, 5050), (2000, 5050)])], LAND, CLIP)
    assert len(out) == 1
    assert out[0].coords[0][0] < out[0].coords[-1][0]


def test_inland_and_short_cliffs_dropped():
    inland = LineString([(1000, 8000), (3000, 8000)])
    short = LineString([(5000, 5050), (5200, 5050)])
    assert coastal_cliffs([inland, short], LAND, CLIP) == []


def test_nearby_pieces_add_up():
    pieces = [LineString([(1000 + 350 * i, 5050), (1250 + 350 * i, 5050)]) for i in range(3)]
    assert len(coastal_cliffs(pieces, LAND, CLIP)) == 3


def test_sheet_edge_is_not_coast():
    edge = LineString([(1000, 9950), (3000, 9950)])  # along the clip edge, inland
    assert coastal_cliffs([edge], LAND, CLIP) == []
