"""Unfamiliar source data warns instead of stopping the build, and nothing is dropped
silently (organiser, 2026-12-05)."""
import pytest
import yaml

from airmap.aero import aixm, enr22, enr55, shapes
from airmap.aero import build as B
from airmap.aero import select as S
from airmap.issues import Issues, incomplete


@pytest.fixture(scope="module")
def solent():
    return next(a for a in aixm.parse() if a.name.strip() == "SOLENT CTA 2")


def _with(a, **changes):
    return aixm.Airspace(**{**a.__dict__, **changes})


def _layer(monkeypatch, *airspaces):
    monkeypatch.setattr(aixm, "parse", lambda *a, **k: iter(airspaces))
    issues = Issues()
    ref = shapes.load()      # the record, kept to the airspace drawn here
    ref = {**ref, "areas": {a.uuid: ref["areas"][a.uuid] for a in airspaces if a.uuid in ref["areas"]}}
    return B.airspace_layer({}, issues, reference=ref), issues


def test_new_kind_of_airspace_is_drawn_as_unclassified(monkeypatch, solent):
    rows, issues = _layer(monkeypatch, _with(solent, type="NEWTYPE"))
    ((attrs, _),) = rows
    assert attrs["layer"] == S.UNCLASSIFIED
    assert attrs["label"] == "? SOLENT CTA 2 2000-5500"
    (i,) = issues.items
    assert "unmapped" in i.problem and "unclassified" in i.effect
    assert incomplete(i.effect)      # SAFETY_FIXES_4 fix 8


def test_limit_above_ground_is_labelled_agl_and_reported(monkeypatch, solent):
    rows, issues = _layer(monkeypatch, _with(solent, lower=aixm.Limit(700, "FT", "SFC")))
    assert rows[0][0]["label"] == "D 700' AGL-5500'"
    # fix 13 joins the limits-changed item to this one; the more serious effect is shown
    assert "AGL" in issues.items[0].problem or "AGL" in issues.items[0].effect


def test_unknown_limit_unit_is_drawn_with_a_query(monkeypatch, solent):
    rows, issues = _layer(monkeypatch, _with(solent, lower=aixm.Limit(0, "?", "?")))
    assert rows[0][0]["layer"] == S.UNCLASSIFIED      # never stands in for the surface
    assert rows[0][0]["label"] == "? SOLENT CTA 2 ?-5500"
    assert any("not known" in i.effect or "LIMITS MAY BE WRONG" in i.effect for i in issues.items)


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
    airspaces = list(aixm.parse(issues=issues))
    assert not issues.items               # the airspace carries it; the build places it
    (bad,) = [a for a in airspaces if a.segments is None]
    assert bad.problems[0].effect.startswith("NOT DRAWN") and bad.bbox is not None


def _shape_items(issues):
    """The warnings about an airspace's own data (not the record's 'not drawn now', which a
    test that parses one airspace always gets for the others recorded)."""
    return [i for i in issues.items if "not drawn now" not in i.problem]


def test_unreadable_shape_is_warned_only_where_it_would_be_drawn(monkeypatch, solent):
    from airmap.issues import Pending
    lost = Pending()
    lost.add("AIXM", "SOLENT CTA 2", "spline", "NOT DRAWN: shape not understood")
    runway = _with(solent, type="R", local_type="RPZ", segments=None,
                   bbox=(-1.5, 50.8, -1.4, 50.9), problems=lost.items)
    rows, issues = _layer(monkeypatch, runway)       # a drone zone: never on the chart
    assert not rows and not _shape_items(issues)
    # the same fault in a CTA is a warning, placed by the vertices that could be read
    cta = _with(solent, segments=None, bbox=(-1.5, 50.8, -1.4, 50.9), problems=lost.items)
    rows, issues = _layer(monkeypatch, cta)
    (i,) = issues.items       # joined with the record's "not drawn now" for the same airspace
    assert not rows and i.effect.startswith("NOT DRAWN") and "spline" in i.problem
    assert i.bbox[0] <= -1.5 and i.bbox[1] <= 50.8 and i.bbox[2] >= -1.4 and i.bbox[3] >= 50.9
    # a limit that makes it unreadable and wholly above the chart limit: no warning
    high = _with(cta, lower=aixm.Limit(300, "FL", "STD"), upper=aixm.Limit(400, "FL", "STD"))
    rows, issues = _layer(monkeypatch, high)
    assert not _shape_items(issues)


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


def test_unknown_site_kind_is_listed_and_drawn(tmp_path):
    page = enr55.source().read_text(encoding="utf-8")
    f = tmp_path / "enr55.html"
    f.write_text(page.replace("MICROLIGHT", "GYROCOPTER", 1), encoding="utf-8")
    issues = Issues()
    enr55.parse(f, issues)
    assert any(i.effect.startswith("drawn as an unknown site") for i in issues.items)
    assert any("site counts" in i.problem for i in issues.items)


def test_winch_site_without_an_altitude_shows_a_query():
    site = enr55.Site("glider", "X GLIDER SITE (W)", 0, 0, winch=True)
    assert site.winch_label == "/?"
    assert enr55.Site("glider", "Y GLIDER SITE (T)", 0, 0, aerotow=True).winch_label is None


def _matz_page(tmp_path, change):
    import re
    s = enr22.source().read_text(encoding="utf-8")
    page = tmp_path / "enr22.html"
    page.write_text(change(s), encoding="utf-8")
    issues = Issues()
    return enr22.parse(page, issues), issues


def _first_matz_row(s):
    k = s.find("MATZ Participating Aerodromes")
    rows = __import__("re").findall(r"<tr\b.*?</tr>", s[k:s.find("</table>", k)],
                                    __import__("re").S)
    return next(r for r in rows if enr22.POS.search(" ".join(enr22._cells(r)[:1])))


def test_matz_row_with_a_changed_position_format_is_named(tmp_path):
    import re

    def damage(s):
        row = _first_matz_row(s)
        return s.replace(row, re.sub(r"(\d{6}(?:\.\d+)?)([NS])", r"\1 \2", row, count=1))
    zones, issues = _matz_page(tmp_path, damage)
    assert len(zones) == 26
    named = [i for i in issues.items if i.effect == "MATZ NOT DRAWN"]
    assert len(named) == 1 and "Barkston Heath" in named[0].item


def test_new_matz_row_does_not_hide_an_unreadable_one(tmp_path):
    import re

    def damage(s):
        row = _first_matz_row(s)
        bad = re.sub(r"(\d{6}(?:\.\d+)?)([NS])", r"\1 \2", row, count=1)
        return s.replace(row, bad + row.replace("Barkston Heath", "Newfield"))   # a 27th row
    zones, issues = _matz_page(tmp_path, damage)
    assert len(zones) == 27                      # the count matches: nothing else would warn
    assert any(i.effect == "MATZ NOT DRAWN" and "Barkston Heath" in i.item
               for i in issues.items)


def test_site_row_with_a_position_but_no_name_is_flagged(tmp_path):
    s = enr55.source().read_text(encoding="utf-8")
    row = __import__("re").findall(r"<tr\b.*?</tr>", s, __import__("re").S)
    victim = next(r for r in row if "TXT_NAME" in r and "GLIDER SITE" in r)
    page = tmp_path / "enr55.html"
    page.write_text(s.replace(victim, victim.replace("TXT_NAME", "TXT_NOM")), encoding="utf-8")
    issues = Issues()
    enr55.parse(page, issues)
    assert any(i.effect == "SITE NOT DRAWN" and i.item.startswith("unnamed row") and
               i.bbox is None for i in issues.items)


def _sites_page(tmp_path, old, new):
    s = enr55.source().read_text(encoding="utf-8")
    assert old in s
    page = tmp_path / "enr55.html"
    page.write_text(s.replace(old, new, 1), encoding="utf-8")
    issues = Issues()
    return enr55.parse(page, issues), issues


@pytest.mark.parametrize("marker", ["(WINCH)", "(W/T)", "(AUTOTOW)"])
def test_unfamiliar_launch_marker_is_drawn_as_a_winch_site_with_a_warning(tmp_path, marker):
    sites, issues = _sites_page(tmp_path, "(W AND T)", marker)
    assert any(s.winch and s.needs_winch_label for s in sites if marker in s.name)
    assert any("launch marker not understood" in i.problem and "winch" in i.effect
               for i in issues.items)


def test_place_name_in_brackets_is_no_warning():
    assert enr55.launch_marks("ASHBOURNE GLIDER SITE (NR ASHBOURNE)") == (False, False, [])
    assert enr55.launch_marks("X GLIDER SITE (GLEBE FARM) (W)")[0] is True
    assert enr55.launch_marks("X GLIDER SITE (W AND T)") == (True, True, [])


def test_site_of_unknown_kind_is_kept(tmp_path):
    sites, issues = _sites_page(tmp_path, "GLIDER SITE", "FLYING SITE")
    assert any(s.kind == "unknown" for s in sites)
    assert any(i.effect.startswith("drawn as an unknown site") for i in issues.items)


CASE = {"airspace": "RAASAY", "note": "then along the east coast", "coast_m": 34831,
        "chord_m": 24189, "check": "crosses 1183 m of sea between land masses",
        "status": "coast"}


def test_coast_case_needs_a_matching_entry():
    from airmap.aero import coast
    entry = {"airspace": "RAASAY", "note": "then along the east coast", "coast_m": 34800,
             "chord_m": 24200, "checked": "2026-12-10, someone"}
    assert not coast.is_checked(CASE, [])
    assert coast.is_checked(CASE, [entry])
    assert not coast.is_checked(CASE, [{**entry, "coast_m": 33800}])    # 1 km different
    assert not coast.is_checked(CASE, [{**entry, "chord_m": 22000}])    # a vertex has moved
    assert not coast.is_checked(CASE, [{k: v for k, v in entry.items() if k != "chord_m"}])


def test_unchecked_coast_boundary_warns_on_the_sheet(monkeypatch):
    raasay = next(a for a in aixm.parse() if a.name.strip() == "RAASAY")
    rows, issues = _layer(monkeypatch, raasay)
    (i,) = issues.items
    assert i.effect == "drawn along the coast: CHECK AGAINST THE AIP"
    assert "follows the coast" in i.problem and i.bbox is not None
    from airmap.aero import coast
    monkeypatch.setattr(coast, "is_checked", lambda case, entries=None: True)
    rows, issues = _layer(monkeypatch, raasay)
    assert not issues.items


# ---- implausible limits (SAFETY_FIXES_2 fix 3)

def _byname(rows):
    return {a["name"]: a for a, _ in rows}


def test_limits_exchanged_are_drawn_unclassified_and_warned(monkeypatch, solent):
    rows, issues = _layer(monkeypatch, _with(solent, lower=solent.upper, upper=solent.lower))
    ((attrs, _),) = rows                     # an airspace "above the chart" was dropped before
    assert attrs["layer"] == S.UNCLASSIFIED and attrs["label"].startswith("? SOLENT CTA 2")
    (i,) = issues.items
    assert "LIMITS MAY BE WRONG" in i.effect and "at or above" in i.problem


def test_fl_written_as_feet_is_unclassified_and_does_not_hide_an_atz(monkeypatch):
    ctr = next(a for a in aixm.parse() if a.name.strip() == "BRISTOL CTR")
    atz = next(a for a in aixm.parse() if a.name.strip() == "BRISTOL ATZ")
    rows, issues = _layer(monkeypatch, _with(ctr, upper=aixm.Limit(105, "FT", "MSL")), atz)
    by = _byname(rows)
    assert by["BRISTOL CTR"]["layer"] == S.UNCLASSIFIED
    assert not by["BRISTOL ATZ"]["atz_hidden"]
    assert any("under 500 ft" in i.problem for i in issues.items)


def test_a_flight_level_with_the_wrong_reference_or_value_warns():
    class A:
        lower, upper = aixm.Limit(0, "FT", "SFC"), aixm.Limit(55, "FT", "STD")
    assert "do not go together" in S.limits_problem(A)
    A.upper = aixm.Limit(700, "FL", "STD")
    assert "above FL660" in S.limits_problem(A)
    A.upper = aixm.Limit(999, "FL", "STD")
    assert S.limits_problem(A) is None


def test_a_flight_level_written_as_feet_in_a_base_is_unclassified_and_warned(monkeypatch):
    cta = next(a for a in aixm.parse() if a.name.strip() == "PORTSMOUTH CTA 6")
    rows, issues = _layer(monkeypatch, _with(cta, lower=aixm.Limit(55, "FT", "MSL")))
    assert rows[0][0]["layer"] == S.UNCLASSIFIED
    assert any("flight level written in feet" in i.problem for i in issues.items)


def test_a_base_at_the_surface_or_at_500_ft_is_fine():
    class A:
        upper = aixm.Limit(5500, "FT", "MSL")
        lower = aixm.Limit(0, "FT", "SFC")
    assert S.limits_problem(A) is None
    A.lower = aixm.Limit(500, "FT", "MSL")
    assert S.limits_problem(A) is None


def _boscombe():
    return next(a for a in aixm.parse() if a.name.strip() == "BOSCOMBE DOWN" and a.designator == "D120") \
        if any(a.designator == "D120" for a in aixm.parse()) else \
        next(a for a in aixm.parse() if a.name.strip() == "BOSCOMBE DOWN")


def test_a_danger_area_with_no_top_is_unclassified_and_warned(monkeypatch):
    d = _boscombe()
    rows, issues = _layer(monkeypatch, _with(d, upper=None))
    (attrs, _), = rows
    assert attrs["layer"] == S.UNCLASSIFIED and attrs["label"].startswith("? BOSCOMBE DOWN")
    assert any("no upper limit" in i.problem for i in issues.items)


def test_prd_text_and_zone_labels_survive_a_row_with_no_top():
    from airmap.labels import kinds
    row = {"layer": "danger", "upper": "", "upper_ft": None, "ident": "D120", "ocnl": False, "name": "X"}
    assert kinds.prd_text(row) == "D120/?"


def test_a_low_top_above_ground_is_fine(monkeypatch):
    a = next(a for a in aixm.parse() if a.name.startswith("KENNEL FARM"))
    assert a.upper.value == 500 and S.limits_problem(a) is None


def test_items_merged_under_one_name_are_counted():
    issues = Issues()
    issues.add("obstacles", "unnamed", "no height", "OBSTACLE NOT DRAWN", (0, 0, 1, 1))
    assert issues.items[0].item == "unnamed"
    issues.add("obstacles", "unnamed", "no height", "OBSTACLE NOT DRAWN", (5, 5, 6, 6))
    issues.add("obstacles", "unnamed", "no unit", "OBSTACLE NOT DRAWN", (9, 9, 10, 10))
    (i,) = issues.items
    assert i.item == "unnamed (3 items)"
    issues.add("obstacles", "unnamed", "odd", "OBSTACLE NOT DRAWN", (9, 9, 10, 10))   # same place
    assert issues.items[0].item == "unnamed (3 items)"


def test_two_problems_of_one_airspace_at_two_places_count_once():
    from airmap.issues import Pending
    pend = Pending()
    pend.add("AIXM", "SOLENT CTA 2", "area changed", "SHAPE MAY BE WRONG", (0, 0, 1, 1))
    pend.add("AIXM", "SOLENT CTA 2", "outline crosses itself", "SHAPE MAY BE WRONG", (5, 5, 6, 6))
    issues = Issues()
    pend.release(issues)
    (i,) = issues.items
    assert i.item == "SOLENT CTA 2" and "(2 items)" not in i.item and i.bbox == (0, 0, 6, 6)


def test_two_airspaces_of_one_name_are_two_items():
    from airmap.issues import Pending
    issues = Issues()
    for box in ((0, 0, 1, 1), (5, 5, 6, 6)):
        p = Pending()
        p.add("AIXM", "HEBRIDES", "limits", "LIMITS MAY BE WRONG", box)
        p.release(issues)
    assert issues.items[0].item == "HEBRIDES (2 items)"


def _many(n, problem="lighting 'y' is neither YES nor NO", effect="drawn lit: lighting not understood",
          source="obstacles"):
    issues = Issues()
    for k in range(n):
        issues.add(source, f"UK{k:04d}", problem, effect, (k, k, k + 1, k + 1))
    return issues


def test_more_than_twenty_identical_warnings_become_one_line():
    (i,) = _many(25).summarised()
    assert i["item"] == "25 obstacles items" and i["bbox"] == (0, 0, 25, 25)
    assert i["problem"].startswith("lighting") and i["effect"].startswith("drawn lit")


def test_twenty_or_fewer_stay_as_they_are():
    assert len(_many(19).summarised()) == 19 and len(_many(20).summarised()) == 20


def test_groups_with_different_effects_make_two_lines():
    issues = _many(25)
    for k in range(25):
        issues.add("obstacles", f"X{k}", "no height", "OBSTACLE NOT DRAWN", (k, k, k + 1, k + 1))
    assert [i["item"] for i in issues.summarised()] == ["25 obstacles items", "25 obstacles items"]
    assert len(issues.as_dicts()) == 50


def test_problems_that_differ_are_not_merged():
    issues = Issues()
    for k in range(25):
        issues.add("obstacles", f"UK{k}", f"height {k} ft is under the floor", "HEIGHTS MAY BE WRONG", (k, k, k + 1, k + 1))
    assert len(issues.summarised()) == 25


# ---- SAFETY_FIXES_4 fix 7: a sheet merges what concerns it, names the items, counts items

def _found(n, on_sheet, effect="OBSTACLE NOT DRAWN", problem="no height"):
    """n obstacle warnings; the first `on_sheet` lie on the sheet (0 to 1 degree), the rest far off."""
    return [{"source": "obstacles", "item": f"UK{k:04d}", "problem": problem, "effect": effect,
             "bbox": (0.1, 0.1, 0.2, 0.2) if k < on_sheet else (50, 50, 51, 51)} for k in range(n)]


SHEET = (0, 0, 1, 1)


def test_25_items_with_5_on_the_sheet_are_5_lines_and_a_count_of_5():
    from airmap.issues import count
    from airmap.render import chart_sheet as CH
    mine, others = CH.concerning(_found(25, 5), SHEET)
    assert len(mine) == 5 and count(mine) == 5 and others == 20
    assert "WARNING: 5 items" in CH.warning_blocks(mine, others, 200)[0]


def test_25_items_on_the_sheet_are_one_line_naming_10_and_a_count_of_25():
    from airmap.issues import count
    from airmap.render import chart_sheet as CH
    mine, others = CH.concerning(_found(25, 25), SHEET)
    (i,) = mine
    assert i["item"].startswith("25 obstacles items: UK0000, UK0001") and i["item"].endswith("and 15 more")
    assert i["item"].count("UK") == 10 and count(mine) == 25 and others == 0
    assert "WARNING: 25 items" in CH.warning_blocks(mine, 0, 400)[0]
    assert "INCOMPLETE SHEET" in CH.warning_blocks(mine, 0, 400)[0]


def test_two_groups_are_two_lines():
    from airmap.issues import count
    from airmap.render import chart_sheet as CH
    both = _found(25, 25) + _found(25, 25, "HEIGHTS MAY BE WRONG", "units")
    mine, _ = CH.concerning(both, SHEET)
    assert len(mine) == 2 and count(mine) == 50


def test_the_report_keeps_the_old_merged_line():
    (i,) = _many(25).summarised()
    assert i["item"] == "25 obstacles items"


def test_effects_that_say_a_limit_or_altitude_may_be_wrong_are_alarms(monkeypatch, solent):
    """SAFETY_FIXES_4 fix 8: each effect that says something may be missing or wrong makes the
    sheet INCOMPLETE."""
    # limits that do not make sense
    _, issues = _layer(monkeypatch, _with(solent, lower=solent.upper, upper=solent.lower))
    assert all(incomplete(i.effect) for i in issues.items)


def test_limits_that_make_no_sense_and_a_changed_limit_say_both(monkeypatch, solent):
    """SAFETY_FIXES_4 fix 10: an airspace drawn as an unknown area, whose limits also differ from
    the cycle checked, says it is an unknown area (and the changed limits), not only the second."""
    rows, issues = _layer(monkeypatch, _with(solent, lower=solent.upper, upper=solent.lower))
    (i,) = issues.items
    assert "unknown area" in i.effect and "limits now published" in i.effect
    assert "drawn as an unknown area: LIMITS MAY BE WRONG" in i.effect
    assert "at or above" in i.problem and "cycle checked" in i.problem
    assert incomplete(i.effect)
