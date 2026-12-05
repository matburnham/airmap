"""Large water names placed from data (no hand-drawn lines)."""
from shapely.geometry import LineString, box

from airmap.build import waters as W


def test_axis_runs_along_the_middle_of_a_channel():
    channel = LineString([(0, 0), (10000, 1000), (20000, 0)]).buffer(1500, cap_style="flat")
    line = W.axis_line(channel)
    assert line.within(channel.buffer(1)) and line.length > 17000
    assert line.coords[0][0] < line.coords[-1][0]          # reads left to right
    assert abs(line.interpolate(0.5, normalized=True).y - 1000) < 500


def test_a_steep_channel_reads_top_to_bottom():
    line = W.axis_line(box(0, 0, 3000, 20000))
    assert line.coords[0][1] > line.coords[-1][1]
    assert abs(line.interpolate(0.5, normalized=True).x - 1500) < 300


def test_narrow_water_gets_no_line():
    assert W.axis_line(box(0, 0, 20000, 500)) is None


def test_spacing_fits_the_line():
    assert W.spacing_pt("The Solent", 20000) == 7.0
    assert 0 < W.spacing_pt("Southampton Water", 11000) < 2
    assert W.spacing_pt("Southampton Water", 6000) is None


def test_english_name_is_preferred():
    a = {"name1": "Aber Afon Hafren", "name1_lang": "cym", "name2": "Severn Estuary",
         "name2_lang": "eng"}
    assert W.english(a) == "Severn Estuary"


def test_large_waters_only():
    sea = box(0, 0, 40000, 20000)
    row = lambda name, size: ({"name1": name, "mbr_xmin": 5000, "mbr_ymin": 5000,
                               "mbr_xmax": 5000 + size, "mbr_ymax": 9000}, None)
    got, points = W.large([row("Big Water", 25000), row("Little Bay", 3000)], sea,
                  box(0, 0, 40000, 20000))
    assert [a["name"] for a, _ in got] == ["Big Water"] and points == []
