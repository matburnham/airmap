"""Spot heights: only summits that stand out (prominence trial)."""
import numpy as np
from shapely.geometry import Point

from airmap.build import terrain as T


def test_prominence_is_the_drop_to_the_saddle():
    #       summit A 100        saddle 40       summit B 70
    row = np.array([0, 50, 100, 60, 40, 55, 70, 30, 0], dtype="float32")
    got = T.prominence(np.vstack([np.zeros_like(row), row, np.zeros_like(row)]))
    by_col = {i % len(row): p for i, p in got.items()}
    assert by_col[2] == 100          # the highest: down to the lowest ground
    assert by_col[6] == 30           # 70 down to the 40 saddle


def test_surveyed_point_takes_its_summit_prominence():
    a = np.zeros((20, 20), dtype="float32")
    a[10, 10] = 500
    gt = (0, 50, 0, 1000, 0, -50)
    summits = T.prominence(a)
    assert T.point_prominence(a, gt, 525, 475, 505, summits) == 500
    assert T.point_prominence(a, gt, 525, 475, 700, summits) == 0   # height disagrees


def test_selection_by_prominence_and_spacing():
    c = [(900, 400, Point(0, 0)), (890, 300, Point(500, 0)),       # too close to 900
         (950, 40, Point(9000, 0)),                                # a shoulder
         (300, 200, Point(5000, 0))]                               # low but distinct
    assert [a["ft"] for a, _ in T.select_spots(c)] == [900, 300]
