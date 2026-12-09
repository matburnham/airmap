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
            if c.note == "short":
                continue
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
    assert [c for c in kinds.edge_labels(Page(), [(A, corner)], 110)[0].candidates if c.note != "short"] == []


def test_an_area_name_lies_wholly_inside_its_airspace():
    seen = box(-40, -20, 40, 20)
    lab = kinds.area_label(Page(), "i0", A, seen, 1, "cas_inner")
    assert lab.candidates
    for c in lab.candidates:
        if "outside" not in c.note:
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


def test_limits_alone_when_neither_inside_nor_beside_has_room():
    from shapely.geometry import Polygon
    sliver = Polygon([(0, 0), (30, 0), (0, 3)])
    page = Page()
    page.frame = box(-100, -80, 100, 80)
    full = kinds.area_label(page, "i0", A, sliver, 1, "cas_inner")
    assert full.attrs["name"] == A["name"]          # the name goes beside the sliver, not dropped
    saved = kinds.outside
    try:
        kinds.outside = lambda *a, **k: []           # no room beside it either
        alone = kinds.area_label(page, "i0", A, sliver, 1, "cas_inner")
    finally:
        kinds.outside = saved
    assert alone.attrs["name"] == ""


def test_the_other_side_of_an_airspace_repeats_its_name_only_if_it_is_long():
    north = LineString([(-80, 30), (60, 30)])        # 140 mm: the longest side
    south = LineString([(-80, -30), (40, -30)])      # 120 mm: shorter than a repeat
    got = kinds.edge_labels(Page(), [(A, north), (A, south)], 160)
    assert [l.tier for l in got] == [1]              # named once
    long = kinds.edge_labels(Page(), [(A, north), (A, south)], 100)
    assert len(long) >= 2


def test_a_zone_too_small_for_its_name_is_named_beside_it_with_a_leader_into_it():
    from shapely.geometry import Polygon
    tri = Polygon([(0, 0), (30, 0), (0, 3)])
    lab = kinds.area_label(Page(), "i0", A, tri, 1, "cas_inner")
    outs = [c for c in lab.candidates if "outside" in c.note]
    assert outs and lab.attrs["name"] == A["name"]
    c = outs[0]
    assert not tri.intersects(box(*c.box))
    assert tri.buffer(1e-6).contains(__import__("shapely.geometry", fromlist=["Point"]).Point(*c.leader[:2]))
    assert c.cost >= kinds.OUTSIDE_COST            # the last choice, after every position inside


def test_a_stacked_name_never_goes_outside_its_zone():
    lab = kinds.area_label(Page(), "s0", A, box(-3, -1, 3, 1), 3, "cas_stacked")
    assert not [c for c in lab.candidates if "outside" in c.note]


def test_the_place_word_is_dropped_only_where_the_full_name_does_not_fit():
    assert kinds.short_name("FARNBOROUGH CTA") == "CTA"
    assert kinds.short_name("LONDON GATWICK CTR") == "CTR"
    assert kinds.short_name("LTMA") == ""
    big = kinds.area_label(Page(), "i0", A, box(-40, -20, 40, 20), 1, "cas_inner")
    assert not [c for c in big.candidates[:1] if "short" in c.note]      # room: the full name first
    narrow = box(-14, -4, 14, 4)                                          # too small for "SOLENT CTA", room for "CTA"
    lab = kinds.area_label(Page(), "i1", A, narrow, 1, "cas_inner")
    inside = [c for c in lab.candidates if "outside" not in c.note]
    assert inside and all("short" in c.note for c in inside)
    assert lab.attrs["short_name"] == "CTA"


def test_a_short_name_is_what_is_written():
    from types import SimpleNamespace as NS
    from airmap.labels import write
    lab = NS(attrs={"name": "SOLENT CTA", "short_name": "CTA"})
    assert write._name(lab, NS(note="short")) == "CTA"
    assert write._name(lab, NS(note="stacked")) == "SOLENT CTA"


def test_along_a_boundary_the_type_alone_is_tried_where_the_full_name_does_not_fit():
    w = measure.html_mm("cas", kinds.cas_html("SOLENT CTA", "D", "2000'-5500'"))[0]
    ws = measure.html_mm("cas", kinds.cas_html("CTA", "D", "2000'-5500'"))[0]
    L = (w * 1.04 + ws * 1.04) / 2                       # room for the short name only
    lab = kinds.edge_labels(Page(), [(A, LineString([(0, 0), (L, 0)]))], 160)[0]
    assert lab.candidates and all(c.note == "short" for c in lab.candidates)
    both = kinds.edge_labels(Page(), [(A, LineString([(-60, 0), (60, 0)]))], 160)[0]
    assert both.candidates and all(c.note == "" for c in both.candidates)       # the full name first
    assert both.extra and all(c.note == "short" for c in both.extra)            # the type alone held back
    assert min(c.cost for c in both.extra) >= kinds.SHORT_COST


def test_airspace_on_a_zone_may_be_named_beside_it_where_the_top_is_the_same():
    """A name over a control zone may also go over a neighbour that stops at the same height,
    but not over one with another top, nor over a piece that does not reach the zone."""
    from shapely.geometry import box
    from airmap.labels import run
    row = lambda label, type_, lower, upper, g: ({"label": label, "type": type_, "lower_ft": lower,
                                                  "upper_ft": upper}, g)
    cas = [row("CTR", "CTR", 0, 3500, box(0, 0, 40, 40)),
           row("TMA 3500+", "TMA", 3500, 19500, box(0, -80, 100, 40)),
           row("CTA S", "CTA", 2500, 3500, box(0, -40, 40, 0)),       # beside the zone, same top
           row("CTA low", "CTA", 1500, 2500, box(40, 0, 60, 40)),     # another top
           row("CTA far", "CTA", 2500, 3500, box(80, -80, 100, -60))]  # same top, apart
    (a, seen), = run._stacked_areas(cas, box(-200, -200, 200, 200))
    assert a["label"] == "TMA 3500+"
    assert seen.equals(box(0, -40, 40, 40))
