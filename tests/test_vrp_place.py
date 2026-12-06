"""What the placer takes from the VRP module: wrapping, positions to try, aerodrome names."""
from shapely.geometry import Point

from airmap.aero import vrp_place as V


def test_names_are_wrapped_in_capitals():
    assert V.wrap("Hurst Castle") == "HURST\nCASTLE"


def test_positions_are_tried_nearest_first():
    cands = V.candidates(10.0, 5.0)
    assert [c[2] for c in cands] == sorted(c[2] for c in cands)
    assert cands[0][0] > 0            # east of the marker first


def test_a_vrp_at_an_aerodrome_of_its_name_does_not_repeat_it():
    near = [("Beaulieu", Point(250, 0)), ("Ascot Racecourse", Point(0, 0))]
    assert V.at_own_aerodrome("BEAULIEU (DISUSED AD)", Point(0, 0), near)
    assert not V.at_own_aerodrome("ASCOT", Point(0, 0), near)
    assert not V.at_own_aerodrome("BEAULIEU", Point(5000, 0), near)
