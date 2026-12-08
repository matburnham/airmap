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

    def reaches(self, x, y, r):
        return abs(x) < 100 + r and abs(y) < 100 + r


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


def test_a_site_of_unknown_kind_still_prints_its_cable_altitude():
    a = {"kind": "unknown", "name": "BOGNOR REGIS GLIDING SITE, W SUSSEX", "winch_label": "/2.6"}
    (lab,) = kinds.site_labels(FakePage(), [(a, Point(0, 0))])
    assert lab.tier == 1 and lab.text == "BOGNOR REGIS GLIDING SITE\n/2.6"
    (lab,) = kinds.site_labels(FakePage(), [({**a, "winch_label": ""}, Point(0, 0))])
    assert lab.text == "BOGNOR REGIS GLIDING SITE"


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


def test_only_the_highest_turbine_of_a_wind_farm_carries_figures():
    t = {"cls": "turbine", "elev_ft": 900, "agl_ft": 400, "farm": 3, "farm_top": False}
    rows = [({**t}, Point(0, 0)), ({**t, "elev_ft": 950, "farm_top": True}, Point(10, 0)), ({**t}, Point(20, 0)),
            ({"cls": "mast", "elev_ft": 500, "agl_ft": 400, "farm": 0, "farm_top": False}, Point(30, 0)),
            ({**t, "farm": 0}, Point(40, 0))]
    labs = kinds.obstacle_labels(FakePage(), rows)
    assert [l.text for l in labs] == ["950\n(400)", "500\n(400)", "900\n(400)"]


class FakeScene:
    def __init__(self, land):
        from airmap.labels.costmap import CostMap
        self.map = CostMap((-60, -60, 60, 60), 0.25)
        self.map.add_polygons("land", [land])

    def weights(self):
        return {}


class WidePage(FakePage):
    from shapely.geometry import box as _b
    read_box = _b(-100, -100, 100, 100)


def test_a_bay_name_goes_over_the_water_and_stays_nearer_its_own_bay():
    from shapely.geometry import box
    scene = FakeScene(box(-60, -60, 60, 0))            # land below, sea above
    rows = [({"name": "Colwell Bay", "kind": "bay"}, Point(0, 0.5)),
            ({"name": "Totland Bay", "kind": "bay"}, Point(14, 0.5))]
    labs = kinds.water_labels(WidePage(), scene, rows)
    assert all(l.tier == 2 and l.candidates for l in labs)
    for lab, own, other in ((labs[0], Point(0, 0.5), Point(14, 0.5)), (labs[1], Point(14, 0.5), Point(0, 0.5))):
        for c in lab.candidates:
            from shapely.geometry import box as bx
            r = bx(*c.box)
            assert r.distance(own) <= r.distance(other)
            assert scene.map.area("land", [c.box])[0] <= 0.12 * (c.box[2] - c.box[0]) * (c.box[3] - c.box[1]) + 1e-6


def test_a_lake_name_is_tier_three():
    from shapely.geometry import box
    labs = kinds.water_labels(WidePage(), FakeScene(box(-60, -60, 60, -50)),
                              [({"name": "Chew Valley Lake", "kind": "lake"}, Point(0, 0))])
    assert labs[0].tier == 3


def test_a_large_water_slides_along_its_line_as_long_as_its_lettering():
    from shapely.geometry import LineString
    line = LineString([(-80, 0), (80, 0)])
    labs = kinds.sea_labels(WidePage(), [({"name": "The Solent", "spacing": 4.0}, line)])
    assert len(labs) == 1 and labs[0].tier == 2
    c0 = labs[0].candidates[0]
    assert 10 < c0.geom.length <= 0.85 * 160 + 0.01
    assert len(labs[0].candidates) > 1


def test_spot_heights_are_tier_three_east_first():
    labs = kinds.spot_labels(FakePage(), [({"ft": 482}, Point(0, 0)), ({"ft": None}, Point(30, 0))])
    assert len(labs) == 1 and labs[0].tier == 3 and labs[0].text == "482"
    assert labs[0].candidates[0].box[0] > 0


def _glider():
    return {"kind": "glider", "name": "LIMERSTONE DOWN GLIDER SITE", "winch_label": "550 /2.6",
            "at_aerodrome": 0, "elevation_ft": None, "training": 0, "unusual": 0}


def test_a_site_whose_ring_reaches_the_map_is_labelled_inside_the_frame():
    (lab,) = [l for l in kinds.site_labels(FakePage(), [(_glider(), Point(0, -102.8))])
              if l.kind == "site"]
    assert any(c.box[1] >= -100 for c in lab.candidates)


def test_a_site_whose_ring_is_off_the_map_is_not_labelled():
    assert kinds.site_labels(FakePage(), [(_glider(), Point(0, -108))]) == []


def test_an_obstacle_just_off_the_side_whose_symbol_reaches_the_map_is_labelled():
    a = {"cls": "single", "elev_ft": 500, "agl_ft": 400}
    assert len(kinds.obstacle_labels(FakePage(), [(a, Point(101, 0))])) == 1
    assert kinds.obstacle_labels(FakePage(), [(a, Point(110, 0))]) == []


def test_a_microlight_or_parachute_site_with_a_winch_marker_prints_its_cable_altitude():
    m = {"kind": "microlight", "name": "EAST FORTUNE MICROLIGHT SITE", "winch_label": "/2.2"}
    p = {"kind": "parachute", "name": "NETHERAVON PARACHUTE SITE", "winch_label": "/?"}
    labs = kinds.site_labels(FakePage(), [(m, Point(0, 0)), (p, Point(40, 0))])
    assert [(l.text, l.tier) for l in labs] == [("/2.2", 1), ("/?", 1)]


def test_a_microlight_site_without_a_winch_marker_has_no_label():
    m = {"kind": "microlight", "name": "X MICROLIGHT SITE", "winch_label": ""}
    assert kinds.site_labels(FakePage(), [(m, Point(0, 0))]) == []


def test_price_says_what_a_relaxed_label_lies_over():
    from airmap.labels import solve
    from airmap.labels.model import Candidate, Label
    lab = Label("a", "obstacle", "x", MUST, (0, 0), [Candidate((0, 0, 5, 5), 0.0)])
    solve.price([lab], [((1, 1, 2, 2), "the aerodrome symbol of ODIHAM")], None, {}, lambda b: True)
    (c,) = lab.candidates
    assert c.note == "over a symbol" and c.covers == ["the aerodrome symbol of ODIHAM"]


def test_the_solver_knows_which_label_a_last_resort_overlaps():
    from airmap.labels import solve
    from airmap.labels.model import Candidate, Label
    a = Label("a", "obstacle", "FIRST\nONE", MUST, (0, 0), [Candidate((0, 0, 5, 5), 0.0)])
    b = Label("b", "obstacle", "second", MUST, (0, 0), [Candidate((1, 1, 6, 6), 0.0)])
    solve.solve([a, b])
    assert [x.overlap for x in (a, b)].count(True) == 1
    over = a if a.overlap else b
    assert over.overlaps == [" ".join((b if over is a else a).text.split())]


def test_wrapped_lines_measure_within_the_width_and_join_back_to_the_paragraph():
    from qgis.PyQt.QtGui import QFont, QFontMetricsF
    from airmap.labels import measure
    from airmap.render import style as S
    text = ("SOLENT CTA 2 AND BIRMINGHAM CTA 8 AND PORTSMOUTH FLEETLANDS ATZ: AREA 2826.4 KM2 "
            "AGAINST 1749.1 KM2 IN THE CYCLE CHECKED ON 2026-11-26; SHAPE MAY BE WRONG")
    lines = measure.wrap(text, 40, 6, True)
    f = QFont(S.FONT)
    f.setBold(True)
    f.setPointSizeF(6)
    fm = QFontMetricsF(f)
    assert len(lines) > 3
    assert all(fm.horizontalAdvance(l) * 25.4 / 72 <= 40 for l in lines)
    assert " ".join(lines) == text
