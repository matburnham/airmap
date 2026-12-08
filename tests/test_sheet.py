from datetime import date

import pytest

from airmap.__main__ import centre
from airmap.build.area import sheet_area


def test_sheet_area_matches_paper():
    a = sheet_area("x", (51.0, -1.5), "a4")
    assert (a.half_w, a.half_h) == pytest.approx((285 * 125, 182 * 125))
    p = sheet_area("x", (51.0, -1.5), "a4", portrait=True)
    assert (p.half_w, p.half_h) == pytest.approx((198 * 125, 266 * 125))
    b = sheet_area("x", (51.0, -1.5), "a3")
    assert (b.half_w, b.half_h) == pytest.approx((408 * 125, 269 * 125))


def test_out_of_date_warning():
    from airmap.render.sheet import out_of_date
    assert out_of_date(date(2026, 11, 26), date(2026, 12, 5)) == ""
    assert "OUT OF DATE" in out_of_date(date(2026, 11, 26), date(2026, 12, 24))


def _w(item, bbox, effect="drawn: check"):
    return {"source": "AIXM", "item": item, "problem": "odd", "effect": effect,
            "bbox": bbox}


def test_warnings_are_wrapped_for_the_foot_of_the_sheet():
    from airmap.render.sheet import warning_lines
    aip = date(2026, 11, 26)
    assert warning_lines(aip, date(2026, 12, 5), [], 100) == ([], [])
    found = [_w(f"AREA {n}", None, "NOT DRAWN") for n in range(5)]
    lines, page2 = warning_lines(aip, date(2026, 12, 24), found, 100, others=3)
    assert lines[0].startswith("OUT OF DATE") and max(map(len, lines)) <= 100 and not page2
    text = " ".join(lines)
    assert "INCOMPLETE SHEET:" in text and "5 items" in text and "AREA 4" in text
    assert "3 other warnings" in text


def test_every_relevant_warning_is_listed_across_the_two_pages():
    from airmap.render.sheet import warning_lines
    found = [_w(f"AREA {n}", (-1.5, 50.8, -1.4, 50.9)) for n in range(30)]
    lines, page2 = warning_lines(date(2026, 11, 26), date(2026, 12, 5), found, 100)
    assert len(lines) == 12 and lines[-1] == "CONTINUED ON PAGE 2"
    assert all(f"AREA {n}:" in " ".join(page2) for n in range(30))


def test_a_sheet_hears_of_its_own_area_and_of_the_whole_source_only():
    from airmap.render import chart_sheet as CH
    solent, kemble, source_wide = (_w("A", (-1.6, 50.7, -1.2, 51.0)),
                                   _w("B", (-2.2, 51.6, -2.0, 51.7)), _w("C", None))
    mine, others = CH.concerning([solent, kemble, source_wide], (-2.0, 50.4, -0.8, 51.2))
    assert [i["item"] for i in mine] == ["A", "C"] and others == 1


def test_duplicate_problems_of_one_item_make_one_line():
    from airmap.issues import Issues
    issues = Issues()
    issues.add("AIXM", "SOLENT CTA 2", "bad unit", "drawn: check", (0, 0, 1, 1))
    issues.add("AIXM", "SOLENT CTA 2", "without a base", "NOT DRAWN", (0, 0, 2, 2))
    (i,) = issues.items
    assert i.problem == "bad unit; without a base" and i.effect == "NOT DRAWN"
    assert i.bbox == (0, 0, 2, 2)


def test_centre_must_be_in_britain():
    assert centre("50.8,-1.45") == (50.8, -1.45)
    with pytest.raises(Exception):
        centre("-1.45,50.8")


# ---- every warning reaches a page; INCOMPLETE means what it says (SAFETY_FIXES_2 fix 7)

def test_150_warnings_are_spread_over_pages_that_each_fit():
    from airmap.build.area import MARGIN_MM, page_mm
    from airmap.render import sheet
    found = [_w(f"AREA {n}", (-1.5, 50.8, -1.4, 50.9)) for n in range(150)]
    _, page2 = sheet.warning_lines(date(2026, 11, 26), date(2026, 12, 5), found, 100)
    _, ph = page_mm("a4", False)
    pages = sheet.paginate(page2, sheet.warnings_per_page(ph))
    assert len(pages) > 1 and sum(map(len, pages)) == len(page2)
    text = " ".join(page2)
    assert all(f"AREA {n}:" in text for n in range(150))
    for p in pages:
        assert len(p) * sheet.WARNING_PT * sheet.MM_PER_PT * sheet.LINE_EM <= ph - 2 * MARGIN_MM - 8


def test_a_review_square_with_60_warnings_cuts_to_its_box_and_lists_all_on_later_pages(monkeypatch):
    from airmap.render import chart_sheet as CH
    monkeypatch.setattr(CH, "warnings_found",
                        lambda: [{**_w(f"AREA {n}", None, "NOT DRAWN"), "problem": f"odd {n}"} for n in range(60)])
    text, page2 = CH.warning_text(None, fit=30)
    assert len(text.rstrip("\n").split("\n")) == 30 and "CONTINUED ON PAGE 2" in text
    assert all(f"AREA {n}:" in " ".join(page2) for n in range(60))
    text, page2 = CH.warning_text(None, fit=500)
    assert not page2 and "AREA 59" in text


@pytest.mark.parametrize("effect", [
    "'4500' NOT PRINTED on this sheet", "limits NOT PRINTED on this sheet (D 700')",
    "counts differ from those checked on 2026-11-26: compare the source; an item MAY BE MISSING",
    "outline drawn without the hole: SHAPE WRONG there", "OBSTACLE NOT DRAWN",
    "drawn as its largest part: SHAPE MAY BE WRONG"])
def test_incomplete_for_each_effect_that_says_so(effect):
    from airmap.issues import incomplete
    from airmap.render import chart_sheet as CH
    assert incomplete(effect) and CH.incomplete([_w("x", None, effect)])


def test_a_check_only_effect_is_not_incomplete():
    from airmap.issues import incomplete, severity
    assert not incomplete("drawn as a winch site: check")
    assert severity("'x' NOT PRINTED on this sheet") == 3 and severity("SHAPE MAY BE WRONG") == 2


# ---- the map is printed at the height its labels were placed for (SAFETY_FIXES_2 fix 9)

def _settle(sequence, lines_of):
    from airmap.render.sheet import settle
    placed = []

    def place(room):
        placed.append(room)
        return len(placed), sequence[len(placed) - 1]
    result, found, room = settle(place, lambda f: sum(lines_of[x] for x in f), 0)
    return placed, result, found, room


def test_room_made_for_a_problem_that_goes_away_is_kept():
    placed, result, found, room = _settle([["A"], [], []], {"A": 2})
    assert placed == [0, 2] and room == 2 and result == 2 and found == []
    # the last placing was done for the room the page is laid out with


def test_room_only_grows_when_a_second_pass_finds_more_then_less():
    placed, result, found, room = _settle([["A"], ["B", "C"], ["B"]], {"A": 1, "B": 2, "C": 3})
    assert placed == [0, 1, 5] and room == 5 and found == ["B"]


def test_room_that_never_settles_raises():
    from airmap.render.sheet import settle
    with pytest.raises(RuntimeError):
        settle(lambda room: (None, room + 1), lambda f: f + 1, 0)


# ---- the sheet's dates are the aero build's (SAFETY_FIXES_2 fix 11)

def _sources(aip="2026-11-26", folder="2026-11-26-AIRAC"):
    d = aip.replace("-", "")
    return {"nats_aip": {"effective": aip, "read": f"EG_AIP_DS_FULL_{d}.xml"},
            "nats_obstacles": {"effective": aip, "read": f"EG_OBS_DS_AREA1_FULL_{d}.xml"},
            "nats_vrp": {"effective": "2026-09-03", "read": "EG_VRP_DS_AREA1_FULL_20260903.csv"},
            "nats_aerosites": {"dated": "2026-10-29"},
            "nats_aip_html": {"airac_folder": folder, "read": f"{folder}, {folder}",
                              "pages": {"ENR 2.2": folder, "ENR 5.5": folder}},
            "os_OpenZoomstack": {"recorded": "2026-12-04T00:26:28+00:00"}}


def _point_at(monkeypatch, tmp_path, built, fetched):
    import json
    from airmap.render import sheet
    (tmp_path / "report.json").write_text(json.dumps({"sources": built} if built is not None else {}))
    (tmp_path / "manifest.json").write_text(json.dumps({"sources": fetched}))
    monkeypatch.setattr(sheet, "REPORT", tmp_path / "report.json" if built is not None
                        else tmp_path / "none.json")
    monkeypatch.setattr(sheet, "MANIFEST", tmp_path / "manifest.json")
    return sheet


def test_dates_come_from_the_build_when_it_is_of_the_data_fetched(monkeypatch, tmp_path):
    sheet = _point_at(monkeypatch, tmp_path, _sources(), _sources())
    aip, text = sheet.data_dates()
    assert aip == date(2026, 11, 26) and "NATS AIP 2026-11-26" in text


def test_a_manifest_one_cycle_newer_stops_the_sheet(monkeypatch, tmp_path):
    sheet = _point_at(monkeypatch, tmp_path, _sources(), _sources("2026-12-24", "2026-12-24-AIRAC"))
    with pytest.raises(sheet.StaleBuild, match="build is from 2026-11-26, the data fetched is "
                                                "2026-12-24.*aero-build"):
        sheet.data_dates()


def test_a_build_of_another_file_than_the_manifest_names_stops_the_sheet(monkeypatch, tmp_path):
    built = _sources()
    built["nats_aip"]["read"] = "EG_AIP_DS_FULL_20261029.xml"
    sheet = _point_at(monkeypatch, tmp_path, built, _sources())
    with pytest.raises(sheet.StaleBuild):
        sheet.data_dates()


def test_no_report_stops_the_sheet(monkeypatch, tmp_path):
    sheet = _point_at(monkeypatch, tmp_path, None, _sources())
    with pytest.raises(sheet.StaleBuild, match="aero-build"):
        sheet.data_dates()


@pytest.mark.parametrize("effect,expected", [
    ("drawn at the published centre: POSITION MAY BE WRONG", True),
    ("the symbol MAY BE HIDDEN", True), ("MAY BE HARD TO READ", True),
    ("drawn as an unknown site", False), ("drawn, but the height may be wrong", False)])
def test_alarm_words_in_capitals_make_a_sheet_incomplete(effect, expected):
    from airmap.issues import incomplete
    assert incomplete(effect) is expected


def test_severity_of_the_alarm_words():
    from airmap.issues import severity
    assert severity("POSITION MAY BE WRONG") == 2
    assert severity("the symbol MAY BE HIDDEN") == 1 and severity("may be wrong") == 1
    assert severity("OBSTACLE NOT DRAWN") == 3


def test_printed_leaves_out_the_review_layer_and_keeps_the_order():
    from types import SimpleNamespace
    from airmap.render import sheet
    names = ["label points", "label dropped", "keep clear", "airspace", "ground"]
    layers = [SimpleNamespace(name=(lambda n=n: n)) for n in names]
    assert [l.name() for l in sheet.printed(layers)] == ["label points", "keep clear", "airspace", "ground"]


# ---- each ENR page is of the build's cycle (SAFETY_FIXES_3 fix 19)

def _sources_for_dates(pages):
    built = {"nats_aip": {"effective": "2026-11-26", "read": "EG_AIP_DS_20261126_XML.xml"},
             "nats_aip_html": {"airac_folder": "2026-11-26-AIRAC", "read": "2026-11-26-AIRAC, 2026-11-26-AIRAC"}}
    if pages is not None:
        built["nats_aip_html"]["pages"] = pages
    fetched = {"nats_aip": {"effective": "2026-11-26"}, "nats_aip_html": {"airac_folder": "2026-11-26-AIRAC"}}
    return built, fetched


def test_pages_of_one_cycle_pass():
    from airmap.render import sheet
    sheet.check_build_is_current(*_sources_for_dates({"ENR 2.2": "2026-11-26-AIRAC", "ENR 5.5": "2026-11-26-AIRAC"}))


def test_one_page_of_another_cycle_stops_and_names_it():
    from airmap.render import sheet
    built, fetched = _sources_for_dates({"ENR 2.2": "2026-11-26-AIRAC", "ENR 5.5": "2026-10-29-AIRAC"})
    with pytest.raises(sheet.StaleBuild, match="ENR 5.5"):
        sheet.check_build_is_current(built, fetched)


def test_a_report_without_pages_stops():
    from airmap.render import sheet
    with pytest.raises(sheet.StaleBuild, match="pages not recorded"):
        sheet.check_build_is_current(*_sources_for_dates(None))
