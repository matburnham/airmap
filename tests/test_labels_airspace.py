"""Airspace names in the placer (docs/LABELS.md 6e)."""
import pytest

pytest.importorskip("qgis.core")
from shapely.geometry import LineString, box  # noqa: E402

from airmap.labels import kinds, measure  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def app(qgis_app):
    return qgis_app


class Page:
    frame = box(-100, -80, 100, 80)

    def inside(self, b):
        return True


A = {"label": "D 2000'-5500'", "name": "SOLENT CTA", "cls": "D", "limits": "2000'-5500'"}


def test_html_label_is_measured_from_its_document():
    one = measure.html_mm("cas", kinds.cas_html("SOLENT CTA", "D", "2000'-5500'"))
    two = measure.html_mm("cas", kinds.cas_html("SOLENT CTA", "D", "2000'-5500'", True))
    assert 25 < one[0] < 45
    assert two[0] < one[0] and two[1] > 1.6 * one[1]


def test_a_stretch_is_as_long_as_the_text_and_inside_the_page():
    labels = kinds.edge_labels(Page(), [(A, LineString([(-120, 0), (120, 0)]))], 110)
    w = measure.html_mm("cas", kinds.cas_html("SOLENT CTA", "D", "2000'-5500'"))[0]
    assert labels and labels[0].tier == 1
    for lab in labels:
        for c in lab.candidates:
            assert abs(c.geom.length - 1.04 * w) < 0.01
            x0, y0, x1, y1 = c.geom.bounds
            assert -100 <= x0 and x1 <= 100


def test_a_long_edge_carries_a_name_about_every_so_often_and_a_short_one_none():
    long = kinds.edge_labels(Page(), [(A, LineString([(-95, 0), (95, 0)]))], 80)
    assert len(long) == 2 and sorted(l.tier for l in long) == [1, 2]
    once = kinds.edge_labels(Page(), [(A, LineString([(-95, 0), (95, 0)]))], 160)   # one name on a short outline
    assert len(once) == 1
    short = kinds.edge_labels(Page(), [(A, LineString([(0, 0), (20, 0)]))], 110)
    assert short == []


def test_a_stretch_that_turns_sharply_is_not_a_candidate():
    corner = LineString([(-30, 0), (0, 0), (0, 30)])
    assert kinds.edge_labels(Page(), [(A, corner)], 110)[0].candidates == []


def test_an_area_name_lies_wholly_inside_its_airspace():
    seen = box(-40, -20, 40, 20)
    lab = kinds.area_label(Page(), "i0", A, seen, 1, "cas_inner")
    assert lab.candidates
    for c in lab.candidates:
        assert seen.contains(box(*c.box))
    assert any(c.note == "stacked" for c in lab.candidates)


def test_a_thin_slanted_strip_is_named_with_the_text_turned():
    from shapely.affinity import rotate
    strip = rotate(box(-20, -7, 20, 7), 60, origin=(0, 0))      # 14 mm wide, 40 long, slanted
    lab = kinds.area_label(Page(), "i0", A, strip, 1, "cas_inner")
    assert lab.candidates and lab.attrs["name"] == A["name"]
    c = lab.candidates[0]
    assert c.angle and c.anchor is not None
    assert strip.buffer(1e-6).contains(box(*c.box)) or strip.buffer(1e-6).intersects(box(*c.box))


def test_a_sliver_that_cannot_hold_the_name_gets_its_limits_alone():
    from shapely.geometry import Polygon
    sliver = Polygon([(0, 0), (30, 0), (0, 3)])
    lab = kinds.area_label(Page(), "i0", A, sliver, 1, "cas_inner")
    assert lab.attrs["name"] == ""
