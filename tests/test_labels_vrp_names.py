from airmap.aero import vrp_place


def test_railway_station_is_shortened_and_kept_together():
    assert vrp_place.wrap("Hook Railway Station").split("\n")[-1] == "RLWY STN"
    assert "RAILWAY" not in vrp_place.wrap("GUILDFORD RAILWAY STATION")
    assert "(RLWY STN)" in vrp_place.wrap("POULTON (RAILWAY STATION)").replace("\n", " ")


def test_a_numbered_junction_is_shortened():
    one_line = lambda n: vrp_place.wrap(n).replace("\n", " ")
    assert one_line("M3 JUNCTION 4") == "M3 J4"
    assert one_line("M25 JUNCTION 7/M23 JUNCTION 8") == "M25 J7/M23 J8"
    assert one_line("M9 JUNCTION 1A (KIRKLISTON)") == "M9 J1A (KIRKLISTON)"
    assert one_line("TADCASTER JUNCTION") == "TADCASTER JUNCTION"
