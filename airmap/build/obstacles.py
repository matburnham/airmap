"""NATS Area 1 obstacles (PLAN 2.4, 4.1): VerticalStructure -> chart points.

Field meanings checked against the chart (Green Park turbine: chart 519 (394)):
  ElevatedPoint/elevation   = top of obstacle, ft AMSL (italic on the chart)
  part/verticalExtent       = height above ground, ft AGL (bracketed)
Cranes (largely temporary) are not shown, as on the chart.
Classes: turbine (type WINDMILL), and for other types: high (>= 1000 ft AGL),
multiple (group YES), single; plus the lighted flag.
Cables (TRANSMISSION_LINE points linked by remark) are drawn as single obstacles
for now; chaining them is Phase 2.
"""
import xml.etree.ElementTree as ET

from shapely.geometry import Point

from airmap.issues import around, flag
from airmap.paths import SRC

NS = {"aixm": "http://www.aixm.aero/schema/5.1", "gml": "http://www.opengis.net/gml/3.2"}
EXCLUDE = {"CRANE"}


def source():
    return sorted((SRC / "nats").glob("EG_OBS_DS_AREA1_FULL_*_XML*/*.xml"))[-1]


def feet(el):
    v = float(el.text)
    if el.get("uom") is None:
        raise ValueError("no unit given for a height")
    uom = el.get("uom").upper()
    if uom == "M":
        return v / 0.3048
    if uom != "FT":
        raise ValueError(f"unexpected unit {uom}")
    return v


def parse(path=None, issues=None):
    """Yield (attrs, Point(lon, lat)) for every obstacle drawn on the chart."""
    for _, el in ET.iterparse(path or source(), events=("end",)):
        if el.tag != f"{{{NS['aixm']}}}VerticalStructure":
            continue
        ts = el.find(".//aixm:VerticalStructureTimeSlice", NS)
        typ = ts.findtext("aixm:type", "", NS)
        if typ in EXCLUDE:
            el.clear()
            continue
        try:
            yield _obstacle(ts, typ, issues)
        except (ValueError, AttributeError, TypeError) as e:
            flag(issues, e, "obstacles", ts.findtext("aixm:name", "", NS) or "unnamed",
                 "OBSTACLE NOT DRAWN", _where(ts))
        el.clear()


def _where(ts):
    """Bounds round the obstacle, or None when its position cannot be read."""
    try:
        lat, lon = map(float, ts.find(".//aixm:ElevatedPoint/gml:pos", NS).text.split()[:2])
        return around(lon, lat, 2)
    except (ValueError, AttributeError, TypeError):
        return None


DATASET_FLOOR_FT = 328       # the dataset holds no obstacle lower (100 m): lower means metres
MAX_AGL_OVER_ELEV_FT = 50    # a height above ground more than this over the elevation is odd


def _obstacle(ts, typ, issues=None):
    pos = ts.find(".//aixm:ElevatedPoint/gml:pos", NS)
    lat, lon = map(float, pos.text.split()[:2])  # EPSG:4326 lat/lon order
    elev = feet(ts.find(".//aixm:ElevatedPoint/aixm:elevation", NS))
    agl = feet(ts.find(".//aixm:part//aixm:verticalExtent", NS))
    name = ts.findtext("aixm:name", "", NS) or "unnamed"
    flag_lit = ts.findtext("aixm:lighted", "", NS)
    lit = flag_lit == "YES"
    if flag_lit not in ("YES", "NO"):
        # The cautious reading: a pilot looks for the light.
        lit = True
        flag(issues, ValueError(f"lighting '{flag_lit}' is neither YES nor NO"), "obstacles",
             name, "drawn lit: lighting not understood", _where(ts))
    if agl > elev + MAX_AGL_OVER_ELEV_FT:
        flag(issues, ValueError(f"height above ground {agl:.0f} ft is over its elevation "
                                f"{elev:.0f} ft"), "obstacles", name,
             "drawn as published: HEIGHTS MAY BE WRONG (height and elevation may be exchanged)", _where(ts))
    if agl < DATASET_FLOOR_FT:
        flag(issues, ValueError(f"height {agl:.0f} ft is under the dataset's "
                                f"{DATASET_FLOOR_FT} ft floor: in metres?"), "obstacles", name,
             "drawn as published: HEIGHTS MAY BE WRONG", _where(ts))
    group = ts.findtext("aixm:group", "", NS) == "YES"
    note = ts.findtext(".//aixm:note", "", NS)
    remark = ""
    if "outputremark:" in note:
        remark = note.split("outputremark:", 1)[1].split(", group:")[0].strip()
    if typ == "WINDMILL":
        cls = "turbine"
    elif agl >= 1000:
        cls = "high"
    elif group:
        cls = "multiple"
    else:
        cls = "single"
    return ({"cls": cls, "type": typ, "elev_ft": int(round(elev)), "agl_ft": int(round(agl)),
             "lit": lit, "remark": remark}, Point(lon, lat))


SCHEMA = {"cls": str, "type": str, "elev_ft": int, "agl_ft": int, "lit": bool, "remark": str}
