from shapely.geometry import LineString, MultiLineString

from airmap.build.candidates import eastward_runs


def east(l):
    xs = [x for x, _ in l.coords]
    return all(b >= a for a, b in zip(xs, xs[1:]))


def test_westward_line_is_reversed():
    (r,) = eastward_runs(LineString([(10, 0), (5, 1), (0, 2)]))
    assert list(r.coords) == [(0, 2), (5, 1), (10, 0)]


def test_zigzag_split_into_eastward_runs():
    g = LineString([(0, 0), (5, 0), (5, 5), (2, 8), (0, 10), (6, 12)])
    runs = eastward_runs(g)
    assert len(runs) == 3 and all(east(r) for r in runs)
    assert abs(sum(r.length for r in runs) - g.length) < 1e-9


def test_multilinestring():
    g = MultiLineString([[(0, 0), (1, 0)], [(3, 0), (2, 0)]])
    assert all(east(r) for r in eastward_runs(g))


def test_north_south_wiggle_not_split():
    g = LineString([(0, 0), (0.1, 5), (0.05, 10), (0.15, 15)])
    assert len(eastward_runs(g)) == 1
