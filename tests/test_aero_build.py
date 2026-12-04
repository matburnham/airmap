"""Label and display rules applied in the aero build (PLAN 7.3)."""
import pytest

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


def test_fl245_volumes_label_class_below_fl195_and_plus():
    """Organiser, 2026-12-04: CAS reaching above the chart's labelling top shows '+',
    and the class C above FL195 is not printed (Scottish TMA 1 'D 4500+')."""
    tma = {a.name.strip(): a for a in aixm.parse() if a.type == "TMA"}
    a = tma["SCOTTISH TMA 1"]
    assert B._upper_plus(a) and B._label_classes(a) == ["D"]
    assert B._label_classes(tma["MANCHESTER TMA 1"]) == ["A"]
    assert B._label_classes(tma["SCOTTISH TMA 5"]) == ["D"]
