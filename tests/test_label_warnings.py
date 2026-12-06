"""Graticule figures and the tier 1 warnings of the label placer (docs/LABELS.md 4.7, step 8)."""
from types import SimpleNamespace as NS

from airmap.labels.graticule import figure
from airmap.render.sheet_edges import tier1_problems


def lab(kind, text, tier, placed, overlap=False):
    return NS(kind=kind, text=text, tier=tier, placed=placed, overlap=overlap, id=text, attrs={})


def test_figures():
    assert figure(50 + 40 / 60, "y") == "50°40'N"
    assert figure(-1.5, "x") == "1°30'W"
    assert figure(0.1666667, "x") == "0°10'E"
    assert figure(-2.0, "x") == "2°W"
    assert figure(51.0, "y") == "51°N"


def test_tier1_problems():
    labels = [lab("aerodrome", "EGHI", 1, False), lab("vrp", "X", 1, True, True),
              lab("town", "OK", 1, True), lab("village", "V", 3, False),
              lab("cas_edge", "CTA", 1, False), lab("cas_inner", "D 2000'-5500'", 1, True, True)]
    got = tier1_problems(labels)
    # an airspace name not placed is `unnamed`'s to report; one placed over another label is reported here
    assert [g["item"] for g in got] == ["EGHI", "X", "D 2000'-5500'"]
    assert "not printed" in got[0]["effect"] and "overlaps" in got[1]["problem"]
