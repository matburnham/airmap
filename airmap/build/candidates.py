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

from airmap import dimensions as D
from airmap.paths import SRC
from airmap.build import generalise as G
from airmap.build import waters
from airmap.build.gio import read
from airmap.settings import get

ZS = SRC / "os" / "OpenZoomstack" / "OS_Open_Zoomstack.gpkg"
VMD_DIR = SRC / "os" / "VectorMapDistrict"
RIVERS_DIR = SRC / "os" / "OpenRivers"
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
    "roundabout": ("Point", {"diameter_m": int, "cls": str, "hole": bool}),
    "water_name": ("Point", {"name": str}),
    "water_anchor": ("Point", {"name": str, "kind": str}),   # where a water is, for the label placer
    "river_name": ("Line", {"name": str}),
    "sea_name": ("Line", {"name": str, "spacing": float}),
    "cliff": ("Line", {}),
}

# Recipes (metres). Shared where sources are comparable, so differences show the source.
URBAN = dict(close=120, min_area=0.15e6, min_hole=0.3e6, simplify=25)
WOOD = dict(close=get("rules.woods.join_gap_m"), min_area=get("rules.woods.min_area_m2"),
            min_hole=get("rules.woods.min_hole_m2"), simplify=get("rules.woods.simplify_m"))
WATER = dict(min_area=get("rules.lakes.min_area_m2"), min_hole=get("rules.lakes.min_hole_m2"),
             simplify=get("rules.lakes.simplify_m"))
ROAD_SIMPLIFY = get("rules.roads.simplify_m")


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

# The high-water line follows every saltmarsh creek; drawn 0.12 mm (30 m) wide those
# merge into black blobs (organiser, after the first full sheet: Beaulieu River and
# Newtown). Creeks narrower than two COAST "close" are filled, the line simplified and
# its corners rounded, and water holes too small to read dropped. Islands and rocks all
# stay (the Needles).
COAST = dict(close=get("rules.coast.fill_creeks_m"),
             min_hole=get("rules.coast.min_water_hole_m2"),
             simplify=get("rules.coast.simplify_m"),
             smooth=get("rules.coast.smoothing_passes"))


def coast_land(geoms, clip):
    """Land with its coastline generalised for 1:250,000."""
    return G.area_recipe(geoms, clip=clip, **COAST)


def zs_land(b, clip):
    land = coast_land([g for _, g in read(ZS, "land", b)], clip)
    drawn = unary_union(land)
    # Foreshore is drawn over the land, so keep it out of the filled creeks.
    shore = G.area_recipe([g for _, g in read(ZS, "foreshore", b)],
                          min_area=get("rules.foreshore.min_area_m2"),
                          simplify=get("rules.foreshore.simplify_m"), clip=clip)
    return {
        "land": [({}, p) for p in land],
        "foreshore": [({}, q) for p in shore for q in G.polygons(p.difference(drawn))],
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
    out["rail"] = [({"kind": k}, l) for k in sorted(set(kind.values()))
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


URBAN_FROM_BUILDINGS = dict(close=get("rules.built_up.join_buildings_m"),
                            min_area=get("rules.built_up.min_area_m2"),
                            min_hole=get("rules.built_up.min_hole_m2"),
                            simplify=get("rules.built_up.simplify_m"))


# Villages (organiser, round 3: some were missing, e.g. round Brook): areas down to
# VILLAGE_M2 are kept if they hold VILLAGE_BUILDINGS, which leaves out single farms.
VILLAGE_M2 = get("rules.built_up.village_min_area_m2")
VILLAGE_BUILDINGS = get("rules.built_up.village_min_buildings")
# Villages strung along a road are narrower than the road symbol, which then hides them,
# so areas under TOWN_M2 are widened, as the chart exaggerates them.
VILLAGE_WIDEN_M = get("rules.built_up.village_widen_m")
TOWN_M2 = get("rules.built_up.town_area_m2")


def vmd_urban(b, clip, villages=False):
    """Urban areas from VMD buildings: buffer out, union, buffer in (PLAN 5.8)."""
    from shapely.strtree import STRtree
    r = URBAN_FROM_BUILDINGS
    raw = [g for _, g in read(vmd_path(), "building", b)]
    blds = [g.buffer(r["close"], quad_segs=2) for g in raw]
    u = unary_union(blds).buffer(-r["close"], quad_segs=2) if blds else None
    parts = G.area_recipe([u] if u is not None else [],
                          min_area=VILLAGE_M2 if villages else r["min_area"],
                          min_hole=r["min_hole"], simplify=r["simplify"], clip=clip)
    if villages and parts:
        centres = [g.centroid for g in raw]
        tree = STRtree(centres)
        parts = [p for p in parts if p.area >= r["min_area"]
                 or len(tree.query(p, predicate="contains")) >= VILLAGE_BUILDINGS]
        grown = unary_union([p if p.area >= TOWN_M2 else
                             p.buffer(VILLAGE_WIDEN_M, join_style="mitre", mitre_limit=2.0)
                             for p in parts])
        parts = [q for p in G.polygons(grown) for q in G.polygons(p.intersection(clip))]
    return [({}, p) for p in parts]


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
    out["rail"] = [({"kind": k}, l) for k in sorted(set(kind.values()))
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


def gazetteer_places(b, size_pts, match_m=2000,
                     spacing_m=get("rules.places.village_spacing_m"),
                     size_radius=get("rules.places.building_radius_m"),
                     min_buildings=get("rules.places.village_min_buildings")):
    """Names printed on the OS 1:250k raster, thinned towards the CAA density.

    The gazetteer keeps the printed case: CAPITALS are towns (rank 2, or 1 for a City
    in Open Names), Title Case are villages (rank 3). Names must match an Open Names
    populated place within match_m. Towns are all kept. Villages are taken in order:
    those Open Names calls a Village before hamlets and suburban areas (so that
    Brighstone beats Moortown beside it), then largest first (VMD buildings within
    size_radius as a size proxy). One is kept only if it has min_buildings and is at
    least spacing_m from every name already kept.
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
            villages.append((("Village" in near, size(pt)), name, pt))
    kept = list(towns)
    for (_, n_bld), name, pt in sorted(villages, key=lambda v: v[0], reverse=True):
        if n_bld < min_buildings:
            continue
        if any(pt.distance(g) < spacing_m for _, g in kept):
            continue
        kept.append(({"name": name, "rank": 3}, pt))
    return kept


def water_names(b, spacing_m=get("rules.bay_names.spacing_m")):
    """Bays, estuaries and seas from Open Names (rank 5 = water label). Large waters are
    lettered along the water instead (airmap.build.waters).

    The 1:250k gazetteer has few water names (43 bays in GB), so Open Names is used,
    thinned so no two water names are closer than spacing_m.
    """
    types = ",".join(f"'{t}'" for t in WATER_TYPES)
    kept = []
    for a, g in read(NAMES, "named_place", b, f"local_type IN ({types})"):
        if waters.extent_m(a) >= waters.LARGE_M or any(g.distance(q) < spacing_m for _, q in kept):
            continue
        kept.append(({"name": waters.english(a), "rank": 5}, g))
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
ROUNDABOUT_MIN_M = get("rules.roundabouts.min_diameter_m")
ROUNDABOUT_SPACING_M = get("rules.roundabouts.spacing_m")


ROAD_RANK = {"Motorway": 0, "A Road": 1, "B Road": 2}   # others rank 3 (minor)


def roundabout_points(rows, joins=()):
    """[(attrs, Point)] from (attrs, LineString) roundabout links in EPSG:27700: touching
    links form one roundabout, placed at the centre of its bounding box. joins: the other
    road links near, (classification, LineString); a roundabout that a lesser road joins
    has a hole in its centre (organiser, round 11: as on the OS maps)."""
    from shapely.strtree import STRtree
    tree = STRtree([g for _, g in joins]) if joins else None
    from shapely.ops import unary_union
    if not rows:
        return []
    blobs = unary_union([g.buffer(2.0) for _, g in rows])
    out = []
    for blob in getattr(blobs, "geoms", [blobs]):
        mine = [(a, g) for a, g in rows if g.intersects(blob)]
        got = {a["road_classification"] for a, _ in mine}
        if not got & ROUNDABOUT_CLASSES:
            continue
        # The most important road through it gives the colour.
        if "Motorway" in got:
            cls = "motorway"
        elif any(a["road_classification"] == "A Road" and a.get("primary_route") for a, _ in mine):
            cls = "primary"
        else:
            cls = "a" if "A Road" in got else "b"
        x0, y0, x1, y1 = unary_union([g for _, g in mine]).bounds
        size = max(x1 - x0, y1 - y0)
        if size >= ROUNDABOUT_MIN_M:
            top = min(ROAD_RANK.get(c, 3) for c in got)
            hole = tree is not None and any(
                ROAD_RANK.get(joins[int(i)][0], 3) > top
                for i in tree.query(blob.buffer(5.0), predicate="intersects"))
            out.append(({"diameter_m": int(round(size)), "cls": cls, "hole": hole},
                        Point((x0 + x1) / 2, (y0 + y1) / 2)))
    kept = []
    for a, p in sorted(out, key=lambda r: -r[0]["diameter_m"]):  # largest first
        if all(p.distance(q) >= ROUNDABOUT_SPACING_M for _, q in kept):
            kept.append((a, p))
    return kept


def roundabouts(b):
    path = next(ROADS_DIR.rglob("*.gpkg"))
    rows = list(read(path, "road_link", b, "form_of_way = 'Roundabout'",
                     fields=["road_classification", "primary_route"]))
    joins = [(a["road_classification"], g) for a, g in
             read(path, "road_link", b, "form_of_way <> 'Roundabout'",
                  fields=["road_classification"])]
    return roundabout_points(rows, joins)


# Bay and sea names are to be read over the water (organiser, round 2), beside the
# water they name and in the right order along the coast (round 3: Compton Bay had
# pushed Freshwater Bay below it). Names are wrapped, which makes narrow boxes that fit
# nearer their own bay. Box estimates for 6 pt italic at 1:250,000.
NAME_WRAP = D.WATER_NAME_WRAP
NAME_CHAR_M, NAME_LINE_M = D.WATER_CHAR_MM * D.M_PER_MM, D.WATER_LINE_MM * D.M_PER_MM
NAME_REACH_M = get("rules.bay_names.reach_m")
NAME_STEP_M = 200.0
NAME_DRY_FRACTION = get("rules.bay_names.dry_share_tried")  # of a box on land


def wrap_name(name):
    import textwrap
    return "\n".join(textwrap.wrap(name, NAME_WRAP, break_long_words=False,
                                   break_on_hyphens=False))


NAME_OVERLAND_M = get("rules.bay_names.max_overland_m")


def place_over_water(rows, land, occupied=(), avoid=()):
    """rows: [(attrs, Point)]; land: shapely geometry (EPSG:27700). Each name goes to
    the nearest spot where its box is off the land, clear of other names, and nearer to
    its own position than to any other water name's, so that it cannot be read as
    naming the neighbouring bay. The names with fewest such spots are placed first.
    If a name's spots are all taken, one neighbour is moved to another of its own spots
    to make room. A name is also not moved across a headland from its bay. occupied boxes are never
    overlapped; avoid areas (airspace label strips) only if there is no other spot. A
    name with no spot within reach is dropped. Returns rows with
    wrapped names."""
    from math import cos, hypot, pi, sin
    from shapely.geometry import LineString
    from shapely.prepared import prep
    wet_test = prep(land)
    shun = unary_union(list(avoid)) if avoid else None
    spots = []
    for i, (a, p) in enumerate(rows):
        label = wrap_name(a["name"])
        lines = label.split("\n")
        hw = max(map(len, lines)) * NAME_CHAR_M / 2
        hh = len(lines) * NAME_LINE_M / 2
        ring = [(p.x, p.y)]
        r = NAME_STEP_M
        while r <= NAME_REACH_M:
            ring += [(p.x + r * cos(k * pi / 12), p.y + r * sin(k * pi / 12)) for k in range(24)]
            r += NAME_STEP_M
        found = []
        for x, y in ring:
            d = hypot(x - p.x, y - p.y)
            if any(hypot(x - q.x, y - q.y) < d for j, (_, q) in enumerate(rows) if j != i):
                continue
            if d and LineString([(p.x, p.y), (x, y)]).intersection(land).length > NAME_OVERLAND_M:
                continue
            here = box(x - hw, y - hh, x + hw, y + hh)
            dry = here.intersection(land).area / here.area if wet_test.intersects(here) else 0.0
            if dry <= max(NAME_DRY_FRACTION):
                tier = next(n for n, f in enumerate(NAME_DRY_FRACTION) if dry <= f)
                if shun is not None and here.intersects(shun):
                    tier += len(NAME_DRY_FRACTION)
                found.append((tier, d, x, y, here))
        spots.append((label, sorted(found, key=lambda s: s[:2])))
    occupied, chosen = list(occupied), {}

    def clashes(here, skip=()):
        if any(here.intersects(t) for t in occupied):
            return None                       # fixed obstruction: cannot be moved
        return [j for j, s in chosen.items() if j not in skip and here.intersects(s[4])]

    order = sorted(range(len(rows)), key=lambda i: (len(spots[i][1]), rows[i][1].x))
    for i in order:
        spot = next((s for s in spots[i][1] if clashes(s[4]) == []), None)
        if spot is not None:
            chosen[i] = spot
    for i in order:
        if i in chosen:
            continue
        for s in spots[i][1]:
            hit = clashes(s[4])
            if hit is None or len(hit) != 1:
                continue
            j = hit[0]
            moved = next((t for t in spots[j][1] if clashes(t[4], skip=(j,)) == []
                          and not t[4].intersects(s[4])), None)
            if moved is not None:
                chosen[i], chosen[j] = s, moved
                break
    return [({**rows[i][0], "name": spots[i][0]}, Point(chosen[i][2], chosen[i][3]))
            for i in sorted(chosen)]


LAKE_MIN_M2 = get("rules.lakes.name_min_area_m2")
RIVER_MIN_M = get("rules.river_names.min_length_m")


def lake_names(b, water):
    """Open Names 'Inland Water' names lying on (or beside) a lake of LAKE_MIN_M2."""
    big = [g for _, g in water if g.area >= LAKE_MIN_M2]
    found = {}
    for a, g in read(NAMES, "named_place", b, "local_type = 'Inland Water'",
                     fields=["name1"]):
        for i, lake in enumerate(big):
            if lake.distance(g) < 100 and i not in found:
                found[i] = ({"name": a["name1"]}, lake.representative_point())
    return list(found.values())


def river_names(b, clip):
    """Open Rivers lines by name, merged; only rivers with RIVER_MIN_M in the area."""
    from shapely.ops import linemerge, unary_union
    path = next(RIVERS_DIR.rglob("*.gpkg"))
    by = {}
    for a, g in read(path, "watercourse_link", b, "watercourse_name IS NOT NULL",
                     fields=["watercourse_name"]):
        by.setdefault(a["watercourse_name"], []).append(g)
    out = []
    for name, gs in by.items():
        u = unary_union(gs).intersection(clip)
        if u.length < RIVER_MIN_M:
            continue
        merged = linemerge(u) if u.geom_type == "MultiLineString" else u
        for part in getattr(merged, "geoms", [merged]):
            if part.length >= 3000:
                out.append(({"name": name}, part.simplify(120)))
    return out


def obstacle_boxes():
    """Ground covered by each obstacle symbol and its figures, in EPSG:27700."""
    from pyproj import Transformer
    from airmap.aero import vrp_place as V
    from airmap.paths import BUILD
    t = Transformer.from_crs("EPSG:4326", "EPSG:27700", always_xy=True)
    out = []
    for a, g in read(BUILD / "aero" / "aero.gpkg", "obstacle"):
        p = g.geoms[0] if hasattr(g, "geoms") else g
        out.append(V.obstacle_footprint(Point(*t.transform(p.x, p.y)), a["cls"]))
    return out


# Half the side of the ground a landmark symbol covers.
LANDMARK_HALF_M = D.LANDMARK_MM / 2 * D.M_PER_MM


def landmark_boxes(path):
    """Ground covered by the landmark symbols of an area (its landmarks.gpkg), in
    EPSG:27700; bay names keep off them or the renderer drops the name."""
    from pyproj import Transformer
    if not path or not path.exists():
        return []
    t = Transformer.from_crs("EPSG:4326", "EPSG:27700", always_xy=True)
    out = []
    for _, g in read(path, "point"):
        p = g.geoms[0] if hasattr(g, "geoms") else g
        x, y = t.transform(p.x, p.y)
        out.append(box(x - LANDMARK_HALF_M, y - LANDMARK_HALF_M,
                       x + LANDMARK_HALF_M, y + LANDMARK_HALF_M))
    return out


def vrp_boxes():
    """Ground covered by each VRP's marker and name box, in EPSG:27700, from the
    aeronautical build."""
    from pyproj import Transformer
    from airmap.aero import vrp_place as V
    from airmap.paths import BUILD
    path = BUILD / "aero" / "aero.gpkg"
    if not path.exists():
        raise FileNotFoundError(f"{path}: run aero-build before compare-build")
    t = Transformer.from_crs("EPSG:4326", "EPSG:27700", always_xy=True)
    out = []
    for a, g in read(path, "vrp"):
        p = g.geoms[0] if hasattr(g, "geoms") else g
        p = Point(*t.transform(p.x, p.y))
        out.append(V.footprint(p, a["dx"], a["top"], a["w"], a["h"]))
        out.append(p.buffer(D.VRP_MARKER_MM / 2 * D.M_PER_MM))
    return out


# Named private and local roads (organiser, round 3: roads north of Shalfleet on the
# chart were missing: Hamstead Drive, Cranmore Avenue). Zoomstack's Minor roads leave
# them out. Taking every such link would add farm tracks and every street, so only
# named roads with a connected length of NAMED_ROAD_MIN_M outside towns (built-up areas
# of TOWN_M2 or more; the streets of villages are the roads wanted). Restricted roads
# are private estate roads rather than streets, so theirs count inside towns too: docks
# and works are mapped as built-up, and their roads are on the chart (Portishead,
# organiser, round 5).
PRIVATE_ROAD = "Restricted Local Access Road"
NAMED_ROAD_FUNCTIONS = ("Restricted Local Access Road", "Local Road", "Local Access Road")
NAMED_ROAD_MIN_M = get("rules.roads.named_road_min_m")


def long_named(rows, urban, min_m=NAMED_ROAD_MIN_M):
    """rows: [(name, LineString)] in EPSG:27700. Returns the parts outside the urban
    geometry of those connected same-named runs at least min_m long there."""
    by = {}
    for name, g in rows:
        by.setdefault(name, []).extend(G.lines(g))
    out = []
    for name in sorted(by):
        rest = unary_union(by[name])
        if urban is not None:
            rest = rest.difference(urban)
        parts = G.lines(rest)
        if not parts:
            continue
        blobs = unary_union([p.buffer(5.0) for p in parts])
        for blob in getattr(blobs, "geoms", [blobs]):
            mine = [p for p in parts if p.intersects(blob)]
            if sum(p.length for p in mine) >= min_m:
                out += mine
    return out


def named_roads(b, clip, urban):
    path = next(ROADS_DIR.rglob("*.gpkg"))
    funcs = ",".join(f"'{f}'" for f in NAMED_ROAD_FUNCTIONS)
    rows = [(a["name_1"], a["road_function"], g) for a, g in
            read(path, "road_link", b, f"road_function IN ({funcs}) AND name_1 IS NOT NULL",
                 fields=["name_1", "road_function"])]
    kept = long_named([(n, g) for n, f, g in rows if f == PRIVATE_ROAD], None)
    kept += long_named([(n, g) for n, f, g in rows if f != PRIVATE_ROAD],
                       unary_union(urban) if urban else None)
    return [({"cls": "minor", "dual": False, "number": "", "name": ""}, l)
            for l in G.line_recipe(kept, simplify=ROAD_SIMPLIFY, clip=clip)]


# Dismantled railways (organiser, round 3: key features for pilots), from OSM: OS
# products do not hold them. "razed" (no trace left) is not taken. Gaps up to
# OLD_RAIL_GAP_M between pieces count as one line; lines shorter than OLD_RAIL_MIN_M
# in all are dropped as sidings and fragments.
OLD_RAIL_GAP_M = get("rules.disused_railways.gap_m")
OLD_RAIL_MIN_M = get("rules.disused_railways.min_extent_m")


def long_runs(geoms, gap=OLD_RAIL_GAP_M, min_m=OLD_RAIL_MIN_M):
    """Merged lines belonging to groups (pieces within gap of each other) whose
    extent reaches min_m."""
    from math import hypot
    parts = [p for g in geoms for p in G.lines(g)]
    if not parts:
        return []
    blobs = unary_union([p.buffer(gap / 2, quad_segs=2) for p in parts])
    out = []
    for blob in getattr(blobs, "geoms", [blobs]):
        mine = [p for p in parts if p.intersects(blob)]
        x0, y0, x1, y1 = unary_union(mine).bounds
        if hypot(x1 - x0, y1 - y0) >= min_m:
            out += mine
    return out


def _osm(b, reader):
    """Geometries from an OSM reader (taking an EPSG:4326 bbox) for b, in EPSG:27700."""
    from pyproj import Transformer
    from shapely.ops import transform
    to_ll = Transformer.from_crs("EPSG:27700", "EPSG:4326", always_xy=True)
    to_m = Transformer.from_crs("EPSG:4326", "EPSG:27700", always_xy=True)
    xs, ys = to_ll.transform([b[0], b[2], b[0], b[2]], [b[1], b[1], b[3], b[3]])
    return [transform(to_m.transform, g)
            for g in reader((min(xs), min(ys), max(xs), max(ys)))]


def disused_rail(b, clip):
    from airmap.build import landmarks
    return [({"kind": "disused"}, l) for l in
            G.line_recipe(long_runs(_osm(b, landmarks.old_railways)), simplify=15, clip=clip)]


# Coastal cliffs (organiser, round 5). OSM maps cliffs, plentiful and patchy, inland
# too; those drawn run along the coast for a length that shows at 1:250,000.
CLIFF_COAST_M = get("rules.cliffs.coast_reach_m")
CLIFF_MIN_M = get("rules.cliffs.min_length_m")
CLIFF_GAP_M = get("rules.cliffs.gap_m")
CLIFF_SIMPLIFY = get("rules.cliffs.simplify_m")


def coastal_cliffs(cliffs, land, clip, reach=CLIFF_COAST_M, min_m=CLIFF_MIN_M):
    """Parts of cliff lines within reach of the coast, where pieces no more than
    CLIFF_GAP_M apart add up to min_m or more. Each part keeps its direction: the
    foot of the cliff is on its right."""
    coast = land.boundary.difference(clip.exterior.buffer(50.0))
    if coast.is_empty:
        return []
    near = coast.buffer(reach, quad_segs=4)
    parts = [p for c in cliffs for p in G.lines(c.intersection(near).intersection(clip))]
    if not parts:
        return []
    blobs = unary_union([p.buffer(CLIFF_GAP_M / 2, quad_segs=2) for p in parts])
    out = []
    for blob in getattr(blobs, "geoms", [blobs]):
        mine = [p for p in parts if p.intersects(blob)]
        if sum(p.length for p in mine) >= min_m:
            out += [p.simplify(CLIFF_SIMPLIFY) for p in mine]
    return out


# A large water's extent can reach far into the sheet from a name point outside it.
LARGE_WATER_REACH_M = 60000.0


def sea_names(b, land, clip):
    """Large waters (round 3: THE SOLENT, spread out), from Open Names extents."""
    wide = (b[0] - LARGE_WATER_REACH_M, b[1] - LARGE_WATER_REACH_M,
            b[2] + LARGE_WATER_REACH_M, b[3] + LARGE_WATER_REACH_M)
    types = ",".join(f"'{t}'" for t in waters.TYPES)
    rows = list(read(NAMES, "named_place", wide, f"local_type IN ({types})"))
    return waters.large(rows, clip.difference(land), clip)


# Bay names keep out of the strip in which airspace labels run, or the renderer
# drops them.
CAS_STRIP_M = D.CAS_STRIP_MM * D.M_PER_MM


def cas_label_strips(b):
    """The strips where controlled airspace labels run, in EPSG:27700."""
    from pyproj import Transformer
    from shapely.ops import transform
    from airmap.paths import BUILD
    to_ll = Transformer.from_crs("EPSG:27700", "EPSG:4326", always_xy=True)
    to_m = Transformer.from_crs("EPSG:4326", "EPSG:27700", always_xy=True)
    xs, ys = to_ll.transform([b[0], b[2], b[0], b[2]], [b[1], b[1], b[3], b[3]])
    return [transform(to_m.transform, g).buffer(CAS_STRIP_M, quad_segs=2) for _, g in
            read(BUILD / "aero" / "aero.gpkg", "cas_label_line",
                 (min(xs), min(ys), max(xs), max(ys)))]


DUAL_NEAR_M = 30.0   # a Zoomstack road this near an Open Roads dual carriageway is one


def mark_dual(rows, b):
    """Zoomstack roads carry no carriageway form; Open Roads does. Split each road at
    the dual carriageways of Open Roads and mark the parts on them `dual`."""
    path = next(ROADS_DIR.rglob("*.gpkg"))
    dual = [g for a, g in read(path, "road_link", b,
                               "form_of_way IN ('Collapsed Dual Carriageway')",
                               fields=["form_of_way"])]
    if not dual:
        return rows
    near = unary_union([g.buffer(DUAL_NEAR_M, quad_segs=2) for g in dual])
    out = []
    for a, g in rows:
        if a["cls"] == "minor":
            out.append((a, g))
            continue
        for is_dual, part in ((True, g.intersection(near)), (False, g.difference(near))):
            out += [({**a, "dual": is_dual}, p) for p in G.lines(part)]
    return out


def candidate_d(b, clip, landmarks=None):
    out = candidate_a(b, clip)
    out["road"] = mark_dual(out["road"], b)
    out["urban"] = vmd_urban(b, clip, villages=True)
    towns = [g for _, g in out["urban"] if g.area >= TOWN_M2]   # village roads stay
    out["road"] += named_roads(b, clip, towns)
    out["rail"] += disused_rail(b, clip)
    sizes = [(g.centroid.x, g.centroid.y) for _, g in read(vmd_path(), "building", b)]
    out["place"] = gazetteer_places(b, sizes)
    from shapely.ops import unary_union
    land = unary_union([g for _, g in out["land"]])
    out["sea_name"], long_names = sea_names(b, land, clip)
    bays = [({"name": a["name"]}, g.centroid) for a, g in water_names(b)] + long_names
    seas = [g.buffer(NAME_LINE_M) for _, g in out["sea_name"]]
    from airmap.build import landmarks as osm
    out["cliff"] = [({}, l) for l in coastal_cliffs(_osm(b, osm.cliffs), land, clip)]
    lakes = lake_names(b, out["water"])
    out["water_name"] = (place_over_water(bays, land,
                                          vrp_boxes() + obstacle_boxes() + seas
                                          + landmark_boxes(landmarks),
                                          cas_label_strips(b))
                         + lakes)
    # Where each water is, unplaced: the label placer (airmap/labels) chooses its own spot
    out["water_anchor"] = ([({"name": a["name"], "kind": "bay"}, g) for a, g in bays]
                           + [({"name": a["name"], "kind": "lake"}, g) for a, g in lakes])
    out["river_name"] = river_names(b, clip)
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
