"""OSM landmarks and runways (PLAN 4.3, 6.1): classify the filtered extract.

Classes are candidates; each is spot-checked against the chart squares and kept or
moved to the out-of-v1 list with its reason.
"""
import json
import subprocess
import tempfile

from shapely.geometry import shape

from airmap.paths import SRC


# Classes drawn in v1 (Phase 1 decision, 2026-12-04; PLAN 6.1). The rest are still
# classified so their counts stay visible, but are not drawn (PLAN 6.2).
V1 = {"lighthouse", "windmill", "hill_figure", "power_station", "runway", "services"}


def classify(t):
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
        # Annotated landmark: thermal and nuclear plants only, not solar/wind/battery.
        src = t.get("plant:source", "")
        if src in ("solar", "wind", "battery", ""):
            return None
        return "power_station"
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
    for t, g in _features(b4326):
        cls = classify(t)
        if not cls:
            continue
        if cls not in ("runway", "cliff"):
            g = g.representative_point() if g.geom_type != "Point" else g
        if not (x0 <= g.centroid.x <= x1 and y0 <= g.centroid.y <= y1):
            continue
        yield {"cls": cls, "name": t.get("name", ""), "ref": t.get("ref", ""),
               "surface": t.get("surface", "")}, g
