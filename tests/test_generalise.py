from shapely.geometry import LineString, box

from airmap.build import generalise as G


def test_close_merges_near_blocks():
    # Two 500 m blocks 100 m apart merge with close=60 (gap < 2 x close).
    parts = G.area_recipe([box(0, 0, 500, 500), box(600, 0, 1100, 500)], close=60)
    assert len(parts) == 1


def test_close_keeps_far_blocks_apart():
    parts = G.area_recipe([box(0, 0, 500, 500), box(800, 0, 1300, 500)], close=60)
    assert len(parts) == 2


def test_drops_small_parts_and_holes():
    big = box(0, 0, 1000, 1000).difference(box(400, 400, 420, 420))  # 400 m^2 hole
    parts = G.area_recipe([big, box(5000, 0, 5010, 10)], min_area=1000, min_hole=1000)
    assert len(parts) == 1 and len(parts[0].interiors) == 0


def test_line_recipe_merges_and_filters():
    ls = [LineString([(0, 0), (100, 0)]), LineString([(100, 0), (300, 0)]),
          LineString([(1000, 0), (1050, 0)])]
    out = G.line_recipe(ls, min_length=200)
    assert len(out) == 1 and abs(out[0].length - 300) < 1e-6


def test_chaikin_keeps_closed_ring_closed():
    ring = LineString([(0, 0), (100, 0), (100, 100), (0, 100), (0, 0)])
    assert G.chaikin_line(ring, 2).is_closed
