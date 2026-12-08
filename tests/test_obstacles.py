import pytest
from collections import Counter

from airmap.build import obstacles


@pytest.fixture(scope="module")
def rows():
    try:
        return list(obstacles.parse())
    except IndexError:
        pytest.skip("obstacle dataset not fetched")


def test_no_cranes(rows):
    assert not any(a["type"] == "CRANE" for a, _ in rows)


def test_green_park_turbine_matches_chart(rows):
    # Chart (2023 Sheet 8 and the legend example): 519 (394), single unlit turbine.
    near = [a for a, p in rows if abs(p.y - 51.4187) < 0.001 and abs(p.x + 0.9856) < 0.001]
    assert near and near[0]["elev_ft"] == 519 and near[0]["agl_ft"] == 394
    assert near[0]["cls"] == "turbine" and not near[0]["lit"]


def test_all_at_least_328ft(rows):
    assert min(a["agl_ft"] for a, _ in rows) >= 328


def test_counts(rows):
    c = Counter(a["cls"] for a, _ in rows)
    assert c["turbine"] == 9157 and c["multiple"] > 0 and c["high"] > 0


NIL_FILE = """<?xml version="1.0"?>
<m xmlns:aixm="http://www.aixm.aero/schema/5.1" xmlns:gml="http://www.opengis.net/gml/3.2"
   xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
 <aixm:VerticalStructure><aixm:timeSlice><aixm:VerticalStructureTimeSlice>
  <aixm:name>NIL MAST</aixm:name><aixm:type>MAST</aixm:type><aixm:lighted>YES</aixm:lighted>
  <aixm:part><aixm:VerticalStructurePart><aixm:verticalExtent uom="FT">400</aixm:verticalExtent>
   <aixm:horizontalProjection><aixm:Surface><aixm:ElevatedPoint>
   <gml:pos>50.8 -1.4</gml:pos><aixm:elevation xsi:nil="true"/></aixm:ElevatedPoint>
   </aixm:Surface></aixm:horizontalProjection></aixm:VerticalStructurePart></aixm:part>
 </aixm:VerticalStructureTimeSlice></aixm:timeSlice></aixm:VerticalStructure>
</m>"""


def test_obstacle_with_a_nil_height_is_flagged_not_fatal(tmp_path):
    from airmap.issues import Issues
    f = tmp_path / "o.xml"
    f.write_text(NIL_FILE)
    issues = Issues()
    assert list(obstacles.parse(f, issues)) == []
    (i,) = issues.items
    assert i.effect == "OBSTACLE NOT DRAWN" and i.item == "NIL MAST"
    assert i.bbox is not None and i.bbox[0] < -1.4 < i.bbox[2]


def _file(tmp_path, lighted="YES", elev="900", unit="FT", agl="400"):
    f = tmp_path / "o.xml"
    uom = f' uom="{unit}"' if unit else ""
    f.write_text(NIL_FILE.replace("<aixm:lighted>YES", f"<aixm:lighted>{lighted}")
                 .replace('<aixm:elevation xsi:nil="true"/>',
                          f'<aixm:elevation{uom}>{elev}</aixm:elevation>')
                 .replace('uom="FT">400', f'{uom}>{agl}'))
    return f


def test_a_lighting_flag_not_understood_is_drawn_lit_and_warned(tmp_path):
    from airmap.issues import Issues
    f = _file(tmp_path, lighted="Y")
    issues = Issues()
    ((a, _),) = list(obstacles.parse(f, issues))
    assert a["lit"] and issues.items[0].effect == "drawn lit: lighting not understood"


def test_a_height_over_its_elevation_is_drawn_as_published_and_warned(tmp_path):
    from airmap.issues import Issues
    issues = Issues()
    ((a, _),) = list(obstacles.parse(_file(tmp_path, elev="300", agl="400"), issues))
    from airmap.issues import incomplete
    assert a["agl_ft"] == 400 and "exchanged" in issues.items[0].effect
    assert incomplete(issues.items[0].effect)        # SAFETY_FIXES_4 fix 8: a height may be wrong


def test_a_missing_unit_is_not_drawn_and_is_named(tmp_path):
    from airmap.issues import Issues
    issues = Issues()
    assert list(obstacles.parse(_file(tmp_path, unit=""), issues)) == []
    (i,) = issues.items
    assert i.item == "NIL MAST" and i.effect == "OBSTACLE NOT DRAWN"


def test_a_height_under_the_dataset_floor_is_drawn_and_warned(tmp_path):
    from airmap.issues import Issues, incomplete
    issues = Issues()
    ((a, _),) = list(obstacles.parse(_file(tmp_path, elev="900", agl="107"), issues))
    assert a["agl_ft"] == 107
    (i,) = issues.items
    assert "328 ft floor" in i.problem and incomplete(i.effect) and i.bbox is not None


def test_a_height_at_the_floor_is_not_warned(tmp_path):
    from airmap.issues import Issues
    issues = Issues()
    list(obstacles.parse(_file(tmp_path, elev="900", agl="328"), issues))
    assert not issues.items


def test_the_real_file_has_nothing_under_the_floor():
    from airmap.issues import Issues
    issues = Issues()
    list(obstacles.parse(issues=issues))
    assert not issues.items
