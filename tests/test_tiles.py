"""Web tile arithmetic and zoom-out averaging (docs/WEB.md)."""
import re
from math import cos, radians

import numpy as np
import pytest

from airmap.paths import ROOT
from airmap.web import tilemath as T
from airmap.web import tiles


def test_known_tile():
    # The zoom 12 tile holding 50.85 N 1.45 W.
    assert (T.tile_x(-1.45, 12), T.tile_y(50.85, 12)) == (2031, 1373)
    assert T.row_lat(1373, 12) > 50.85 > T.row_lat(1374, 12)


def test_snapped_covers_the_box_and_is_stable():
    box = (-2.2, 50.5, -0.7, 51.2)
    w, s, e, n = T.snapped(box)
    assert w <= -2.2 and s <= 50.5 and e >= -0.7 and n >= 51.2
    again = T.tile_range(tiles.shrunk((w, s, e, n)))
    assert again == T.tile_range(box)


@pytest.mark.parametrize("lat", [50.0, 54.0, 59.0])
def test_a_paper_millimetre_is_250_m_across_a_band(lat):
    """Across the tallest band, a paper size drawn at its resolution covers within 1.5%
    of its true ground size."""
    y0 = T.tile_y(lat, T.Z_MAX)
    dpi = T.band_dpi(y0, y0 + T.MOST_ROWS)
    for y in (y0, y0 + T.MOST_ROWS):
        px_m = T.tile_size_m(T.Z_MAX) / T.TILE * cos(radians(T.row_lat(y, T.Z_MAX)))
        assert dpi / 25.4 * px_m == pytest.approx(250.0, rel=0.015)


def test_a_region_is_one_band_and_taller_areas_are_cut_evenly():
    assert T.bands(1367, 1381) == [(1367, 1381)]
    got = T.bands(1300, 1345)
    assert [y for a, b in got for y in range(a, b)] == list(range(1300, 1345))
    assert [b - a for a, b in got] == [15, 15, 15]


def test_halving_ignores_empty_ground():
    a = np.zeros((2, 2, 4), np.uint8)
    a[0, 0] = (200, 100, 50, 255)
    assert tiles.halve(a)[0, 0].tolist() == [200, 100, 50, 64]


def test_pyramid_places_children():
    child = np.full((256, 256, 4), 255, np.uint8)
    (key, tile), = tiles.pyramid({(5, 7): child}).items()
    assert key == (2, 3)
    assert tile[200, 200, 3] == 255 and tile[0, 0, 3] == 0     # south-east quarter


def test_the_viewer_asks_only_for_what_the_tile_build_writes():
    """The web app and the data are updated separately; airmap-info.json joins them."""
    page = (ROOT / "deploy" / "web" / "index.html").read_text()
    written = tiles.description(tiles.notices(), (-2.0, 50.5, -1.0, 51.0))
    assert set(re.findall(r"\bc\.([a-z_]+)", page)) <= set(written)


def test_notices_carry_the_placers_problems_and_say_when_the_map_is_incomplete():
    extra = [{"source": "sheet", "item": "CTA E 4500'-5500'", "problem": "QGIS could not fit it",
              "effect": "'CTA E 4500'-5500'' NOT PRINTED on this sheet", "bbox": None}]
    info = tiles.notices((-2.0, 50.5, -1.0, 51.0), extra=extra)
    assert any("4500'-5500'" in w for w in info["warnings"])
    assert info["incomplete"] is True
    assert isinstance(info["others"], str)
    assert not any(w.startswith("INCOMPLETE MAP") or "other warnings" in w for w in info["warnings"])
