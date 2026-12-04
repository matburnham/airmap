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


def test_cas_labels():
    """Organiser, 2026-12-04: '+' when the upper limit is above the chart limit
    (5000 ft or FL55); feet carry an apostrophe; the class C above FL195 is not
    printed; ATZs and TMZs carry no class letter."""
    named = {a.name.strip(): a for a in aixm.parse() if a.type in ("TMA", "CTA", "CTR")}
    assert B.cas_label(named["SCOTTISH TMA 1"]) == "D 4500'+"
    assert B.cas_label(named["MANCHESTER TMA 1"]) == "A 3500'+"
    assert B.cas_label(named["SOLENT CTA 2"]) == "D 2000'+"
    assert B.cas_label(named["BRISTOL CTR"]) == "D SFC+"
    labels = {B.cas_label(a) for a in named.values()}
    assert not any(l.endswith(("-5500'", "-FL105", "-FL195")) for l in labels)
    low = [a for a in named.values() if a.upper.uom == "FT" and a.upper.value <= 5000]
    assert low and all(B.cas_label(a).endswith("'") for a in low)


def test_only_cas_has_a_label():
    rows = {a["name"]: a for a, _ in B.airspace_layer({})}
    assert rows["REDHILL ATZ"]["label"] == "" and rows["MORAY FIRTH TMZ"]["label"] == ""
    assert rows["SOLENT CTA 2"]["label"] == "D 2000'+"
