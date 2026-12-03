from datetime import date

from airmap.fetch.nats import DATASETS, choose

B = "https://x/ICAO_AIP/"
URLS = [B + "EG_AIP_DS_20261126_XML.zip", B + "EG_AIP_DS_20261224_XML.zip",
        B + "EG_AIP_DS_20261029_XML.zip", B + "EG_AIP_DS_FULL_20261126_KML.zip"]


def test_chooses_effective_not_next():
    (url, eff, corr), _ = choose(URLS, DATASETS["nats_aip"], date(2026, 12, 3))
    assert url.endswith("EG_AIP_DS_20261126_XML.zip") and eff == date(2026, 11, 26)


def test_next_cycle_on_its_date():
    (url, eff, _), _ = choose(URLS, DATASETS["nats_aip"], date(2026, 12, 24))
    assert eff == date(2026, 12, 24)


def test_highest_correction_wins():
    urls = URLS + [B + "EG_AIP_DS_20261126_XML_CORR1.zip", B + "EG_AIP_DS_20261126_XML_CORR2.zip"]
    (url, eff, corr), _ = choose(urls, DATASETS["nats_aip"], date(2026, 12, 3))
    assert corr == 2 and url.endswith("_CORR2.zip")


def test_kml_not_matched():
    _, cands = choose(URLS, DATASETS["nats_aip"], date(2026, 12, 3))
    assert all("KML" not in c[2] for c in cands)


def test_nothing_effective():
    chosen, _ = choose(URLS, DATASETS["nats_aip"], date(2026, 1, 1))
    assert chosen is None
