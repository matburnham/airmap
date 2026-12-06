"""Aerodromes (PLAN 6.4): AIXM licensed aerodromes and runways + the aerosite CSV.

AIXM: AirportHeliport (type AD, AH, HP) with ARP and elevation; runway lines from
RunwayCentrelinePoint -> RunwayDirection -> Runway -> AirportHeliport links (the two
farthest centreline points of a runway).

CSV (VFR aerosite database): rows with a SHEET 1-8 flag (blank rows are section
headers). NAV rows that duplicate a military aerodrome within MERGE_M are merged into
it. CSV sites within SAME_SITE_M of an AIXM aerodrome, with a shared name word, are the same site: AIXM gives the
position and runways, the CSV the civil/military flag. Category, in order:
military (CSV MILITARY), heliport (AIXM HP or CSV HELI), licensed (AIXM),
unlicensed (CSV active AD), disused (CSV DISUSED). Conflicts are reported.
"""
import csv
import re
from collections import Counter
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

from pyproj import Geod
from shapely.geometry import LineString, Point

from airmap.aero.aixm import NS, source as aixm_source
from airmap.paths import CACHE

A = "{%s}" % NS["aixm"]
GEOD = Geod(ellps="WGS84")
MERGE_M = 2000.0     # navaid rows to their aerodrome
SAME_SITE_M = 500.0  # AIXM and CSV rows for one aerodrome (ARPs nearly identical)
SHEETS = [f"SHEET {i}" for i in range(1, 9)]


@dataclass
class Aerodrome:
    name: str
    lon: float
    lat: float
    category: str
    icao: str = ""
    elevation_ft: float = None
    sources: list = field(default_factory=list)
    runways: list = field(default_factory=list)   # LineStrings lon/lat (AIXM, else OSM)
    sheets: list = field(default_factory=list)
    remarks: str = ""
    osm_runways: list = field(default_factory=list)
    minor_runways: list = field(default_factory=list)   # further OSM runways, drawn thin
    heli: bool = False        # a helicopter site (CSV HELI), whatever its category


def _dist(a, b):
    return GEOD.inv(a[0], a[1], b[0], b[1])[2]


def _href(el, path):
    e = el.find(path, NS)
    return (e.get("{http://www.w3.org/1999/xlink}href") or "").replace("urn:uuid:", "") \
        if e is not None else ""


def parse_aixm(path=None):
    """{uuid: Aerodrome} with runway lines."""
    ads, runways, dirs, points = {}, {}, {}, []
    for _, el in ET.iterparse(path or aixm_source(), events=("end",)):
        tag = el.tag[len(A):] if el.tag.startswith(A) else None
        if tag not in ("AirportHeliport", "Runway", "RunwayDirection", "RunwayCentrelinePoint"):
            continue
        uuid = el.findtext("{http://www.opengis.net/gml/3.2}identifier", "").strip()
        ts = el.find(f"aixm:timeSlice/aixm:{tag}TimeSlice", NS)
        if tag == "AirportHeliport":
            lat, lon = map(float, ts.find("aixm:ARP//gml:pos", NS).text.split()[:2])
            elev = ts.findtext("aixm:fieldElevation", "", NS)
            ads[uuid] = (Aerodrome(ts.findtext("aixm:name", "", NS).strip(), lon, lat,
                                   ts.findtext("aixm:type", "", NS),
                                   ts.findtext("aixm:locationIndicatorICAO", "", NS) or "",
                                   float(elev) if elev else None, ["aixm"]))
        elif tag == "Runway":
            runways[uuid] = (ts.findtext("aixm:designator", "", NS),
                             ts.findtext("aixm:type", "", NS),
                             _href(ts, "aixm:associatedAirportHeliport"))
        elif tag == "RunwayDirection":
            dirs[uuid] = _href(ts, "aixm:usedRunway")
        else:
            pos = ts.find("aixm:location//gml:pos", NS)
            if pos is not None and pos.text:
                lat, lon = map(float, pos.text.split()[:2])
                points.append((_href(ts, "aixm:onRunway"), (lon, lat)))
        el.clear()
    by_rwy = {}
    for d, p in points:
        by_rwy.setdefault(dirs.get(d), []).append(p)
    for rid, pts in by_rwy.items():
        if rid not in runways or len(pts) < 2:
            continue
        desig, typ, ad = runways[rid]
        if typ not in ("RWY", "") or ad not in ads:
            continue
        a, b = max(((p, q) for i, p in enumerate(pts) for q in pts[i + 1:]),
                   key=lambda pq: _dist(*pq))
        ads[ad].runways.append(LineString([a, b]))
    for a in ads.values():  # AIXM type -> category
        a.category = "heliport" if a.category == "HP" else "licensed"
    return ads


def _dms(s, deg_digits):
    m = re.fullmatch(r"(\d+(?:\.\d+)?)([NSEW])", s.strip())
    if not m:
        return None
    d = m.group(1)
    v = int(d[:deg_digits]) + int(d[deg_digits:deg_digits + 2]) / 60 \
        + float(d[deg_digits + 2:]) / 3600
    return -v if m.group(2) in "SW" else v


def csv_source():
    found = sorted((CACHE / "nats").glob("VFR-Database-*Aerosites*.csv"))
    if not found:
        raise FileNotFoundError("aerosite CSV not fetched (bin/airmap fetch --only nats)")
    return found[-1]


def parse_csv(path=None):
    """[(row dict, Aerodrome)] for sites with a position; the row keeps all columns."""
    out = []
    with open(path or csv_source(), newline="", encoding="utf-8-sig", errors="replace") as fh:
        for r in csv.DictReader(fh):
            if not r.get("Status"):
                continue  # section header
            lat = _dms(r["ARP LAT - WGS84 ddmmss.ss"], 2)
            lon = _dms(r["ARP LONG - WGS84 ddmmss.ss"], 3)
            if lat is None or lon is None:
                continue
            status, typ, cm = r["Status"].strip(), r["Type"].strip(), r["Civ/Mil Traffic"].strip()
            if typ == "NAV":
                cat = "nav"            # navaid at an aerodrome: merged, not drawn
            elif status == "DISUSED":
                cat = "disused"
            elif "MILITARY" in cm:     # includes MILITARY/CIVIL (e.g. Benson)
                cat = "military"
            elif typ == "HELI":
                cat = "heliport"
            else:
                cat = "unlicensed"
            elev = r["ELEV (ft) AMSL"].strip()
            out.append((r, Aerodrome(r["NAME"].strip(), lon, lat, cat,
                                     r["UK Location Indicators - UK AIP GEN 2.4"].strip(),
                                     float(elev) if re.fullmatch(r"-?\d+(\.\d+)?", elev) else None,
                                     ["csv"], [], [s for s in SHEETS if r.get(s, "").strip()],
                                     r.get("REMARKS", "").strip(), heli=typ == "HELI")))
    return out


def combine(aixm_ads=None, csv_rows=None):
    """Merged aerodrome list and a report of decisions and conflicts."""
    aixm_ads = list((aixm_ads or parse_aixm()).values())
    csv_rows = csv_rows if csv_rows is not None else parse_csv()
    report = {"unflagged": [], "nav_merged": [], "nav_unmatched": [], "aixm_matched": [],
              "name_conflicts": []}
    sites = []
    for r, a in csv_rows:
        if not a.sheets:
            # Active military aerodromes are kept even when unflagged (Waddington and
            # Merryfield have MATZs); others follow the sheet flags (6.4).
            if a.category == "military":
                report.setdefault("unflagged_kept", []).append(a.name)
            else:
                report["unflagged"].append(f"{a.name} ({a.category})")
                continue
        sites.append(a)
    navs = [a for a in sites if a.category == "nav"]
    sites = [a for a in sites if a.category != "nav"]
    for n in navs:
        host = [a for a in sites if _dist((a.lon, a.lat), (n.lon, n.lat)) <= MERGE_M]
        if host:
            report["nav_merged"].append(f"{n.name} -> {host[0].name}")
        else:
            report["nav_unmatched"].append(n.name)
    out = []
    used = set()
    for x in aixm_ads:
        near = [a for a in sites if id(a) not in used
                and _dist((a.lon, a.lat), (x.lon, x.lat)) <= MERGE_M]
        # A different name nearby is a separate strip (Elstree / Aldenham Grange).
        for a in near:
            if not _same_name(x.name, a.name) or \
                    _dist((a.lon, a.lat), (x.lon, x.lat)) > SAME_SITE_M:
                report["name_conflicts"].append(f"{x.name} (AIXM) near {a.name} (CSV): kept both")
        near = [a for a in near if _same_name(x.name, a.name)
                and _dist((a.lon, a.lat), (x.lon, x.lat)) <= SAME_SITE_M]
        if near:
            c = min(near, key=lambda a: _dist((a.lon, a.lat), (x.lon, x.lat)))
            used.add(id(c))
            x.sources.append("csv")
            x.sheets = c.sheets
            x.heli = c.heli
            if c.category == "military":
                x.category = "military"
            report["aixm_matched"].append(f"{x.name} = {c.name}")
        out.append(x)
    out += [a for a in sites if id(a) not in used]
    return out, report


def _same_name(a, b):
    w = lambda s: set(re.findall(r"[a-z]{3,}", s.lower())) - {"airport", "aerodrome", "raf",
                                                               "heliport", "airfield"}
    return bool(w(a) & w(b))


# OSM runway patterns (PLAN 6.4) for aerodromes without AIXM runways. The chart shows
# hard runway patterns; a grass strip keeps the minor-aerodrome symbol. A runway with
# no surface tag counts as hard at military, disused and licensed aerodromes (wartime
# and military runways are paved), not at unlicensed strips.
OSM_RUNWAY_M = 2000.0     # runway midpoint to aerodrome reference point
OSM_RUNWAY_MIN_M = 300.0
# An untagged runway shorter than this is not assumed hard (Deptford Down, 650 m, is a
# grass strip the chart shows as a minor aerodrome).
UNTAGGED_HARD_MIN_M = 1000.0
HARD = {"asphalt", "concrete", "paved", "concrete:plates", "concrete:lanes", "tarmac",
        "bitumen", "chipseal", "metal", "paving_stones"}


def osm_runway_lines():
    """[(tags, LineString lon/lat)]: every aeroway=runway in the filtered OSM extract,
    areas reduced to their long axis."""
    import json
    import subprocess
    from shapely.geometry import shape
    from airmap.paths import SRC
    pbf = sorted((SRC / "osm").glob("landmarks-*.osm.pbf"))[-1]
    res = subprocess.run(["osmium", "export", "-f", "geojsonseq", "-x",
                          "print_record_separator=false", str(pbf)],
                         check=True, capture_output=True, text=True)
    out = []
    for line in res.stdout.splitlines():
        f = json.loads(line)
        t = f["properties"]
        if t.get("aeroway") != "runway":
            continue
        g = shape(f["geometry"])
        if g.geom_type in ("Polygon", "MultiPolygon"):
            g = _long_axis(list(g.minimum_rotated_rectangle.exterior.coords)[:4])
        elif g.geom_type == "LineString":
            g = LineString([g.coords[0], g.coords[-1]])
        else:
            continue
        out.append((t, g))
    return out


FIELD_NEAR_M = 500.0   # aerodrome reference point to its OSM field outline
FIELD_MIN_M2 = 0.2e6   # smaller outlines (under about 2 mm square) keep the symbol


def osm_field_areas():
    """Polygons of aeroway=aerodrome/airstrip in the filtered OSM extract (lon/lat)."""
    import json
    import subprocess
    from shapely.geometry import shape
    from airmap.paths import SRC
    pbf = sorted((SRC / "osm").glob("landmarks-*.osm.pbf"))[-1]
    res = subprocess.run(["osmium", "export", "-f", "geojsonseq", "-x",
                          "print_record_separator=false", str(pbf)],
                         check=True, capture_output=True, text=True)
    out = []
    for line in res.stdout.splitlines():
        f = json.loads(line)
        if f["properties"].get("aeroway") in ("aerodrome", "airstrip") \
                and f["geometry"]["type"] in ("Polygon", "MultiPolygon"):
            out.append(shape(f["geometry"]))
    return out


def fields(ads, areas=None):
    """[(aerodrome, polygon)]: the smallest OSM outline containing, or within
    FIELD_NEAR_M of, each active aerodrome (not heliports or disused sites)."""
    from shapely.strtree import STRtree
    areas = osm_field_areas() if areas is None else areas
    tree = STRtree(areas)
    out = []
    for a in ads:
        if a.category not in ("licensed", "unlicensed", "military"):
            continue
        p = Point(a.lon, a.lat)
        near = []
        for i in tree.query(p.buffer(0.02)):
            g = areas[int(i)]
            q = g.boundary.interpolate(g.boundary.project(p))
            d = 0.0 if g.contains(p) else _dist((a.lon, a.lat), (q.x, q.y))
            if d <= FIELD_NEAR_M:
                near.append((d, g.area, int(i)))
        if near:
            g = areas[min(near)[2]]
            if abs(GEOD.geometry_area_perimeter(g)[0]) >= FIELD_MIN_M2:
                out.append((a, g))
    return out


def split_by_field(runway, field):
    """[(on_field, line)]: a runway cut at its aerodrome's field outline (None when
    the aerodrome has none): on the filled field it is drawn white, off it in colour."""
    if field is None:
        return [(False, runway)]
    out = []
    for on, g in ((True, runway.intersection(field)), (False, runway.difference(field))):
        out += [(on, p) for p in getattr(g, "geoms", [g])
                if p.geom_type == "LineString" and not p.is_empty]
    return out


def _long_axis(r):
    """Long axis of a rectangle given as its four corners (lon/lat)."""
    mid = lambda p, q: ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    if _dist(r[0], r[1]) >= _dist(r[1], r[2]):
        return LineString([mid(r[1], r[2]), mid(r[3], r[0])])
    return LineString([mid(r[0], r[1]), mid(r[2], r[3])])


def add_osm_runways(ads, lines=None):
    """Attach hard OSM runways to the nearest aerodrome (not licensed with AIXM runways,
    not a heliport) within OSM_RUNWAY_M. Returns a report."""
    lines = osm_runway_lines() if lines is None else lines
    cands = [a for a in ads if not a.runways and a.category != "heliport"]
    rep = {"attached": Counter(), "grass_or_unknown": 0, "short": 0, "unmatched": 0}
    for t, g in lines:
        if GEOD.geometry_length(g) < OSM_RUNWAY_MIN_M:
            rep["short"] += 1
            continue
        m = g.interpolate(0.5, normalized=True)
        near = [(d, a) for a in cands
                if abs(a.lat - m.y) < 0.03 and abs(a.lon - m.x) < 0.05
                and (d := _dist((a.lon, a.lat), (m.x, m.y))) <= OSM_RUNWAY_M]
        if not near:
            rep["unmatched"] += 1
            continue
        a = min(near, key=lambda da: da[0])[1]
        surface = t.get("surface", "")
        hard = surface in HARD or (not surface and a.category in ("military", "disused",
                                                                  "licensed")
                                   and GEOD.geometry_length(g) >= UNTAGGED_HARD_MIN_M)
        if not hard:
            rep["grass_or_unknown"] += 1
            continue
        a.osm_runways.append(g)
        rep["attached"][a.category] += 1
    for a in cands:
        if a.osm_runways:
            a.runways = a.osm_runways
            a.sources.append("osm")
    rep["attached"] = dict(rep["attached"])
    return rep


SAME_RUNWAY_DEG = 0.0025   # about 200 m: an OSM line this close to a known runway is it


def add_minor_runways(ads, lines):
    """The other runways of an aerodrome that has some (grass, or hard but not in AIXM):
    the chart draws them in the aerodrome's colour, not white (organiser, round 10).
    OSM lines of OSM_RUNWAY_MIN_M or more, within OSM_RUNWAY_M of the nearest aerodrome
    with runways, and not the same as one it has. Returns the number attached."""
    cands = [a for a in ads if a.runways and a.category != "heliport"]
    n = 0
    for _, g in lines:
        if GEOD.geometry_length(g) < OSM_RUNWAY_MIN_M:
            continue
        m = g.interpolate(0.5, normalized=True)
        near = [(d, a) for a in cands
                if abs(a.lat - m.y) < 0.03 and abs(a.lon - m.x) < 0.05
                and (d := _dist((a.lon, a.lat), (m.x, m.y))) <= OSM_RUNWAY_M]
        if not near:
            continue
        a = min(near, key=lambda da: da[0])[1]
        if any(r.hausdorff_distance(g) < SAME_RUNWAY_DEG
               for r in [*a.runways, *a.minor_runways]):
            continue
        a.minor_runways.append(g)
        n += 1
    return n
