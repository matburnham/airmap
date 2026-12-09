"""MATZ from ENR 2.2 para 2.4 (2026-11-26 page)."""
import pytest
import yaml
from shapely.ops import unary_union

from airmap.aero import aixm, enr22

NM2 = 1.852 ** 2


@pytest.fixture(scope="module")
def zones():
    return {z.name: z for z in enr22.parse()}


def area_nm2(z, zones):
    return aixm.geodesic_area_km2(unary_union([p for *_, p in enr22.parts(z, list(zones.values()))])) / NM2


def test_count_and_names(zones):
    assert len(zones) == 27
    assert {"Benson", "Boscombe Down", "Middle Wallop", "Yeovilton", "Warton"} <= set(zones)


def test_standard_zone(zones):
    z = zones["Benson"]
    assert (z.radius_nm, z.upper_ft, z.lower_ft, z.elevation_ft) == (5, 3203, 0, 203)
    assert [(s.heading, s.length_nm, s.lower_ft) for s in z.stubs] == [(8, 5, 1203), (188, 5, 1203)]
    assert 118 < area_nm2(z, zones) < 122  # 5 NM circle + two 5 x 4 NM stubs


def test_stub_points_away_from_inbound_heading(zones):
    """Odiham's stub is 'heading 093 to AD': it lies west of the aerodrome."""
    z = zones["Odiham"]
    (_, _, _, stub), = [p for p in enr22.parts(z) if p[0] == "stub"]
    assert stub.centroid.x < z.lon - 0.05


def test_merged_cell_stub(zones):
    """Wattisham's second stub cell reads '2285 NM' (separators missing)."""
    assert [(s.heading, s.length_nm) for s in zones["Wattisham"].stubs] == [(48, 5), (228, 5)]


def test_warton_rectangle(zones):
    z = zones["Warton"]
    ps = enr22.parts(z)
    assert [(k, lo, up) for k, lo, up, _ in ps] == [("core", 0, 3055), ("stub", 1055, 3055)]
    assert 119 < area_nm2(z, zones) < 121  # 20 x 6 NM
    # Offset 1 NM south of the ARP.
    assert unary_union([p for *_, p in ps]).centroid.y < z.lat - 0.01


def test_lakenheath_mildenhall_joined(zones):
    m = area_nm2(zones["Mildenhall"], zones)
    assert m > 150  # widened stubs and the eastern join


def test_changed_remark_is_strict_without_a_collector(tmp_path, monkeypatch):
    ov = yaml.safe_load(enr22.OVERRIDES.read_text())
    ov["Warton"]["remark_starts"] = "Something else"
    f = tmp_path / "ov.yaml"
    f.write_text(yaml.safe_dump(ov))
    monkeypatch.setattr(enr22, "OVERRIDES", f)
    with pytest.raises(enr22.Enr22Error):
        enr22.parse()


def test_unreviewed_non_standard_remark_fails(tmp_path, monkeypatch):
    """Middle Wallop's 'Non-standard reference point' is reviewed; without its entry
    a strict parse raises rather than drawing a standard zone silently."""
    ov = yaml.safe_load(enr22.OVERRIDES.read_text())
    del ov["Middle Wallop"]
    f = tmp_path / "ov.yaml"
    f.write_text(yaml.safe_dump(ov))
    monkeypatch.setattr(enr22, "OVERRIDES", f)
    with pytest.raises(enr22.Enr22Error, match="Middle Wallop"):
        enr22.parse()


@pytest.fixture(scope="module")
def aerodromes():
    from airmap.aero import aerodromes as AD, gb
    return [a for a in AD.combine()[0] if gb.in_gb(a.lon, a.lat)]


def test_real_centres_match_their_aerodromes(zones, aerodromes):
    from airmap.issues import Issues
    issues = Issues()
    enr22.check_centres(list(zones.values()), aerodromes, issues)
    assert not issues.items, issues.items


def test_a_centre_with_the_wrong_sign_is_named_at_both_places(zones, aerodromes):
    import copy
    from airmap.issues import Issues, incomplete
    z = copy.copy(zones["Odiham"])
    z.lon = abs(z.lon)
    issues = Issues()
    enr22.check_centres([z], aerodromes, issues)
    (i,) = issues.items
    assert i.item == "Odiham" and "km from" in i.problem and incomplete(i.effect)
    w, s, e, n = i.bbox
    assert w < -0.9 < 0.9 < e and s < 51.2 < n     # Hampshire and Kent


def test_a_zone_with_no_aerodrome_of_its_name_is_warned(zones, aerodromes):
    import copy
    from airmap.issues import Issues
    z = copy.copy(zones["Odiham"])
    z.name = "NOWHERE"
    issues = Issues()
    enr22.check_centres([z], aerodromes, issues)
    (i,) = issues.items
    assert "no aerodrome named NOWHERE" in i.problem


def _moved(zones, name, km_east):
    import copy
    import math
    z = copy.copy(zones[name])
    z.lon += km_east / (111.32 * math.cos(math.radians(z.lat)))
    return z


def test_a_centre_4_6_km_from_its_aerodrome_is_warned(zones, aerodromes):
    from airmap.issues import Issues
    issues = Issues()
    enr22.check_centres([_moved(zones, "Odiham", 4.6)], aerodromes, issues)
    (i,) = issues.items
    assert i.item == "Odiham" and "km from" in i.problem


def test_the_limit_is_2_km(zones, aerodromes):
    from airmap.issues import Issues
    ok, bad = Issues(), Issues()
    enr22.check_centres([_moved(zones, "Odiham", 1.9)], aerodromes, ok)
    enr22.check_centres([_moved(zones, "Odiham", 2.1)], aerodromes, bad)
    assert not ok.items and len(bad.items) == 1


def test_a_matz_with_its_longitude_wrong_is_one_item_not_two(zones, aerodromes):
    """SAFETY_FIXES_4 fix 11: the centre check and the extent check name one MATZ at two places."""
    import copy
    from airmap.aero import sanity
    from airmap.issues import Issues
    z = copy.copy(zones["Barkston Heath"])
    z.lon = -20.0
    issues = Issues()
    enr22.check_centres([z], aerodromes, issues)
    sanity.Extent("ENR 2.2", issues).ok(z.name, (z.lon, z.lat), key=z.name)
    (i,) = issues.items
    assert i.item == "Barkston Heath" and "km from" in i.problem and "outside" in i.problem


def test_a_matz_with_a_bad_stub_and_a_moved_centre_says_both(zones, aerodromes):
    """Task B run 5, finding 1: the sheet said only STUB NOT DRAWN, and "(2 items)"."""
    from airmap.issues import Issues, around, flag
    z = _moved(zones, "Odiham", 4.6)
    issues = Issues()
    flag(issues, enr22.Enr22Error("stub not understood"), "ENR 2.2", z.name, "STUB NOT DRAWN",
         around(z.lon - 0.1, z.lat, enr22.MATZ_REACH_KM), key=z.name)
    enr22.check_centres([z], aerodromes, issues)
    (i,) = issues.items
    assert i.item == "Odiham"
    assert i.effect == "STUB NOT DRAWN; drawn at the published centre: POSITION MAY BE WRONG"


def test_a_bad_stub_is_keyed_by_the_matz_name(tmp_path):
    """The parser's flag and the centre check must be one item: both keyed by name."""
    from airmap.issues import Issues
    s = enr22.source().read_text(encoding="utf-8")
    k = s.find("MATZ Participating Aerodromes")
    head, table = s[:k], s[k:]
    row = next(r for r in table.split("<tr")[1:] if "Odiham" in r)
    bad = row.replace(">093", ">O93", 1)
    assert bad != row, "stub cell not found"
    page = tmp_path / "enr22.html"
    page.write_text(head + table.replace(row, bad), encoding="utf-8")
    issues = Issues()
    zones = enr22.parse(page, issues)
    z = next(z for z in zones if z.name == "Odiham")
    z.lon += 0.2
    enr22.check_centres([z], [type("A", (), {"name": "Odiham", "lon": z.lon - 0.2, "lat": z.lat})],
                        issues)
    (i,) = [i for i in issues.items if i.item.startswith("Odiham")]
    assert i.item == "Odiham" and "STUB NOT DRAWN" in i.effect and "POSITION MAY BE WRONG" in i.effect
