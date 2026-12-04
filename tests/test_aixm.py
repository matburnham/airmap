"""AIXM parser and selection: one test per trap (PLAN 5.6), on real 2026-11-26 features."""
from collections import Counter

import pytest
from shapely.geometry import Polygon

from airmap.aero import aixm
from airmap.aero import select as S


@pytest.fixture(scope="module")
def airspaces():
    return list(aixm.parse())


def by_name(airspaces, name):
    found = [a for a in airspaces if a.name.strip() == name]
    assert found, name
    return found[0]


def test_every_combination_is_mapped(airspaces):
    for a in airspaces:
        S.layer(a)  # raises on an unmapped combination


def test_unmapped_combination_fails(airspaces):
    a = airspaces[0]
    a = aixm.Airspace(**{**a.__dict__, "type": "NEWTYPE"})
    with pytest.raises(S.SelectionError):
        S.layer(a)


def test_trap1_drone_zones_never_drawn(airspaces):
    counts = Counter((a.type, a.local_type, S.layer(a)) for a in airspaces)
    assert counts[("R", "RPZ", None)] == 504
    assert counts[("R", "FRZ", None)] == 308
    layers = Counter(S.layer(a) for a in airspaces)
    assert layers[S.RESTRICTED] == 47 and layers[S.PROHIBITED] == 2
    assert layers[S.DANGER] == 219


def test_trap3_parallel_of_latitude(airspaces):
    """Portsmouth CTA 4 has edges along 50 deg N: every point between the two vertices
    must stay on the parallel (a geodesic would bow north by ~100 m)."""
    a = by_name(airspaces, "PORTSMOUTH CTA 4")
    par = [s for s in a.segments if s.kind == "parallel"]
    assert par
    lat = par[0].vertices[0].lat
    ring = aixm.ring(a.segments)
    on = [p for p in ring if abs(p[1] - lat) < 1e-9]
    assert len(on) > 10  # densified along the parallel, not just the two ends


def test_trap4_no_limits_not_drawn(airspaces):
    nolim = [a for a in airspaces if a.lower is None]
    assert len(nolim) == 282
    assert all(S.layer(a) is None for a in nolim)


def test_trap5_d_other_by_activity(airspaces):
    layers = Counter(S.layer(a) for a in airspaces)
    assert layers[S.PARACHUTE] == 28 and layers[S.HANGGLIDING] == 12
    assert S.layer(by_name(airspaces, "LIMERSTONE DOWN HANGGLIDER SITE, ISLE OF WIGHT")) == S.HANGGLIDING


def test_arc_direction_and_area(airspaces):
    """Arcs sweep end - start literally. Portland ATZ (-91.9 -> 255.2) is nearly a
    full 2 NM circle; drawn the other way it would be a thin sliver."""
    full = 3.14159 * (2 * 1.852) ** 2
    port = aixm.geodesic_area_km2(aixm.polygon(by_name(airspaces, "PORTLAND ATZ")))
    assert 0.8 * full < port <= full * 1.01
    lee = aixm.geodesic_area_km2(aixm.polygon(by_name(airspaces, "LEE-ON-SOLENT ATZ")))
    assert 0.6 * full < lee < full


def test_all_drawn_polygons_valid(airspaces):
    bad = [a.name for a in airspaces if S.layer(a)
           and not Polygon(aixm.ring(a.segments)).is_valid]
    assert bad == []


def test_vertical_rule(airspaces):
    assert not S.within_chart_limit(by_name(airspaces, "MORAY CTA 9"))      # FL55, min 5200
    assert S.within_chart_limit(by_name(airspaces, "STRANGFORD CTA 12"))    # FL55, min 5000
    assert not S.within_chart_limit(by_name(airspaces, "PEPZE CTA 4"))      # FL65
    assert S.within_chart_limit(by_name(airspaces, "SOLENT CTA 1"))         # 1500 ft
    five5 = [a for a in airspaces if a.lower and a.lower.uom == "FT"
             and a.lower.value == 5500]
    assert five5 and not any(S.within_chart_limit(a) for a in five5)


def test_limits_text(airspaces):
    a = by_name(airspaces, "SOLENT CTA 1")
    assert (a.lower.text, a.upper.text) == ("1500 ft ALT", "5500 ft ALT")
    assert a.classes == ["D"]


def test_see_above_activation_resolves_to_h24():
    """Salisbury Plain areas give 'Hours: See above.'; their remarks hold an H24 limit,
    so they are solid, not NOTAM-only."""
    got = {a.designator: (S.see_above_h24(a), S.notam_only(a)) for a in aixm.parse()
           if a.designator in ("EGD123", "EGD125", "EGD126", "EGD128", "EGD124")}
    assert got["EGD124"] == (None, True)  # Lavington: activated by NOTAM
    assert all(got[d] == (True, False) for d in ("EGD123", "EGD125", "EGD126", "EGD128"))


def test_gb_filter_keeps_airspace_reaching_gb_sheets(airspaces):
    """Airspace is dropped only when wholly inside an out-of-scope box: the Isle of Man
    CTR and Channel Islands CTR South reach over the sea towards GB sheets."""
    from airmap.aero import gb
    for name in ("ISLE OF MAN CTR", "CHANNEL ISLANDS CTR SOUTH", "STRANGFORD CTA 2"):
        assert gb.polygon_region(aixm.polygon(by_name(airspaces, name))) is None, name
    for name, where in (("BALLYKINLER", "Northern Ireland"), ("BELFAST TMA 1", "Northern Ireland"),
                        ("GUERNSEY ATZ", "Channel Islands")):
        assert gb.polygon_region(aixm.polygon(by_name(airspaces, name))) == where, name


def test_minimum_limit_must_be_in_feet(airspaces):
    a = by_name(airspaces, "STRANGFORD CTA 12")
    assert S.within_chart_limit(a)  # FL55, minimum 5000 ft
    bad = aixm.Airspace(**{**a.__dict__, "minimum": aixm.Limit(50, "FL", "STD")})
    with pytest.raises(S.SelectionError):
        S.within_chart_limit(bad)
