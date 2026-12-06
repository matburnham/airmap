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
