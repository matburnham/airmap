"""The label placer on made-up pages (docs/LABELS.md 7.1). No QGIS drawing."""
import random

from shapely.geometry import box, LineString

from airmap.labels import candidates as C
from airmap.labels.costmap import CostMap
from airmap.labels.model import Label, Candidate, MUST, NAVIGATION, DETAIL
from airmap.labels.solve import price, solve


def lab(i, tier, anchor, size=(10, 3), reach=6, kind="town"):
    return Label(id=i, kind=kind, text=i, tier=tier, anchor=anchor,
                 candidates=C.ring(anchor, size, reach))


def ok(b):
    return -50 <= b[0] and b[2] <= 50 and -50 <= b[1] and b[3] <= 50


def run(labels, fixed=(), cm=None, w=None):
    price(labels, list(fixed), cm, w or {}, ok)
    return solve(labels)


def test_costmap_box_over_a_line_costs_weight_times_area():
    cm = CostMap((-20, -20, 20, 20), 0.25)
    cm.add_lines("line", [LineString([(-20, 0), (20, 0)])], 0.5)
    c = cm.cost([(-5, -5, 5, 5), (-5, 3, 5, 8)], {"line": 3.0})
    assert abs(c[0] - 3.0 * 10 * 0.5) < 0.3
    assert c[1] == 0


def test_costmap_polygon_area():
    cm = CostMap((-20, -20, 20, 20), 0.25)
    cm.add_polygons("land", [box(0, -20, 20, 20)])
    assert abs(cm.area("land", [(-5, -5, 5, 5)])[0] - 50) < 0.5


def test_same_result_for_any_input_order():
    rnd = random.Random(1)
    pts = [(rnd.uniform(-30, 30), rnd.uniform(-30, 30)) for _ in range(40)]
    def result(order):
        labels = [lab(f"L{i}", 2 + i % 2, pts[i]) for i in order]
        run(labels)
        return {l.id: (l.chosen.box if l.placed else None) for l in labels}
    a = list(range(40))
    b = a[:]
    rnd.shuffle(b)
    assert result(a) == result(b)


def test_tier_one_is_never_dropped_and_overlap_is_reported():
    # Five tier 1 labels at one spot cannot all fit apart within reach 0; they overlap.
    labels = [lab(f"M{i}", MUST, (0, 0), reach=0) for i in range(5)]
    run(labels)
    assert all(l.placed for l in labels)
    assert any(l.overlap for l in labels)


def test_lower_tier_gives_way_to_tier_one():
    t1 = lab("A", MUST, (0, 0), reach=0)
    t3 = [lab(f"v{i}", DETAIL, (0, 0), reach=0) for i in range(3)]
    run(t3 + [t1])
    assert t1.placed and not t1.overlap
    assert sum(l.placed for l in t3) < 3 or all(not _hit(l, t1) for l in t3 if l.placed)


def _hit(a, b):
    x, y = a.chosen.box, b.chosen.box
    return x[0] < y[2] and y[0] < x[2] and x[1] < y[3] and y[1] < x[3]


def test_repair_fits_two_names_that_compete_for_one_spot():
    # Two bays whose first choices are the same box; the second can use another.
    size = (8, 3)
    a = Label("a", "water", "a", NAVIGATION, (0, 0), [Candidate((0, 0, 8, 3), 0)])
    b = Label("b", "water", "b", NAVIGATION, (0, 0),
              [Candidate((0, 0, 8, 3), 0), Candidate((0, 5, 8, 8), 1)])
    run([a, b])
    assert a.placed and b.placed and not _hit(a, b)


def test_town_moves_out_over_the_sea():
    cm = CostMap((-50, -50, 50, 50), 0.25)
    cm.add_polygons("built_up", [box(-50, -50, 50, 0)])      # land and docks below, sea above
    t = lab("COAST", NAVIGATION, (0, 0), size=(12, 2.5), reach=6)
    run([t], cm=cm, w={"built_up": 1.5})
    assert t.chosen.box[1] >= -0.01      # the label is over the sea


def test_label_that_would_cross_the_frame_takes_a_position_inside():
    t = lab("EDGE", NAVIGATION, (49, 0), size=(12, 3))
    run([t])
    assert t.placed and t.chosen.box[2] <= 50


def test_nothing_covers_a_fixed_box():
    t = lab("X", NAVIGATION, (0, 0))
    fixed = [(1, -2, 15, 2)]
    run([t], fixed=fixed)
    assert t.placed and not (t.chosen.box[0] < 15 and t.chosen.box[2] > 1 and
                             t.chosen.box[1] < 2 and t.chosen.box[3] > -2)
