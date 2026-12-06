"""Labels made for towns and aerodromes (docs/LABELS.md 4.3, 6)."""
import pytest

pytest.importorskip("qgis.core")
from shapely.geometry import Point  # noqa: E402

from airmap.labels import kinds  # noqa: E402
from airmap.labels.model import MUST  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def app(qgis_app):
    return qgis_app


class FakePage:
    def on_page(self, x, y):
        return abs(x) < 100 and abs(y) < 100


def test_a_name_stays_nearer_its_own_place_than_another():
    rows = [({"name": "Totland Bay", "rank": 3}, Point(0, 0)),
            ({"name": "Colwell Bay", "rank": 3}, Point(6, 0))]
    labels = kinds.place_labels(FakePage(), rows)
    from shapely.geometry import box
    for lab, own, other in ((labels[0], Point(0, 0), Point(6, 0)), (labels[1], Point(6, 0), Point(0, 0))):
        assert lab.candidates
        for c in lab.candidates:
            assert box(*c.box).distance(own) <= box(*c.box).distance(other)


def test_cities_and_towns_are_tier_two_and_villages_tier_three():
    rows = [({"name": "BRISTOL", "rank": 1}, Point(0, 0)), ({"name": "Frome", "rank": 2}, Point(50, 0)),
            ({"name": "Marston", "rank": 3}, Point(-50, 0)), ({"name": "x", "rank": 5}, Point(0, 50))]
    by = {l.text: l for l in kinds.place_labels(FakePage(), rows)}
    assert [by["BRISTOL"].tier, by["Frome"].tier, by["Marston"].tier] == [2, 2, 3]
    assert len(by) == 3


def test_every_aerodrome_is_named_with_its_code_and_height_and_is_tier_one():
    a = {"name": "SOUTHAMPTON, HANTS", "category": "licensed", "icao": "EGHI", "elevation_ft": 44}
    d = {"name": "BEAULIEU (DISUSED AD)", "category": "disused", "icao": None, "elevation_ft": None}
    labs = kinds.aerodrome_labels(FakePage(), [(a, Point(0, 0)), (d, Point(30, 0))])
    assert len(labs) == 2 and all(l.tier == MUST for l in labs)
    assert labs[0].text == "SOUTHAMPTON\nEGHI\n44"
    assert "\n" not in labs[1].text


def test_a_glider_site_has_a_tier_one_figure_and_a_tier_two_name():
    from airmap.dimensions import SITE_RING_MM
    a = {"kind": "glider", "name": "THE PARK GLIDER SITE, HANTS", "winch_label": "550 /2.6",
         "at_aerodrome": 0, "elevation_ft": None, "training": 0, "unusual": 0}
    labs = {l.kind: l for l in kinds.site_labels(FakePage(), [(a, Point(0, 0))])}
    assert labs["site"].tier == 1 and labs["site"].text == "550 /2.6"
    assert labs["site_name"].tier == 2 and labs["site_name"].text == "THE PARK"
    first = labs["site"].candidates[0].box          # on the bottom of the ring
    assert (first[0] + first[2]) / 2 == pytest.approx(0, abs=1e-6)
    assert (first[1] + first[3]) / 2 == pytest.approx(-SITE_RING_MM / 2, abs=1e-6)


def test_a_glider_site_at_an_aerodrome_is_g_and_its_figure_and_a_mark_is_t_u():
    g = {"kind": "glider", "name": "X", "winch_label": "/2.5", "at_aerodrome": 1}
    m = {"kind": "aerodrome_mark", "name": "Y", "training": 1, "unusual": 1}
    labs = kinds.site_labels(FakePage(), [(g, Point(0, 0)), (m, Point(40, 0))])
    assert [l.text for l in labs] == ["G/2.5", "T U"]


def test_obstacle_figures_go_above_the_symbol_first_and_a_height_less_obstacle_has_none():
    a = {"cls": "single", "elev_ft": 565, "agl_ft": 453}
    labs = kinds.obstacle_labels(FakePage(), [(a, Point(0, 0)), ({**a, "agl_ft": None}, Point(30, 0))])
    assert len(labs) == 1 and labs[0].text == "565\n(453)" and labs[0].tier == MUST
    assert labs[0].candidates[0].box[1] > 0
