"""Placement blocks for areas too large to place in one go (docs/LABELS.md step 11)."""
from airmap.render.sheet_edges import blocks_of


def test_one_block_when_it_fits():
    (b,) = blocks_of(400, 300, 600, 60)
    assert b[:4] == (-200, -150, 200, 150) and b[4] == b[:4]


def test_owned_parts_tile_the_area_and_frames_overlap():
    plan = blocks_of(1300, 500, 600, 60)
    assert len(plan) == 3
    area = sum((o[2] - o[0]) * (o[3] - o[1]) for *_, o in plan)
    assert abs(area - 1300 * 500) < 1e-6
    for x0, y0, x1, y1, o in plan:
        assert x1 - x0 <= 600 + 1e-6
        assert x0 <= o[0] and x1 >= o[2]
    assert plan[0][2] > plan[1][4][0]            # the first frame reaches into the second's part
    assert plan[0][0] == -650 and plan[-1][2] == 650    # nothing past the area's edge
