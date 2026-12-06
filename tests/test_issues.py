"""Unfamiliar source data warns instead of stopping the build, and nothing is dropped
silently (organiser, 2026-12-05)."""
import pytest
import yaml

from airmap.aero import aixm, enr22, enr55
from airmap.aero import build as B
from airmap.aero import select as S
from airmap.issues import Issues


@pytest.fixture(scope="module")
def solent():
    return next(a for a in aixm.parse() if a.name.strip() == "SOLENT CTA 2")


def _with(a, **changes):
    return aixm.Airspace(**{**a.__dict__, **changes})


def _layer(monkeypatch, *airspaces):
    monkeypatch.setattr(aixm, "parse", lambda *a, **k: iter(airspaces))
    issues = Issues()
    return B.airspace_layer({}, issues), issues


def test_new_kind_of_airspace_is_drawn_as_unclassified(monkeypatch, solent):
    rows, issues = _layer(monkeypatch, _with(solent, type="NEWTYPE"))
    ((attrs, _),) = rows
    assert attrs["layer"] == S.UNCLASSIFIED
    assert attrs["label"] == "? SOLENT CTA 2 2000-5500"
    (i,) = issues.items
    assert "unmapped" in i.problem and "unclassified" in i.effect


def test_limit_above_ground_is_labelled_agl_and_reported(monkeypatch, solent):
    rows, issues = _layer(monkeypatch, _with(solent, lower=aixm.Limit(700, "FT", "SFC")))
    assert rows[0][0]["label"] == "D 700' AGL-5500'"
    assert "AGL" in issues.items[0].effect


def test_unknown_limit_unit_is_drawn_with_a_query(monkeypatch, solent):
    rows, issues = _layer(monkeypatch, _with(solent, lower=aixm.Limit(0, "?", "?")))
    assert rows[0][0]["layer"] == S.UNCLASSIFIED      # never stands in for the surface
    assert rows[0][0]["label"] == "? SOLENT CTA 2 ?-5500"
    assert any("not known" in i.effect for i in issues.items)   # (one line per item: fix 4)


def test_unknown_base_does_not_hide_an_atz(monkeypatch, solent):
    atz = next(a for a in aixm.parse() if a.name.strip() == "SOUTHAMPTON ATZ")
    rows, issues = _layer(monkeypatch, _with(solent, lower=aixm.Limit(0, "?", "?")), atz)
    by = {a["name"]: a for a, _ in rows}
    assert by["SOLENT CTA 2"]["layer"] == S.UNCLASSIFIED
    assert not by["SOUTHAMPTON ATZ"]["atz_hidden"]
    assert any("not understood" in i.problem for i in issues.items)


@pytest.mark.parametrize("classes", [["G"], [], ["B"]])
def test_unexpected_cas_class_is_drawn_as_unknown(monkeypatch, classes):
    ctr = next(a for a in aixm.parse() if a.name.strip() == "SOUTHAMPTON CTR")
    atz = next(a for a in aixm.parse() if a.name.strip() == "SOUTHAMPTON ATZ")
    rows, issues = _layer(monkeypatch, _with(ctr, classes=classes), atz)
    by = {a["name"]: a for a, _ in rows}
    assert by["SOUTHAMPTON CTR"]["layer"] == S.UNCLASSIFIED
    assert not by["SOUTHAMPTON ATZ"]["atz_hidden"]
    assert len(issues) == 1


def test_within_cas_ignores_spans_without_limits():
    from shapely.geometry import box
    p = box(0, 0, 1, 1)
    bad = {"lower": "?", "lower_ft": None, "upper_ft": 3000}
    assert not B.within_cas(p, 2000, [(bad, box(-1, -1, 2, 2))])
    assert not B.within_cas(p, 2000, [({"lower": "SFC", "lower_ft": 0, "upper_ft": None},
                                       box(-1, -1, 2, 2))])


def test_strict_without_a_collector(monkeypatch, solent):
    monkeypatch.setattr(aixm, "parse", lambda *a, **k: iter([_with(solent, type="NEWTYPE")]))
    with pytest.raises(S.SelectionError):
        B.airspace_layer({})


def test_unreadable_geometry_is_listed_as_not_drawn(monkeypatch):
    real = aixm._segment
    seen = []
    def broken(seg):
        if not seen:
            seen.append(seg)
            raise aixm.AixmError("unrecognised geometry primitive Spline")
        return real(seg)
    monkeypatch.setattr(aixm, "_segment", broken)
    issues = Issues()
    n = sum(1 for _ in aixm.parse(issues=issues))
    (i,) = issues.items
    assert i.effect.startswith("NOT DRAWN") and n > 2000


def _overrides(tmp_path, monkeypatch, change):
    ov = yaml.safe_load(enr22.OVERRIDES.read_text())
    change(ov)
    f = tmp_path / "ov.yaml"
    f.write_text(yaml.safe_dump(ov))
    monkeypatch.setattr(enr22, "OVERRIDES", f)
    issues = Issues()
    return enr22.parse(issues=issues), issues


def test_changed_matz_remark_warns_and_keeps_all_zones(tmp_path, monkeypatch):
    zones, issues = _overrides(tmp_path, monkeypatch,
                               lambda ov: ov["Warton"].update(remark_starts="Other"))
    assert len(zones) == 27
    (i,) = issues.items
    assert i.item == "Warton" and "SHAPE MAY BE WRONG" in i.effect


def test_unreviewed_non_standard_matz_warns(tmp_path, monkeypatch):
    zones, issues = _overrides(tmp_path, monkeypatch, lambda ov: ov.pop("Middle Wallop"))
    assert len(zones) == 27 and issues.items[0].item == "Middle Wallop"


def test_unknown_site_kind_is_listed_not_drawn(tmp_path):
    page = enr55.source().read_text(encoding="utf-8")
    f = tmp_path / "enr55.html"
    f.write_text(page.replace("MICROLIGHT", "GYROCOPTER", 1), encoding="utf-8")
    issues = Issues()
    enr55.parse(f, issues)
    assert [i.effect for i in issues.items][0] == "SITE NOT DRAWN"
    assert any("site counts" in i.problem for i in issues.items)


def test_winch_site_without_an_altitude_shows_a_query():
    site = enr55.Site("glider", "X GLIDER SITE (W)", 0, 0, winch=True)
    assert site.winch_label == "/?"
    assert enr55.Site("glider", "Y GLIDER SITE (T)", 0, 0, aerotow=True).winch_label is None
