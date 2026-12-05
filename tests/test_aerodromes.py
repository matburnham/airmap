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


def test_osm_runways_hard_only_nearest_and_not_over_aixm():
    from shapely.geometry import LineString
    lic = AD.Aerodrome("LICENSED", -1.0, 51.0, "licensed",
                       runways=[LineString([(-1.0, 51.0), (-1.0, 51.01)])])
    mil = AD.Aerodrome("Mil", -1.2, 51.0, "military")
    strip = AD.Aerodrome("Strip", -1.4, 51.0, "unlicensed")
    rwy = lambda x: LineString([(x, 50.995), (x, 51.005)])   # about 1.1 km
    lines = [({}, rwy(-1.0)),                          # beside AIXM runways: ignored
             ({}, rwy(-1.2)),                          # military, no surface tag: hard
             ({}, rwy(-1.4)),                          # unlicensed, no surface: not drawn
             ({"surface": "grass"}, rwy(-1.201)),
             ({"surface": "asphalt"}, rwy(-1.6))]      # 14 km from any aerodrome
    rep = AD.add_osm_runways([lic, mil, strip], lines)
    assert len(lic.runways) == 1
    assert len(mil.runways) == 1 and "osm" in mil.sources
    assert not strip.runways
    assert rep["attached"] == {"military": 1}
    assert rep["grass_or_unknown"] == 2 and rep["unmatched"] == 2  # incl. the AIXM one


def test_runway_is_split_at_the_field_outline():
    from shapely.geometry import LineString, box
    from airmap.aero.aerodromes import split_by_field
    runway = LineString([(0, 0), (10, 0)])
    parts = split_by_field(runway, box(2, -1, 8, 1))
    assert sorted((on, round(p.length)) for on, p in parts) == [(False, 2), (False, 2), (True, 6)]
    assert split_by_field(runway, None) == [(False, runway)]
