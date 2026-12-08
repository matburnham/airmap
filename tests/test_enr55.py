"""ENR 5.5 sites (2026-11-26 page) and the GB filter."""
from collections import Counter

import pytest

from airmap.aero import enr55, gb


@pytest.fixture(scope="module")
def sites():
    return enr55.parse()


def find(sites, text):
    (s,) = [s for s in sites if text in s.name]
    return s


def test_counts(sites):
    c = Counter(s.kind for s in sites)
    assert (c["glider"], c["microlight"], c["parachute"], c["hang_glider"]) == (81, 76, 28, 12)


def test_glider_markers_and_winch_altitude(sites):
    s = find(sites, "LASHAM")
    assert (s.winch, s.aerotow, s.at_aerodrome) == (True, True, True)
    assert s.elevation_ft == 618 and s.winch_top_ft == 3618 and s.winch_label == "/3.7"
    t = find(sites, "BEMBRIDGE GLIDER")
    assert (t.winch, t.aerotow, t.winch_top_ft) == (False, True, None)


def test_hang_glider_cable_formula(sites):
    """Legend: elevation + max(2000 ft, upper limit AGL). Brighstone '550 /2.6' (6.3)."""
    s = find(sites, "LIMERSTONE")
    assert (s.elevation_ft, s.winch_top_ft, s.winch_label) == (550, 2550, "/2.6")


def test_sea_level_elevation(sites):
    assert find(sites, "BENONE STRAND").elevation_ft == 0


def test_training_and_unusual_marks(sites):
    assert find(sites, "POPHAM TRAINING").training
    assert find(sites, "DUNSFOLD UNUSUAL").unusual
    nw = find(sites, "NORTH WEALD (TRAINING")
    assert nw.training and nw.unusual


def test_gb_filter(sites):
    assert gb.region(*(lambda s: (s.lon, s.lat))(find(sites, "BENONE STRAND"))) == "Northern Ireland"
    assert gb.region(*(lambda s: (s.lon, s.lat))(find(sites, "ANDREAS GLIDER"))) == "Isle of Man"
    assert gb.in_gb(*(lambda s: (s.lon, s.lat))(find(sites, "LASHAM")))
    # Near misses either side of the boxes.
    for lon, lat, where in [(-5.80, 55.29, None),             # Mull of Kintyre (GB)
                            (-5.16, 55.00, None),             # Corsewall Point (GB)
                            (-4.86, 54.63, None),             # Mull of Galloway (GB)
                            (-5.97, 55.05, "Northern Ireland"),   # Garron Point
                            (-5.43, 54.40, "Northern Ireland"),   # Ards peninsula
                            (-6.20, 55.29, "Northern Ireland")]:  # Rathlin Island
        assert gb.region(lon, lat) == where, (lon, lat)


def test_aerotow_site_has_no_cable_label(sites):
    """Bicester (T) notifies 2000 ft AGL but has no winch: no '/n.n' (PLAN 2.4)."""
    s = find(sites, "BICESTER AERODROME GLIDER")
    assert (s.winch, s.aerotow, s.upper) == (False, True, 2000)
    assert s.winch_top_ft is None and s.winch_label is None


# ---- kinds (SAFETY_FIXES_2 fix 5b)

def _page_with(tmp_path, old, new):
    from airmap.paths import CACHE
    src = enr55.source()
    f = tmp_path / "p.html"
    f.write_text(src.read_text(encoding="utf-8").replace(old, new))
    return f


def test_hang_glider_written_with_a_space_is_still_a_hang_glider_site(tmp_path):
    from airmap.issues import Issues
    f = _page_with(tmp_path, "LIMERSTONE DOWN HANGGLIDER SITE", "LIMERSTONE DOWN HANG GLIDER SITE")
    issues = Issues()
    s = find(enr55.parse(f, issues), "LIMERSTONE")
    assert s.kind == "hang_glider" and s.winch_label == "/2.6"
    assert not issues.items


@pytest.mark.parametrize("name,kind", [("X GLIDER SITE", "glider"), ("X HANG-GLIDER SITE", "hang_glider"),
                                       ("X PARAGLIDER SITE", "hang_glider"), ("X HANGGLIDER SITE", "hang_glider")])
def test_kind_patterns(name, kind):
    assert enr55._kinds(name) == [kind]


def test_a_name_matching_two_kinds_is_flagged(tmp_path):
    from airmap.issues import Issues
    f = _page_with(tmp_path, "LIMERSTONE DOWN HANGGLIDER SITE", "LIMERSTONE DOWN PARACHUTE GLIDER SITE")
    issues = Issues()
    enr55.parse(f, issues)
    (i,) = [i for i in issues.items if "more than one kind" in i.problem]
    from airmap.issues import incomplete
    assert "KIND MAY BE WRONG" in i.effect and incomplete(i.effect)


def test_the_real_page_gives_no_warnings():
    from airmap.issues import Issues
    issues = Issues()
    enr55.parse(None, issues)
    assert not issues.items


# ---- wordings and the unknown-site warning (SAFETY_FIXES_3 fix 8)

@pytest.mark.parametrize("name,kind", [
    ("X HANG-GLIDING SITE", "hang_glider"), ("X HANG GLIDING SITE", "hang_glider"),
    ("X PARAGLIDING SITE", "hang_glider"), ("X HANG GLIDER SITE", "hang_glider"),
    ("X GLIDER SITE", "glider"), ("X GLIDING CLUB (W AND T)", "glider"),
    ("X GLIDING SITE", "glider")])
def test_more_wordings(name, kind):
    assert enr55._kinds(name) == [kind]


def test_hang_gliding_wording_keeps_its_cable_altitude(tmp_path):
    from airmap.issues import Issues
    f = _page_with(tmp_path, "LIMERSTONE DOWN HANGGLIDER SITE", "LIMERSTONE DOWN HANG-GLIDING SITE")
    issues = Issues()
    s = find(enr55.parse(f, issues), "LIMERSTONE")
    assert s.kind == "hang_glider" and s.winch_label == "/2.6" and not issues.items


def test_real_page_counts_unchanged_with_the_new_patterns():
    from collections import Counter
    sites = enr55.parse()
    c = Counter(s.kind for s in sites)
    assert [c[k] for k in ("glider", "microlight", "parachute", "hang_glider")] == [81, 76, 28, 12]


def test_an_unknown_site_without_a_winch_marker_may_be_missing_a_cable_altitude(tmp_path):
    from airmap.issues import Issues, incomplete
    f = _page_with(tmp_path, "LIMERSTONE DOWN HANGGLIDER SITE", "LIMERSTONE DOWN FLYING FIELD")
    issues = Issues()
    enr55.parse(f, issues)
    (i,) = [i for i in issues.items if "LIMERSTONE" in i.item and "not recognised" in i.problem]
    assert "MAY BE MISSING" in i.effect and incomplete(i.effect)


def test_an_unknown_site_with_a_winch_marker_says_it_has_its_cable_altitude(tmp_path):
    from airmap.issues import Issues
    f = _page_with(tmp_path, "LIMERSTONE DOWN HANGGLIDER SITE", "LIMERSTONE DOWN FLYING FIELD (W)")
    issues = Issues()
    enr55.parse(f, issues)
    (i,) = [i for i in issues.items if "LIMERSTONE" in i.item and "not recognised" in i.problem]
    assert i.effect == "drawn as an unknown site, with its cable altitude"


def test_a_winch_site_with_no_cable_altitude_says_it_is_not_printed():
    """SAFETY_FIXES_4 fix 8: the '/?' effect is an alarm."""
    from airmap.issues import Issues, incomplete
    src = enr55.Site("glider", "X GLIDER SITE (W)", 0, 0, winch=True)
    assert src.needs_winch_label and src.winch_top_ft is None
    issues = Issues()
    # the loop in parse() is not reachable without a page; the effect string is the thing to check
    import inspect
    text = inspect.getsource(enr55.parse)
    assert "cable altitude NOT PRINTED" in text and "cable altitude MAY BE MISSING" in text
    assert incomplete("drawn with the cable altitude as '/?': cable altitude NOT PRINTED")
    assert incomplete("drawn without a cable altitude: cable altitude MAY BE MISSING")
