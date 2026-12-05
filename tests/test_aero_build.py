"""Label and display rules applied in the aero build (PLAN 7.3)."""
import pytest
from shapely.geometry import box

from airmap.aero import aixm
from airmap.aero import build as B


@pytest.fixture(scope="module")
def by_designator():
    return {a.designator: a for a in aixm.parse()}


def test_ocnl_normal_ceiling(by_designator):
    """Chart prints D014/5.0 OCNL/15.0 and D128/1.4 OCNL/50.0 (Portland and
    Salisbury Plain squares)."""
    assert B.vertical_notes(by_designator["EGD014"]) == ("5000", True)
    assert B.vertical_notes(by_designator["EGD128"]) == ("1400", True)
    assert B.vertical_notes(by_designator["EGD126"]) == ("1400", True)


def test_scheduled_limits_keep_the_maximum(by_designator):
    """D125 (Larkhill) has a time-scheduled 23,000 ft limit: the chart prints D125/50.0."""
    for d in ("EGD123", "EGD125", "EGD127", "EGD203"):
        assert B.vertical_notes(by_designator[d]) == ("", False)


def test_unl_label(by_designator):
    assert B._short(by_designator["EGD124"].upper) == "UNL"


def test_cas_labels():
    """Legend rule (organiser, 2026-12-04 after round 1): '+' only when the upper
    limit is FL195 or above; otherwise both limits, as on the chart (Bristol CTR
    SFC-FL105, Solent CTA 2000'-5500'). Feet carry an apostrophe; the class C above
    FL195 is not printed."""
    named = {a.name.strip(): a for a in aixm.parse() if a.type in ("TMA", "CTA", "CTR")}
    assert B.cas_label(named["SCOTTISH TMA 1"]) == "D 4500'+"
    assert B.cas_label(named["MANCHESTER TMA 1"]) == "A 3500'+"
    assert B.cas_label(named["SOLENT CTA 2"]) == "D 2000'-5500'"
    assert B.cas_label(named["BRISTOL CTR"]) == "D SFC-FL105"
    assert B.cas_label(named["LONDON TMA 1"]) == "A 2500'+"
    labels = {B.cas_label(a) for a in named.values()}
    assert not any(l.endswith(("-FL195", "-FL245")) for l in labels)


def test_only_cas_has_a_label():
    rows = {a["name"]: a for a, _ in B.airspace_layer({})}
    assert rows["REDHILL ATZ"]["label"] == "" and rows["MORAY FIRTH TMZ"]["label"] == ""
    assert rows["SOLENT CTA 2"]["label"] == "D 2000'-5500'"


def _vol(lower, lower_ft, upper_ft, geom):
    return {"lower": lower, "lower_ft": lower_ft, "upper_ft": upper_ft}, geom


ATZ = box(0.0, 0.0, 0.05, 0.05)
ROUND = box(-0.1, -0.1, 0.1, 0.1)


def test_atz_under_a_stack_of_cas_is_inside_it():
    """Southampton: CTR to 2000 ft and Solent CTA 2 from 2000 ft over a 2044 ft ATZ."""
    stack = [_vol("SFC", 0, 2000, ROUND), _vol("2000", 2000, 5500, ROUND)]
    assert B.within_cas(ATZ, 2044, stack)
    assert B.within_cas(ATZ, 2000, stack[:1])
    assert not B.within_cas(ATZ, 2044, stack[:1])


def test_atz_with_a_gap_above_the_surface_volume_is_shown():
    gap = [_vol("SFC", 0, 1500, ROUND), _vol("1800", 1800, 5500, ROUND)]
    assert not B.within_cas(ATZ, 2044, gap)
    raised = [_vol("1500", 1500, 5500, ROUND)]
    assert not B.within_cas(ATZ, 2044, raised)


def test_atz_partly_outside_the_upper_volume_is_shown():
    part = [_vol("SFC", 0, 2000, ROUND),
            _vol("2000", 2000, 5500, box(-0.1, -0.1, 0.02, 0.1))]
    assert not B.within_cas(ATZ, 2044, part)


def test_atz_in_two_adjoining_volumes():
    halves = [_vol("SFC", 0, 3000, box(-0.1, -0.1, 0.02, 0.1)),
              _vol("SFC", 0, 2500, box(0.02, -0.1, 0.1, 0.1))]
    assert B.within_cas(ATZ, 2044, halves)


def test_southampton_and_bournemouth_atzs_are_hidden():
    report = {}
    B.airspace_layer(report)
    hidden = report["airspace"]["atz_hidden"]
    assert {"SOUTHAMPTON ATZ", "BOURNEMOUTH ATZ"} <= set(hidden)
