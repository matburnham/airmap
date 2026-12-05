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


def test_warnings_are_wrapped_for_the_foot_of_the_sheet():
    from airmap.render.sheet import warning_lines
    aip = date(2026, 11, 26)
    assert warning_lines(aip, date(2026, 12, 5), [], 100) == []
    found = [{"item": f"AREA {n}", "effect": "NOT DRAWN"} for n in range(11)]
    lines = warning_lines(aip, date(2026, 12, 24), found, 100)
    assert lines[0].startswith("OUT OF DATE") and max(map(len, lines)) <= 100
    text = " ".join(lines)
    assert "WARNING: 11 items" in text and "AREA 7" in text and "and 3 more" in text


def test_centre_must_be_in_britain():
    assert centre("50.8,-1.45") == (50.8, -1.45)
    with pytest.raises(Exception):
        centre("-1.45,50.8")
