"""A source that comes out empty or misplaced stops the build; a count that merely differs
warns on every sheet (SAFETY_FIXES 2)."""
import pytest
from shapely.geometry import box

from airmap.aero import aixm, sanity
from airmap.aero import build as B
from airmap.issues import Issues


def test_empty_source_raises():
    with pytest.raises(sanity.SourceError, match="obstacles"):
        sanity.counts({"obstacles": 0}, Issues())


def test_far_too_few_raises():
    with pytest.raises(sanity.SourceError):
        sanity.counts({"obstacles": 4000}, Issues())


def test_a_count_ten_per_cent_short_warns_on_every_sheet():
    issues = Issues()
    sanity.counts({"obstacles": 9000, "VRPs": 368}, issues)
    (i,) = issues.items
    assert i.item == "obstacles" and "counts differ" in i.effect


def test_swapped_coordinates_stop_the_build():
    ext = sanity.Extent("obstacles", Issues())
    for lat, lon in [(-1.4, 50.8), (-0.1, 51.5)]:
        ext.ok("mast", (50.8, -1.4))        # lat in the lon place: lon 50.8 is far away
    with pytest.raises(sanity.SourceError, match="swapped"):
        ext.finish()


def test_one_point_outside_is_dropped_with_an_issue():
    issues = Issues()
    ext = sanity.Extent("obstacles", issues)
    for _ in range(199):
        assert ext.ok("mast", (-1.4, 50.8))
    assert not ext.ok("odd mast", (51.0, 1.0))
    ext.finish()                              # 0.5 %: not a whole-source failure
    (i,) = issues.items
    assert i.item == "odd mast" and i.effect.startswith("NOT DRAWN")


def test_airspace_far_outside_the_box_is_dropped(monkeypatch):
    a = next(a for a in aixm.parse() if a.name.strip() == "SOLENT CTA 2")
    monkeypatch.setattr(aixm, "polygon", lambda *x, **k: box(50, -1, 51, 0))
    monkeypatch.setattr(aixm, "parse", lambda *x, **k: iter([a]))
    issues = Issues()
    with pytest.raises(sanity.SourceError):     # the only airspace, so all of the source
        B.airspace_layer({}, issues)
    assert any(i.effect.startswith("NOT DRAWN") for i in issues.items)


def test_real_counts_pass():
    issues = Issues()
    sanity.counts(dict(sanity.EXPECTED), issues)
    assert not issues.items
