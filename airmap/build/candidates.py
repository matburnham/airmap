"""Phase 1 base-map candidates, each producing the same layer schema (PLAN 7, Phase 1).

  A  OS Open Zoomstack (its pre-generalised Regional/National variants)
  B  OS VectorMap District
  C  OS Open Roads + Open Rivers + Open Names, with polygons from A

Common layers (EPSG:27700):
  land, foreshore, water (polygons); river (name, rank); wood; urban;
  road (cls: motorway|primary|a|b|minor, dual, number, name); rail (kind); station;
  etl; place (name, rank 1 city .. 4 hamlet).
Recipes are in generalise.py; the numbers here are the Phase 1 starting values.
"""
from shapely import unary_union
from shapely.geometry import Point, box

from airmap.paths import SRC
from airmap.build import generalise as G
from airmap.build.gio import read

ZS = SRC / "os" / "OpenZoomstack" / "OS_Open_Zoomstack.gpkg"
VMD_DIR = SRC / "os" / "VectorMapDistrict"
ROADS_DIR = SRC / "os" / "OpenRoads"
RIVERS = SRC / "os" / "OpenRivers" / "Data" / "oprvrs_gb.gpkg"
NAMES = SRC / "os" / "OpenNames" / "Data" / "opname_gb.gpkg"

SCHEMA = {
    "land": ("Polygon", {}),
    "foreshore": ("Polygon", {}),
    "water": ("Polygon", {"name": str}),
    "river": ("Line", {"name": str, "rank": int}),
    "wood": ("Polygon", {}),
    "urban": ("Polygon", {}),
    "road": ("Line", {"cls": str, "dual": bool, "number": str, "name": str}),
    "rail": ("Line", {"kind": str}),
    "station": ("Point", {"name": str}),
    "etl": ("Line", {}),
    "place": ("Point", {"name": str, "rank": int}),     # rank 1-3 places, 5 water names
    "junction": ("Point", {"name": str, "rank": int}),  # motorway junction numbers
    "roundabout": ("Point", {"diameter_m": int}),
}

# Recipes (metres). Shared where sources are comparable, so differences show the source.
URBAN = dict(close=120, min_area=0.15e6, min_hole=0.3e6, simplify=25)
WOOD = dict(close=40, min_area=0.08e6, min_hole=0.08e6, simplify=20)
WATER = dict(min_area=0.04e6, min_hole=0.04e6, simplify=15)
ROAD_SIMPLIFY = 15


def polys(gen, **recipe):
    return [({}, p) for p in G.area_recipe([g for _, g in gen], **recipe)]


def roads_from(rows, clip):
    """Group (attrs, geom) road rows by attributes and merge/simplify each group."""
    groups = {}
    for a, g in rows:
        groups.setdefault(tuple(sorted(a.items())), []).append(g)
    out = []
    for key, gs in groups.items():
        for l in G.line_recipe(gs, simplify=ROAD_SIMPLIFY, clip=clip):
            out.append((dict(key), l))
    return out


# ---------------------------------------------------------------- A: Zoomstack

def zs_land(b, clip):
    return {
        "land": polys(read(ZS, "land", b), simplify=10, clip=clip),
        "foreshore": polys(read(ZS, "foreshore", b), min_area=0.02e6, simplify=15, clip=clip),
    }


def zs_polygons(b, clip):
    return {
        "water": polys(read(ZS, "surfacewater", b, "type IN ('National','Regional')"),
                       clip=clip, **WATER),
        "wood": polys(read(ZS, "woodland", b, "type = 'Regional'"), clip=clip, **WOOD),
        "urban": polys(read(ZS, "urban_areas", b), clip=clip, **URBAN),
    }


def candidate_a(b, clip):
    out = zs_land(b, clip) | zs_polygons(b, clip)
    rank = {"National": 1, "Regional": 2}
    out["river"] = [({"name": "", "rank": rank[a["type"]]}, l)
                    for a, g in read(ZS, "waterlines", b, "type IN ('National','Regional')")
                    for l in G.line_recipe([g], simplify=15, clip=clip)]
    cls = {"Motorway": "motorway", "Primary": "primary", "A Road": "a", "B Road": "b",
           "Minor": "minor"}
    rows = []
    for layer, where in [("roads_national", None), ("roads_regional", "type IN ('A Road','B Road')"),
                         ("roads_local", "type = 'Minor'")]:
        for a, g in read(ZS, layer, b, where):
            rows.append(({"cls": cls[a["type"]], "dual": False, "number": a["number"] or "",
                          "name": ""}, g))
    out["road"] = roads_from(rows, clip)
    kind = {"Multi Track": "rail", "Single Track": "rail", "Narrow Gauge": "narrow",
            "Tunnel": "tunnel"}
    out["rail"] = [({"kind": k}, l) for k in set(kind.values())
                   for l in G.line_recipe([g for a, g in read(ZS, "rail", b)
                                           if kind.get(a["type"]) == k], simplify=15, clip=clip)]
    out["station"] = [({"name": a.get("name") or ""}, g) for a, g in read(ZS, "railway_stations", b)]
    out["etl"] = [({}, l) for l in G.line_recipe([g for _, g in read(ZS, "etl", b)],
                                                 simplify=15, clip=clip)]
    prank = {"Capital": 1, "City": 1, "Town": 2, "Village": 3, "Hamlet": 4}
    out["place"] = [({"name": a["name1"], "rank": prank[a["type"]]}, g)
                    for a, g in read(ZS, "names", b,
                                     "type IN ('Capital','City','Town','Village','Hamlet')")]
    return out


# ---------------------------------------------------- C: Roads + Rivers + Names

OR_CLASS = {"Motorway": "motorway", "A Road": "a", "B Road": "b",
            "Classified Unnumbered": "minor"}
DUAL_FORMS = ("Dual Carriageway", "Collapsed Dual Carriageway")


def openroads(b, clip):
    path = next(ROADS_DIR.rglob("*.gpkg"))
    rows = []
    where = "road_classification IN ('Motorway','A Road','B Road','Classified Unnumbered')"
    for a, g in read(path, "road_link", b, where):
        cls = OR_CLASS[a["road_classification"]]
        if cls == "a" and a["primary_route"]:
            cls = "primary"
        rows.append(({"cls": cls, "dual": a["form_of_way"] in DUAL_FORMS,
                      "number": a["road_classification_number"] or "", "name": ""}, g))
    return roads_from(rows, clip)


def openrivers(b, clip, major_km=15, minor_km=4):
    """Rank named watercourses by their length inside the area (+ tidal rivers)."""
    by_name, tidal = {}, set()
    for a, g in read(RIVERS, "watercourse_link", b, "form <> 'lake'"):
        n = a["watercourse_name"]
        if not n:
            continue
        by_name.setdefault(n, []).append(g)
        if a["form"] in ("tidalRiver", "canal"):
            tidal.add(n)
    out = []
    for n, gs in by_name.items():
        km = sum(g.length for g in gs) / 1000
        rank = 1 if km >= major_km else 2 if (km >= minor_km or n in tidal) else None
        if rank is None:
            continue
        out += [({"name": n, "rank": rank}, l)
                for l in G.line_recipe(gs, simplify=15, smooth=1, clip=clip)]
    return out


def opennames(b):
    rank = {"City": 1, "Town": 2, "Village": 3, "Hamlet": 4}
    return [({"name": a["name1"], "rank": rank[a["local_type"]]}, g)
            for a, g in read(NAMES, "named_place", b,
                             "local_type IN ('City','Town','Village','Hamlet')")]


def candidate_c(b, clip):
    out = zs_land(b, clip) | zs_polygons(b, clip)
    a = candidate_a(b, clip)
    out.update({k: a[k] for k in ("rail", "station", "etl")})
    out["road"] = openroads(b, clip)
    out["river"] = openrivers(b, clip)
    out["place"] = opennames(b)
    return out


# ---------------------------------------------------------- B: VectorMap District

def vmd_path():
    return next(VMD_DIR.rglob("*.gpkg"))


URBAN_FROM_BUILDINGS = dict(close=80, min_area=0.15e6, min_hole=0.3e6, simplify=25)


def vmd_urban(b, clip):
    """Urban areas from VMD buildings: buffer out, union, buffer in (PLAN 5.8)."""
    r = URBAN_FROM_BUILDINGS
    blds = [g.buffer(r["close"], quad_segs=2) for _, g in read(vmd_path(), "building", b)]
    u = unary_union(blds).buffer(-r["close"], quad_segs=2) if blds else None
    return [({}, p) for p in G.area_recipe([u] if u is not None else [], min_area=r["min_area"],
                                           min_hole=r["min_hole"], simplify=r["simplify"],
                                           clip=clip)]


def candidate_b(b, clip):
    f = vmd_path()
    out = {}
    sea = unary_union([g for _, g in read(f, "tidal_water", b)])
    out["land"] = [({}, p) for p in G.area_recipe([clip.difference(sea)], simplify=10, clip=clip)]
    out["foreshore"] = polys(read(f, "foreshore", b), min_area=0.02e6, simplify=15, clip=clip)
    out["water"] = polys(read(f, "surface_water_area", b), clip=clip, **WATER)
    out["wood"] = polys(read(f, "woodland", b), clip=clip, **WOOD)
    out["urban"] = vmd_urban(b, clip)
    # Rivers: VMD lines are unnamed; keep lines whose nearby water is wide enough is not
    # possible, so take all and let the length filter thin them.
    out["river"] = [({"name": "", "rank": 3}, l)
                    for l in G.line_recipe([g for _, g in read(f, "surface_water_line", b)],
                                           simplify=15, min_length=400, clip=clip)]
    cls_map = {"Motorway": "motorway", "Primary Road": "primary", "A Road": "a",
               "B Road": "b", "Minor Road": "minor"}
    rows = []
    for a, g in read(f, "road", b):
        base, _, form = a["classification"].partition(", ")
        if base not in cls_map:
            continue
        rows.append(({"cls": cls_map[base], "dual": form == "Collapsed Dual Carriageway",
                      "number": a["road_number"] or "", "name": ""}, g))
    out["road"] = roads_from(rows, clip)
    kind = {"Multi Track": "rail", "Single Track": "rail", "Narrow Gauge": "narrow"}
    out["rail"] = [({"kind": k}, l) for k in set(kind.values())
                   for l in G.line_recipe([g for a, g in read(f, "railway_track", b)
                                           if kind.get(a["classification"]) == k],
                                          simplify=15, clip=clip)]
    out["rail"] += [({"kind": "tunnel"}, l) for l in G.line_recipe(
        [g for _, g in read(f, "railway_tunnel", b)], simplify=15, clip=clip)]
    out["station"] = [({"name": ""}, g) for _, g in read(f, "railway_station", b)]
    out["etl"] = [({}, l) for l in G.line_recipe(
        [g for _, g in read(f, "electricity_transmission_line", b)], simplify=15, clip=clip)]
    prank = {"Extra Large": 1, "Large": 2, "Medium": 3, "Small": 4}
    out["place"] = [({"name": a["distinctive_name"], "rank": prank.get(a["font_height"], 4)}, g)
                    for a, g in read(f, "named_place", b, "classification = 'Populated Place'")]
    return out


# ------------------------------------------- D: hybrid after the first review

GAZ = SRC / "os" / "250kScaleColourRaster" / "ras250_gb" / "gazetteer"
POPULATED = ("City", "Town", "Village", "Hamlet", "Other Settlement", "Suburban Area")


WATER_TYPES = ("Bay", "Estuary", "Sea")


def read_gazetteer(b):
    from shapely.geometry import Point
    x0, y0, x1, y1 = b
    out = []
    for f in GAZ.glob("*.txt"):
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            parts = line.split("*")
            if len(parts) < 4:
                continue
            e, n = float(parts[2]), float(parts[3])
            if x0 <= e <= x1 and y0 <= n <= y1:
                out.append((parts[0], Point(e, n)))
    return out


def gazetteer_places(b, size_pts, match_m=2000, spacing_m=2500, size_radius=500,
                     min_buildings=25):
    """Names printed on the OS 1:250k raster, thinned towards the CAA density.

    The gazetteer keeps the printed case: CAPITALS are towns (rank 2, or 1 for a City
    in Open Names), Title Case are villages (rank 3). Names must match an Open Names
    populated place within match_m. Towns are all kept; villages are taken largest
    first (VMD buildings within size_radius as a size proxy) and kept only if at
    least spacing_m from every name already kept and with min_buildings.
    """
    import numpy as np
    x0, y0, x1, y1 = b
    pad = (x0 - match_m, y0 - match_m, x1 + match_m, y1 + match_m)
    on = {}
    types = ",".join(f"'{t}'" for t in POPULATED)
    for a, g in read(NAMES, "named_place", pad, f"local_type IN ({types})",
                     fields=["name1", "local_type"]):
        on.setdefault(a["name1"].lower(), []).append((a["local_type"], g))
    xy = np.array(size_pts) if size_pts else np.zeros((0, 2))

    def size(pt):
        if not len(xy):
            return 0
        return int((((xy[:, 0] - pt.x) ** 2 + (xy[:, 1] - pt.y) ** 2) < size_radius ** 2).sum())

    towns, villages = [], []
    for name, pt in read_gazetteer(b):
        near = [t for t, g in on.get(name.lower(), []) if g.distance(pt) <= match_m]
        if not near:
            continue
        if name == name.upper() and any(c.isalpha() for c in name):
            towns.append(({"name": name, "rank": 1 if "City" in near else 2}, pt))
        else:
            villages.append((size(pt), name, pt))
    kept = list(towns)
    for n_bld, name, pt in sorted(villages, key=lambda v: -v[0]):
        if n_bld < min_buildings:
            continue
        if any(pt.distance(g) < spacing_m for _, g in kept):
            continue
        kept.append(({"name": name, "rank": 3}, pt))
    return kept


def water_names(b, spacing_m=500):
    """Bays, estuaries, channels and seas from Open Names (rank 5 = water label).

    The 1:250k gazetteer has few water names (43 bays in GB), so Open Names is used,
    thinned so no two water names are closer than spacing_m.
    """
    types = ",".join(f"'{t}'" for t in WATER_TYPES)
    kept = []
    for a, g in read(NAMES, "named_place", b, f"local_type IN ({types})",
                     fields=["name1", "local_type"]):
        if any(g.distance(q) < spacing_m for _, q in kept):
            continue
        kept.append(({"name": a["name1"], "rank": 5}, g))
    return kept


def motorway_junctions(b):
    path = next(ROADS_DIR.rglob("*.gpkg"))
    out = []
    for a, g in read(path, "motorway_junction", b):
        num = (a["junction_number"] or "").rsplit(" J", 1)[-1]
        if num:
            out.append(({"name": num, "rank": 0}, g))
    return out


# Roundabouts (organiser, Phase 3 round 1: telling a junction from a roundabout matters
# in competition flying). Open Roads marks the links; Zoomstack, our road source, does
# not. Only roundabouts on a motorway, A or B road, and not mini ones.
ROUNDABOUT_CLASSES = {"Motorway", "A Road", "B Road"}
ROUNDABOUT_MIN_M = 25.0
ROUNDABOUT_SPACING_M = 350.0   # the symbol's size on the ground: closer ones overlap


def roundabout_points(rows):
    """[(attrs, Point)] from (attrs, LineString) roundabout links in EPSG:27700: touching
    links form one roundabout, placed at the centre of its bounding box."""
    from shapely.ops import unary_union
    if not rows:
        return []
    blobs = unary_union([g.buffer(2.0) for _, g in rows])
    out = []
    for blob in getattr(blobs, "geoms", [blobs]):
        mine = [(a, g) for a, g in rows if g.intersects(blob)]
        if not any(a["road_classification"] in ROUNDABOUT_CLASSES for a, _ in mine):
            continue
        x0, y0, x1, y1 = unary_union([g for _, g in mine]).bounds
        size = max(x1 - x0, y1 - y0)
        if size >= ROUNDABOUT_MIN_M:
            out.append(({"diameter_m": int(round(size))}, Point((x0 + x1) / 2, (y0 + y1) / 2)))
    kept = []
    for a, p in sorted(out, key=lambda r: -r[0]["diameter_m"]):  # largest first
        if all(p.distance(q) >= ROUNDABOUT_SPACING_M for _, q in kept):
            kept.append((a, p))
    return kept


def roundabouts(b):
    path = next(ROADS_DIR.rglob("*.gpkg"))
    return roundabout_points(list(read(path, "road_link", b, "form_of_way = 'Roundabout'",
                                       fields=["road_classification"])))


def candidate_d(b, clip):
    out = candidate_a(b, clip)
    out["urban"] = vmd_urban(b, clip)
    sizes = [(g.centroid.x, g.centroid.y) for _, g in read(vmd_path(), "building", b)]
    out["place"] = gazetteer_places(b, sizes) + water_names(b)
    out["junction"] = motorway_junctions(b)
    out["roundabout"] = roundabouts(b)
    out["etl"] = [(at, g) for at, geom in out["etl"] for g in eastward_runs(geom)]
    return out


def eastward_runs(geom, steep=0.3):
    """Split a line into runs drawn west to east, reversing westward runs, so symbols
    placed along it (pylons) keep their top on the north side of the line. Segments
    within `steep` (|dx| / length) of north-south keep the current run's direction, so
    wiggles in a north-south line do not chop it up."""
    from math import hypot
    from shapely.geometry import LineString
    parts = getattr(geom, "geoms", [geom])
    out = []
    for part in parts:
        pts = list(part.coords)
        run, sign = [pts[0]], None
        for p, q in zip(pts, pts[1:]):
            dx = q[0] - p[0]
            if sign is not None and abs(dx) <= steep * hypot(dx, q[1] - p[1]):
                s = sign
            else:
                s = 1 if dx >= 0 else -1
            if sign is not None and s != sign:
                out.append(LineString(run if sign > 0 else run[::-1]))
                run = [p]
            run.append(q)
            sign = s
        if len(run) > 1:
            out.append(LineString(run if (sign or 1) > 0 else run[::-1]))
    return out
