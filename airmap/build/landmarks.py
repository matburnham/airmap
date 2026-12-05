"""OSM landmarks and runways (PLAN 4.3, 6.1): classify the filtered extract.

Classes are candidates; each is spot-checked against the chart squares and kept or
moved to the out-of-v1 list with its reason.
"""
import json
import math
import re
import subprocess
import tempfile

from shapely.geometry import shape

from airmap.paths import SRC
from airmap.settings import get

SAME_DEG = 0.0005  # about 50 m: the same object exported twice


# Classes drawn in v1 (Phase 1 decision, 2026-12-04; PLAN 6.1). The rest are still
# classified so their counts stay visible, but are not drawn (PLAN 6.2).
V1 = {"lighthouse", "windmill", "hill_figure", "power_station", "runway", "services"}


# A power station is a landmark when it is big enough to pick out from the air: not
# the farm digesters, small hydro and landfill-gas engines that OSM also calls plants.
# Sources never drawn; then an output of POWER_MIN_MW or more or, where OSM gives no
# figure, a site of POWER_MIN_M2 or more.
POWER_SKIP = get("rules.power_stations.never_sources")
POWER_MIN_MW = get("rules.power_stations.min_output_mw")
POWER_MIN_M2 = get("rules.power_stations.min_site_m2")
_MW = {"kw": 0.001, "mw": 1.0, "gw": 1000.0}


def output_mw(text):
    """OSM plant:output:electricity ("140 MW", "49 kW", "yes") in MW, or None."""
    m = re.match(r"\s*([\d.]+)\s*([kMG]W)", text or "", re.IGNORECASE)
    return float(m.group(1)) * _MW[m.group(2).lower()] if m else None


def big_power_station(t, area_m2):
    if t.get("plant:source", "") in POWER_SKIP:
        return False
    mw = output_mw(t.get("plant:output:electricity"))
    return mw >= POWER_MIN_MW if mw is not None else area_m2 >= POWER_MIN_M2


def area_m2(g):
    """Approximate area in m2 of an EPSG:4326 geometry (0 for points and lines)."""
    return g.area * 111_320.0 ** 2 * math.cos(math.radians(g.centroid.y))


def classify(t, area=0.0):
    mm, hist, arch = t.get("man_made"), t.get("historic"), t.get("archaeological_site")
    if mm == "lighthouse":
        return "lighthouse"
    if mm == "windmill" or hist == "windmill":
        return "windmill"
    if (t.get("leisure") == "track" and "horse_racing" in t.get("sport", "")) \
            or t.get("landuse") == "racecourse":
        return "racecourse"
    if mm == "geoglyph":
        return "hill_figure"
    if hist == "hillfort" or (hist == "archaeological_site" and arch in ("hillfort", "fortification")):
        return "hill_fort"
    if t.get("power") == "plant":
        return "power_station" if big_power_station(t, area) else None
    if mm == "mineshaft":
        return "mineshaft"
    # historic=monument (memorials, obelisks) is not classified: no selection rule yet.
    if t.get("highway") == "services":
        return "services"
    if t.get("aeroway") == "runway":
        return "runway"
    if t.get("aeroway") in ("aerodrome", "airstrip"):
        return "aerodrome"
    if t.get("natural") == "cliff":
        return "cliff"
    return None


OLD_RAILWAY = ("abandoned", "disused", "dismantled")  # "razed": nothing left to see


def old_railways(b4326):
    """Lines of dismantled and disused railways meeting the bbox, EPSG:4326."""
    for t, g in _features(b4326):
        if t.get("railway") in OLD_RAILWAY and g.geom_type.endswith("LineString"):
            yield g


def cliffs(b4326):
    """Cliff lines meeting the bbox, EPSG:4326, in OSM direction (drop on the right)."""
    for t, g in _features(b4326):
        if t.get("natural") == "cliff" and g.geom_type.endswith("LineString"):
            yield g


def _features(b4326):
    """(tags, geometry) of every object of the filtered extract in the bbox."""
    pbf = sorted((SRC / "osm").glob("landmarks-*.osm.pbf"))[-1]
    x0, y0, x1, y1 = b4326
    with tempfile.TemporaryDirectory() as tmp:
        cut = f"{tmp}/cut.osm.pbf"
        subprocess.run(["osmium", "extract", "-b", f"{x0},{y0},{x1},{y1}", "-s", "smart",
                        "-o", cut, str(pbf)], check=True, capture_output=True)
        res = subprocess.run(["osmium", "export", "-f", "geojsonseq", "-x",
                              "print_record_separator=false", cut],
                             check=True, capture_output=True, text=True)
    for line in res.stdout.splitlines():
        f = json.loads(line)
        yield f["properties"], shape(f["geometry"])


def extract(b4326):
    """Yield (attrs, geom) in EPSG:4326 for classified objects inside the bbox."""
    x0, y0, x1, y1 = b4326
    seen = []  # a closed way is exported both as a line and as an area
    for t, g in _features(b4326):
        cls = classify(t, area_m2(g))
        if not cls:
            continue
        if cls not in ("runway", "cliff"):
            g = g.representative_point() if g.geom_type != "Point" else g
        if not (x0 <= g.centroid.x <= x1 and y0 <= g.centroid.y <= y1):
            continue
        if cls not in ("runway", "cliff"):
            if any(c == cls and g.distance(p) < SAME_DEG for c, p in seen):
                continue
            seen.append((cls, g))
        yield {"cls": cls, "name": t.get("name", ""), "ref": t.get("ref", ""),
               "surface": t.get("surface", "")}, g
