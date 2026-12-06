"""What depends on where a sheet's edges fall (PLAN 7.5).

The aero build places airspace names and VRP boxes for the whole country. On a sheet,
airspace may show no stretch of named edge, and a box may fall across the frame. Both
are put right here, for the sheet's own frame, and written beside the sheet.
"""
from pyproj import Transformer
from shapely.geometry import Point, box
from shapely.ops import transform, unary_union
from shapely.prepared import prep

from airmap.aero import bands, vrp_place
from airmap.aero.build import _land_near
from airmap.build.gio import read, write
from airmap.dimensions import M_PER_MM
from airmap.labels import run
from airmap.labels.write import report, write_json, write_layers
from airmap.settings import get

# An airspace showing this much of the map, and no run of named edge long enough to
# carry its name, is named inside (organiser, round 5: edges are preferred).
INNER_MIN_MM2 = 600.0
EDGE_RUN_MM = 50.0              # about the length of an airspace name
# Room an inside name takes, so that all of it lies in its own airspace: width of a
# character and of the class box, and the height (at 9.33 pt).
NAME_CHAR_MM, NAME_EXTRA_MM, NAME_HIGH_MM = 1.65, 5.0, 5.0
STACKED_HIGH_MM = 9.0           # on two lines: the name above class and limits
FRAME_CLEAR_MM = 1.5
STEP_MM = 3.0                   # spacing of the places tried
PLACE_CHAR_MM = 1.4             # width of a character of a town or village name

NAME_SCHEMA = {"label": str, "name": str, "cls": str, "limits": str, "stacked": bool}
VRP_SCHEMA = {"name": str, "aerodrome": str, "named": bool, "label": str, "dx": float,
              "top": float, "w": float, "h": float}


def room_for(shape, w, h):
    """The centre of a w by h box (metres) lying wholly in shape, furthest from its
    edges; None when there is no room."""
    x0, y0, x1, y1 = shape.bounds
    ready = prep(shape)
    step = STEP_MM * M_PER_MM
    best = None
    for i in range(int((x1 - x0 - w) // step) + 1):
        for j in range(int((y1 - y0 - h) // step) + 1):
            x, y = x0 + i * step, y0 + j * step
            b = box(x, y, x + w, y + h)
            if ready.contains(b):
                d = shape.boundary.distance(b)
                if best is None or d > best[0]:
                    best = (d, b.centroid)
    return best[1] if best else None


def inner_names(regions, label_lines, label_points, frame, avoid=()):
    """[(attrs, Point)] naming inside the regions that the frame leaves unnamed.
    regions: [(attrs, polygon)] as cas_region; avoid: what a name should not cover
    where there is room elsewhere, as areas tried in turn, the most demanding first;
    all geometry in metres on the sheet."""
    out = []
    inside = frame.buffer(-FRAME_CLEAR_MM * M_PER_MM, join_style="mitre")
    for a, region in regions:
        seen = region.intersection(inside)
        if seen.area < INNER_MIN_MM2 * M_PER_MM ** 2:
            continue
        runs = [part.length for line in label_lines if line.intersects(region)
                for part in bands._lines(line.intersection(region).intersection(inside))]
        if max(runs, default=0) >= EDGE_RUN_MM * M_PER_MM:
            continue
        if any(region.contains(p) and inside.contains(p) for p in label_points):
            continue
        at = _place(a["label"], a["name"], a["cls"], seen, avoid)
        if at is not None:
            out.append(at)
    return out


def _place(key, name, cls, seen, avoid):
    """(attrs, Point) for a name on the ground `seen`, or None: on one line, or else on
    two, which takes less width; clear of `avoid` where there is room."""
    text = {"label": key, "name": bands.short_name(name), "cls": cls,
            "limits": key.split(" ", 1)[1] if " " in key else key}
    one = (NAME_CHAR_MM * (len(text["name"]) + len(text["limits"]) + 1) + NAME_EXTRA_MM,
           NAME_HIGH_MM)
    two = (NAME_CHAR_MM * max(len(text["name"]), len(text["limits"])) + NAME_EXTRA_MM,
           STACKED_HIGH_MM)
    for stacked, (w, h), shape in ((s, size, seen.difference(a_) if a_ else seen)
                                   for a_ in [*avoid, None]
                                   for s, size in enumerate((one, two))):
        places = (room_for(p, w * M_PER_MM, h * M_PER_MM)
                  for p in sorted(bands._polys(shape), key=lambda p: -p.area))
        at = next((p for p in places if p is not None), None)
        if at is not None:
            return {**text, "stacked": bool(stacked)}, at
    return None


# Regions showing at least this much of the map must be named (SAFETY_FIXES 8); smaller
# slivers at the frame may stay unnamed.
MUST_NAME_MM2 = 150.0


def unnamed(regions, placed, frame, floor_mm2=MUST_NAME_MM2):
    """[(attrs, shown part)] of the regions that have no name on the sheet. regions:
    [(attrs, polygon)] as cas_region; placed: [(label, geometry)] the name labels that
    were actually placed (the label text of the airspace they name, and where, in sheet
    metres). A region is named by a placed label of its own text lying in it. Only
    regions showing floor_mm2 or more on the map are counted."""
    inside = frame.buffer(-FRAME_CLEAR_MM * M_PER_MM, join_style="mitre")
    out = []
    for a, region in regions:
        seen = region.intersection(inside)
        if seen.area < floor_mm2 * M_PER_MM ** 2:
            continue
        if not any(label == a["label"] and region.intersects(g) for label, g in placed):
            out.append((a, seen))
    return out


def above_names(rows, frame, avoid=()):
    """[(attrs, Point)]: the airspace stacked directly on a control zone, named inside
    the zone (the zone's own edge names it only as far as its top). rows: [(attrs,
    polygon)] of the `cas` airspace on the sheet, in metres."""
    out = []
    inside = frame.buffer(-FRAME_CLEAR_MM * M_PER_MM, join_style="mitre")
    for z, zone in rows:
        if z["type"] != "CTR" or not z["upper_ft"]:
            continue
        for a in {r["label"]: r for r, _ in rows if r["lower_ft"] == z["upper_ft"]
                  and r["type"] != "CTR"}.values():
            seen = unary_union([g for r, g in rows if r["label"] == a["label"]
                                and r["lower_ft"] == z["upper_ft"]]) \
                .intersection(zone).intersection(inside)
            if seen.area < INNER_MIN_MM2 * M_PER_MM ** 2:
                continue
            at = _place(a["label"], a["name"], (a["classes"] or "").split(",")[0], seen,
                        avoid)
            if at is not None:
                out.append(at)
    return out


def room_of_name(p, name):
    """The ground a place name is likely to take near its point (metres)."""
    w = (PLACE_CHAR_MM * len(name) / 2 + 2.0) * M_PER_MM
    h = 3.0 * M_PER_MM
    return box(p.x - w, p.y - h, p.x + w, p.y + h)


def box_of(p, a):
    """The ground a placed VRP box and its tag cover, for a VRP at p (metres)."""
    return vrp_place.footprint(p, a["dx"], a["top"], a["w"], a["h"])


def fit_vrps(vrps, frame, obstructions, land_near=None):
    """vrps: [(placed attrs, Point)] in EPSG:27700; frame: the room for boxes. Returns
    the VRPs whose marker is on the map, with any box that crossed the frame placed
    again inside it."""
    shown = [(a, p) for a, p in vrps if frame.contains(p)]
    cut = [i for i, (a, p) in enumerate(shown) if not frame.contains(box_of(p, a))]
    if not cut:
        return shown
    others = [box_of(p, a) for i, (a, p) in enumerate(shown) if i not in cut]
    obstructions = {**obstructions, "symbol": obstructions.get("symbol", []) + others}
    again = vrp_place.place([({"name": shown[i][0]["name"],
                               "aerodrome": shown[i][0]["aerodrome"],
                               "named": shown[i][0].get("named", False)}, shown[i][1])
                             for i in cut], obstructions, land_near, within=frame)
    for i, a in zip(cut, again):
        shown[i] = (a, shown[i][1])
    return shown


def build(area, half_h, keep_clear, aero, places, out):
    """Write the layers cas_label_inner, vrp, vrp_leader and keep_clear for a sheet to
    the GeoPackage `out`. half_h: half the height of the map shown, metres; keep_clear:
    polygons on the map (sheet metres) that names and boxes must not go under; places:
    the ground map's GeoPackage, whose place names inside names try to leave clear."""
    to_sheet = Transformer.from_crs("EPSG:4326", area.proj, always_xy=True).transform
    sheet_to_m = Transformer.from_crs(area.proj, "EPSG:27700", always_xy=True).transform
    to_ll = Transformer.from_crs(area.proj, "EPSG:4326", always_xy=True).transform
    m_to_sheet = Transformer.from_crs("EPSG:27700", area.proj, always_xy=True).transform
    bounds = area.bounds(4326, pad=10000)
    frame = box(-area.half_w, -half_h, area.half_w, half_h)

    def on_sheet(layer):
        return [(a, transform(to_sheet, g)) for a, g in read(aero, layer, bounds)]

    raw = {n: read(aero, n, bounds) for n in
           ("airspace", "cas_band", "prd_band", "cas_region", "matz_union", "cas_label_line",
            "site", "aerodrome", "obstacle")}
    first = lambda g: g.geoms[0] if hasattr(g, "geoms") else g
    obstructions = vrp_place.obstructions(
        raw["airspace"], {n: (None, rows) for n, rows in raw.items()},
        [first(g) for n in ("site", "aerodrome") for _, g in raw[n]],
        [(a, first(g)) for a, g in raw["obstacle"]])
    room = frame
    for k in keep_clear:
        room = room.difference(k)
    on = get("labels.placed_by_build")
    rows_ll = list(read(aero, "vrp", bounds))
    old_boxes = []
    if "vrp" not in on:
        vrps = [(a, bands.to_m(first(g))) for a, g in rows_ll]
        vrps = fit_vrps(vrps, transform(sheet_to_m, room.segmentize(5000)), obstructions,
                        _land_near)
        write(out, "vrp", "Point", 4326, [(a, bands.to_ll(p)) for a, p in vrps], VRP_SCHEMA)
        leaders = [({"name": a["name"]}, bands.to_ll(l)) for a, p in vrps
                   if (l := vrp_place.leader(p, a)) is not None]
        write(out, "vrp_leader", "Line", 4326, leaders, {"name": str})
        old_boxes = [transform(m_to_sheet, box_of(p, a)).bounds for a, p in vrps]
        old_boxes = [tuple(v / M_PER_MM for v in b) for b in old_boxes]
    placed = None
    if on:
        # The placer chooses where the names of the kinds in `on` go (docs/LABELS.md 6)
        placed = run.place_page(area, half_h, aero, places, keep_clear, rows_ll,
                                extra_fixed=old_boxes)
        if "vrp" in on:
            write(out, "vrp", "Point", 4326, placed.vrps, VRP_SCHEMA)
            write(out, "vrp_leader", "Line", 4326, placed.leaders, {"name": str})
            vrps = [(a, bands.to_m(g)) for a, g in placed.vrps]
        write_layers(placed.page, placed.labels, out, placed.colours)
        write_json(str(out).replace("_edges.gpkg", "_labels.json"),
                   {**report(placed.labels), "map_mm": [2 * placed.page.half_w, 2 * placed.page.half_h]})
    boxes = [box_of(p, v) for v, p in vrps] + obstructions["symbol"]
    symbols = unary_union([transform(m_to_sheet, g) for g in boxes] + list(keep_clear))
    named = [(a["rank"], room_of_name(transform(m_to_sheet, g).centroid, a["name"]))
             for a, g in read(places, "place", area.bounds(27700, pad=10000))]
    if placed is not None and "town" in on:      # the names where the placer put them
        named = [(l.attrs["rank"], box(*(v * M_PER_MM for v in l.chosen.box)))
                 for l in placed.labels if l.kind in ("city", "town", "village") and l.placed]
        named += [(9, box(*(v * M_PER_MM for v in l.chosen.box)))
                  for l in placed.labels if l.kind == "aerodrome" and l.placed]
    if not named:
        raise RuntimeError(f"no place names read from {places}")
    # Leave clear every name if there is room, otherwise at least the towns.
    avoid = [unary_union([symbols] + [r for rank, r in named if rank <= worst])
             for worst in (9, 2)] + [symbols]
    cas = [(a, g) for a, g in on_sheet("airspace") if a["layer"] == "cas"]
    regions = on_sheet("cas_region")
    if "airspace" in on:        # named by the placer, with the other labels
        names = []
    else:
        names = above_names(cas, frame, avoid) + inner_names(regions,
                            [g for _, g in on_sheet("cas_label_line")],
                            [Point(g.centroid) for _, g in on_sheet("cas_label_point")], frame,
                            avoid)
    write(out, "keep_clear", "Polygon", 4326,
          [({}, transform(to_ll, k.segmentize(5000))) for k in keep_clear], {})
    edges = Edges(out, to_ll, frame, avoid, regions, names)
    edges.unnamed = placed.unnamed if placed is not None and "airspace" in on else None
    edges.label_problems = tier1_problems(placed.labels) if placed is not None else []
    return edges


def tier1_problems(labels):
    """Sheet warnings (docs/LABELS.md step 8) for the tier 1 labels the placer could not keep clear
    of others or could not place. Airspace names are reported by `unnamed`."""
    skip = ("cas_edge", "cas_inner", "cas_stacked")
    out = []
    for lab in labels:
        if lab.tier != 1 or lab.kind in skip:
            continue
        text = lab.text.replace("\n", " ").strip()
        if not lab.placed:
            problem, effect = "its label could not be placed", f"'{text}' is not printed on this sheet"
        elif lab.overlap:
            problem, effect = "its label overlaps another", f"'{text}' may be hard to read"
        else:
            continue
        out.append({"source": "sheet", "item": text or lab.id, "problem": problem,
                    "effect": effect, "bbox": None})
    return out


class Edges:
    """What `build` placed, kept so that names the renderer left out can be added."""

    def __init__(self, out, to_ll, frame, avoid, regions, names):
        self.out, self.to_ll, self.frame = out, to_ll, frame
        self.avoid, self.regions, self.names = avoid, regions, names
        self.label_problems = []
        self.write()

    def write(self):
        write(self.out, "cas_label_inner", "Point", 4326,
              [(a, transform(self.to_ll, p)) for a, p in self.names], NAME_SCHEMA)

    def __len__(self):
        return len(self.names)

    def name_missing(self, missing):
        """Name inside each of `missing` ([(attrs, shown part)], from `unnamed`), where
        there is room. Returns those still without a name."""
        left = []
        for a, seen in missing:
            at = _place(a["label"], a["name"], a["cls"], seen, self.avoid)
            if at is None:
                left.append((a, seen))
            else:
                self.names.append(at)
        self.write()
        return left
