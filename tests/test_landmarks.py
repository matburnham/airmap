from airmap.build.landmarks import classify, output_mw


def plant(source, output=None, area=0.0):
    tags = {"power": "plant", "plant:source": source}
    if output:
        tags["plant:output:electricity"] = output
    return classify(tags, area)


def test_output_units():
    assert output_mw("140 MW") == 140
    assert output_mw("49 kW") == 0.049
    assert output_mw("1.2 GW") == 1200
    assert output_mw("yes") is None
    assert output_mw(None) is None


def test_large_stations_only():
    assert plant("oil", "140 MW") == "power_station"
    assert plant("nuclear", "1.2 GW") == "power_station"
    assert plant("gas", "45 MW", area=1e6) is None
    assert plant("gas", area=300_000) == "power_station"   # no figure: by site size
    assert plant("gas", "yes", area=5_000) is None
    assert plant("biogas", "500 MW") is None
    assert plant("solar", area=1e6) is None
    assert plant("", area=1e6) is None
