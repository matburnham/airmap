"""Graticule figures and the tier 1 warnings of the label placer (docs/LABELS.md 4.7, step 8)."""
from types import SimpleNamespace as NS

from airmap.labels.graticule import figure
from airmap.render.sheet_edges import tier1_problems


def lab(kind, text, tier, placed, overlap=False):
    return NS(kind=kind, text=text, tier=tier, placed=placed, overlap=overlap, id=text, attrs={})


def test_figures():
    assert figure(50 + 40 / 60, "y") == "50°40'N"
    assert figure(-1.5, "x") == "1°30'W"
    assert figure(0.1666667, "x") == "0°10'E"
    assert figure(-2.0, "x") == "2°W"
    assert figure(51.0, "y") == "51°N"


def test_tier1_problems():
    labels = [lab("aerodrome", "EGHI", 1, False), lab("vrp", "X", 1, True, True),
              lab("town", "OK", 1, True), lab("village", "V", 3, False),
              lab("cas_edge", "CTA", 1, False), lab("cas_inner", "D 2000'-5500'", 1, True, True)]
    got = tier1_problems(labels)
    # an airspace name not placed is `unnamed`'s to report; one placed over another label is reported here
    assert [g["item"] for g in got] == ["EGHI", "X", "D 2000'-5500'"]
    assert "NOT PRINTED" in got[0]["effect"] and "overlaps" in got[1]["problem"]


def test_a_label_placed_by_breaking_a_hard_limit_warns():
    def placed(note):
        l = lab("obstacle", note or "ok", 1, True)
        l.chosen = NS(note=note)
        return l
    got = tier1_problems([placed("over a symbol"), placed("off the frame"), placed("anywhere"),
                          placed("over a symbol off the frame"), placed("")])
    assert [g["problem"] for g in got] == ["no free place for its label"] * 4
    assert "MAY BE HIDDEN" in got[0]["effect"]
    assert "cut by the frame: NOT PRINTED in full" in got[1]["effect"]
    assert "cut by the frame" in got[2]["effect"] and "cut by the frame" in got[3]["effect"]


def test_an_airspace_name_over_a_symbol_warns_too():
    l = lab("cas_edge", "D 2500'-6000'", 1, True)
    l.chosen, l.attrs = NS(note="short over a symbol"), {"name": ""}
    (g,) = tier1_problems([l])
    assert "MAY BE HIDDEN" in g["effect"]


def test_a_label_over_a_symbol_names_the_symbol_and_is_incomplete():
    from airmap.issues import incomplete
    l = lab("cas_edge", "FARNBOROUGH CTA D 1500'-5500'", 1, True)
    l.chosen = NS(note="over a symbol", covers=["the aerodrome symbol of ODIHAM"])
    (g,) = tier1_problems([l])
    assert g["effect"] == "printed over the aerodrome symbol of ODIHAM: that symbol MAY BE HIDDEN"
    assert "FARNBOROUGH" not in g["effect"] and incomplete(g["effect"])


def test_an_overlapping_label_says_which_and_is_incomplete():
    from airmap.issues import incomplete
    l = lab("vrp", "X", 1, True, True)
    l.overlaps = ["EGHI SOUTHAMPTON"]
    (g,) = tier1_problems([l])
    assert "EGHI SOUTHAMPTON" in g["problem"] and g["effect"] == "MAY BE HARD TO READ"
    assert incomplete(g["effect"])


# ---- SAFETY_FIXES_4 fix 9: "printed over" names every symbol it covers

def _lab(note, covers, off=None):
    from types import SimpleNamespace as N
    chosen = N(note=note, covers=covers) if off is None else N(note=note, covers=covers, off=off)
    return N(tier=1, kind="cas_edge", placed=True, overlap=False, id="x", text="LONDON CTR D SFC-2500'",
             attrs={"name": ""}, chosen=chosen)


def test_a_label_over_four_symbols_names_all_four_and_over_five_says_how_many_more(monkeypatch):
    from airmap.render import sheet_edges as SE
    monkeypatch.setattr(SE, "label_text", lambda l: l.text)
    names = ["the aerodrome symbol of A", "the VRP marker of B", "an obstacle symbol (539 (360))",
             "the site symbol of D"]
    (w,) = SE.tier1_problems([_lab("over a symbol", names)])
    assert all(n in w["effect"] for n in names) and "MAY BE HIDDEN" in w["effect"]
    (w,) = SE.tier1_problems([_lab("over a symbol", names + ["e1", "e2", "e3"])])
    assert "and 2 more symbols" in w["effect"] and "e2" not in w["effect"]


def test_a_label_placed_anywhere_inside_the_frame_names_its_symbols_and_is_not_cut(monkeypatch):
    from airmap.render import sheet_edges as SE
    monkeypatch.setattr(SE, "label_text", lambda l: l.text)
    (w,) = SE.tier1_problems([_lab("anywhere", ["the VRP marker of B"], off=False)])
    assert "cut by the frame" not in w["effect"] and "the VRP marker of B" in w["effect"]


def test_a_label_placed_anywhere_and_off_the_frame_says_both(monkeypatch):
    from airmap.render import sheet_edges as SE
    from airmap import issues
    monkeypatch.setattr(SE, "label_text", lambda l: l.text)
    (w,) = SE.tier1_problems([_lab("anywhere", ["the VRP marker of B"], off=True)])
    assert "cut by the frame: NOT PRINTED in full" in w["effect"] and "MAY BE HIDDEN" in w["effect"]
    assert issues.incomplete(w["effect"])


def test_off_the_frame_with_nothing_under_it_is_only_cut(monkeypatch):
    from airmap.render import sheet_edges as SE
    monkeypatch.setattr(SE, "label_text", lambda l: l.text)
    (w,) = SE.tier1_problems([_lab("off the frame", [], off=True)])
    assert "cut by the frame" in w["effect"] and "MAY BE HIDDEN" not in w["effect"]


# ---- SAFETY_FIXES_4 fix 12: a figure cut by the frame is named by its feature

def test_a_cut_site_figure_is_named_by_its_site(monkeypatch):
    from types import SimpleNamespace as N
    from airmap.render import sheet_edges as SE
    lab = N(tier=1, kind="site", placed=True, overlap=False, id="g3", text="550\n/2.6",
            attrs={"name": "LIMERSTONE DOWN HANGGLIDER SITE", "kind": "hang_glider"},
            chosen=N(note="off the frame", covers=[], off=True))
    (w,) = SE.tier1_problems([lab])
    assert w["item"] == "LIMERSTONE DOWN HANGGLIDER SITE" and "'550 /2.6'" in w["problem"]
    assert "'550 /2.6' cut by the frame" in w["effect"]


def test_a_cut_obstacle_figure_is_named_by_its_remark_and_an_unnamed_label_by_its_text():
    from types import SimpleNamespace as N
    from airmap.render import sheet_edges as SE
    ob = N(tier=1, kind="obstacle", placed=True, overlap=False, id="o1", text="470\n(441)",
           attrs={"name": "MAST", "cls": "mast", "remark": "ARFON TV MAST"},
           chosen=N(note="off the frame", covers=[], off=True))
    bare = N(tier=1, kind="obstacle", placed=True, overlap=False, id="o2", text="695\n(604)",
             attrs={"name": "MAST", "cls": "mast", "remark": ""},
             chosen=N(note="off the frame", covers=[], off=True))
    a, b = SE.tier1_problems([ob, bare])
    assert a["item"] == "ARFON TV MAST" and b["item"] == "695 (604)"


def test_an_obstacle_whose_remark_is_the_word_none_is_named_by_its_figure():
    from types import SimpleNamespace as N
    from airmap.render import sheet_edges as SE
    ob = N(tier=1, kind="obstacle", placed=True, overlap=False, id="o1", text="470\n(441)",
           attrs={"name": "MAST", "remark": "None"}, chosen=N(note="off the frame", covers=[], off=True))
    assert SE.tier1_problems([ob])[0]["item"] == "470 (441)"
