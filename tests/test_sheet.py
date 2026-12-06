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
