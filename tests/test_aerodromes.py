"""Aerodromes from AIXM and the aerosite CSV (PLAN 6.4)."""
from collections import Counter

import pytest

from airmap.aero import aerodromes as AD


@pytest.fixture(scope="module")
def merged():
    return AD.combine()


def named(ads, name):
    return [a for a in ads if a.name.upper() == name.upper()]


def test_aixm_runways(merged):
    ads, _ = merged
    (s,) = named(ads, "SOUTHAMPTON")
    assert s.category == "licensed" and len(s.runways) == 1
    length = AD.GEOD.geometry_length(s.runways[0])
    assert 1500 < length < 1900  # runway 02/20, 1723 m


def test_navaid_rows_merged_not_drawn(merged):
    ads, rep = merged
    assert len(named(ads, "Boscombe Down")) == 1
    assert "Boscombe Down -> Boscombe Down" in rep["nav_merged"]
    assert not any(a.category == "nav" for a in ads)


def test_military_civil_is_military(merged):
    ads, _ = merged
    (b,) = named(ads, "Benson")
    assert b.category == "military"


def test_nearby_strips_are_not_merged(merged):
    ads, rep = merged
    assert named(ads, "ELSTREE") and named(ads, "Aldenham Grange")
    assert any(c.startswith("ELSTREE") for c in rep["name_conflicts"])


def test_categories(merged):
    c = Counter(a.category for a in merged[0])
    assert c["licensed"] >= 100 and c["military"] >= 40 and c["disused"] >= 150
