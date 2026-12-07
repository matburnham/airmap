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


# ---- obstacle values (SAFETY_FIXES_2 fix 4)

def _obs(n=1000, elev=846, agl=415, lit_every=5):
    return [({"agl_ft": agl, "elev_ft": elev, "lit": i % lit_every == 0}, None) for i in range(n)]


def test_obstacle_values_pass():
    sanity.values(_obs(), Issues())


def test_heights_in_metres_stop_the_build():
    with pytest.raises(sanity.SourceError, match="metres"):
        sanity.values(_obs(agl=int(415 / 3.28)), Issues())


def test_elevation_and_height_exchanged_stop_the_build():
    with pytest.raises(sanity.SourceError, match="obstacles"):
        sanity.values(_obs(elev=415, agl=846), Issues())


def test_an_odd_lit_share_warns_but_does_not_stop():
    issues = Issues()
    sanity.values(_obs(lit_every=1), issues)
    assert len(issues) == 1


# ---- VRPs and MATZ positions (SAFETY_FIXES_2 fix 6)

def _vrp_csv(tmp_path, rows):
    f = tmp_path / "v.csv"
    f.write_text("VRP name,Aerodrome,Latitude,Longitude\n"
                 + "".join(f"{n},X,{la},{lo}\n" for n, la, lo in rows))
    return f


GOOD = ("A", "510000N", "0010000W")


def test_vrps_with_latitude_and_longitude_exchanged_stop_the_build(tmp_path):
    f = _vrp_csv(tmp_path, [("A", "0010000W", "510000N")] * 5)
    with pytest.raises(sanity.SourceError, match="VRPs"):
        B._vrps(Issues(), f)


def test_one_vrp_out_of_the_box_is_flagged_and_dropped(tmp_path):
    f = _vrp_csv(tmp_path, [GOOD] * 199 + [("ODD", "0010000W", "510000N")])
    issues = Issues()
    out = B._vrps(issues, f)
    assert len(out) == 199
    (i,) = issues.items
    assert i.item == "ODD" and i.effect.startswith("NOT DRAWN")


def test_one_matz_out_of_the_box_is_flagged_and_dropped(monkeypatch):
    from airmap.aero import enr22
    zones = enr22.parse()
    bad = [z for z in zones]
    bad[0] = enr22.Matz(**{**bad[0].__dict__, "lat": 0.0})
    monkeypatch.setattr(enr22, "parse", lambda *a, **k: bad)
    ext = sanity.Extent("ENR 2.2", Issues())
    assert sum(ext.ok(z.name, (z.lon, z.lat)) for z in bad) == len(bad) - 1
