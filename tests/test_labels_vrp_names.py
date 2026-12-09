from airmap.aero import vrp_place


def test_railway_station_is_shortened_and_kept_together():
    assert vrp_place.wrap("Hook Railway Station").split("\n")[-1] == "RLWY STN"
    assert "RAILWAY" not in vrp_place.wrap("GUILDFORD RAILWAY STATION")
    assert "(RLWY STN)" in vrp_place.wrap("POULTON (RAILWAY STATION)").replace("\n", " ")
