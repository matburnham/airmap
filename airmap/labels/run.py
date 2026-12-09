"""Run the placer for a page (docs/LABELS.md 4.1)."""
from pathlib import Path

from shapely.geometry import Point, box as sbox

from airmap.dimensions import M_PER_MM, VRP_MARKER_MM
from airmap.labels import graticule, kinds, solve
from airmap.labels.page import Page, flat
from airmap.labels.scene import Scene
from airmap.settings import get


# Every kind of label the placer places; `on` of place_page may name fewer, for tests
KINDS = ("vrp", "town", "aerodrome", "airspace", "site", "obstacle", "landmark", "water", "spot")


def keep_clear_boxes(keep_clear_m):
    """Bounding boxes in mm of polygons given in sheet metres."""
    return [tuple(v / M_PER_MM for v in k.bounds) for k in keep_clear_m]


def _what(boxes, what):
    return [(b, what) for b in boxes]


def place_vrps(area, half_h_m, aero, ground, keep_clear_m, rows_ll):
    """Place the name box of each VRP on a sheet. rows_ll: [(attrs, geometry EPSG:4326)] from
    the aero build's `vrp` layer. Returns ([(attrs of the placed box, Point EPSG:4326)],
    [(attrs, leader LineString EPSG:4326)], [Label])."""
    page = Page(area, half_h_m)
    scene = Scene(page, aero, ground)
    pts = [(a, page.to_mm(flat(g)[0])) for a, g in rows_ll]
    labels = kinds.vrp_labels(page, pts)
    r = VRP_MARKER_MM / 2
    markers = [((p.x - r, p.y - r, p.x + r, p.y + r), f"the VRP marker of {a['name']}")
               for a, p in pts]
    fixed = scene.named_boxes() + markers + _what(keep_clear_boxes(keep_clear_m),
                                                  "the sheet's keep-clear area")
    solve.price(labels, fixed, scene.map, scene.weights(), page.inside)
    solve.solve(labels)
    placed, leaders = [], []
    by = {l.id: l for l in labels}
    for i, (a, p) in enumerate(pts):
        lab = by.get(f"vrp{i}")
        if lab is None or not lab.placed:
            continue
        row, lead = kinds.vrp_rows(lab)
        placed.append((row, page.to_ll(Point(p.x, p.y))))
        if lead is not None:
            leaders.append(({"name": a["name"]}, page.to_ll(lead)))
    return placed, leaders, labels


class Placed:
    """Everything the placer decided for a sheet."""

    def __init__(self, page, labels, vrps, leaders, colours):
        self.page, self.labels, self.vrps, self.leaders, self.colours = page, labels, vrps, leaders, colours

    def boxes(self, kinds=("town", "city", "village", "aerodrome")):
        """Boxes of the placed labels of these kinds, in page mm."""
        return [l.chosen.box for l in self.labels if l.placed and l.kind in kinds]


def place_page(area, half_h_m, aero, ground, keep_clear_m, vrp_rows_ll, on=None, extra_fixed=(),
               graticule_figures=True, owns=None):
    """Place every kind of label named in settings `labels.placed_by_build` (or `on`) on a
    sheet, in one solve (all of KINDS, or `on`). The VRP rows are those of the aero build's `vrp` layer. owns: a function
    of a feature's point on the page (mm) saying whether this page places its label (a block of a
    larger area places only the features in its own part; the rest are in `extra_fixed`)."""
    from airmap.aero.vrp_place import wrap
    on = list(KINDS if on is None else on)
    page = Page(area, half_h_m)
    scene = Scene(page, aero, ground)
    labels, colours, vrps, leaders = [], {}, [], []
    pts = [(a, page.to_mm(flat(g)[0])) for a, g in vrp_rows_ll]
    r = VRP_MARKER_MM / 2
    fixed = scene.named_boxes() + _what(keep_clear_boxes(keep_clear_m), "the sheet's keep-clear area")
    fixed += _what(extra_fixed, "a label of the next block")
    fixed += [((p.x - r, p.y - r, p.x + r, p.y + r), f"the VRP marker of {a['name']}")
              for a, p in pts]
    if graticule_figures:
        fixed += _what(graticule.boxes(page), "a graticule figure")      # printed by the layout after the map
    if "vrp" in on:
        labels += kinds.vrp_labels(page, pts)
    if "town" in on:
        rows = [(a, flat(g)[0]) for a, g in page.rows(ground, "place", 27700)]
        labels += kinds.place_labels(page, rows)
    if "aerodrome" in on:
        rows = [(a, flat(g)[0]) for a, g in page.rows(aero, "aerodrome", 4326)]
        labels += kinds.aerodrome_labels(page, rows)
    if "site" in on:
        rows = [(a, flat(g)[0]) for a, g in page.rows(aero, "site", 4326)]
        labels += kinds.site_labels(page, rows)
    if "obstacle" in on:
        rows = [(a, flat(g)[0]) for a, g in page.rows(aero, "obstacle", 4326)]
        labels += kinds.obstacle_labels(page, rows)
    if "water" in on:
        try:
            anchors = page.rows(ground, "water_anchor", 27700)
        except KeyError as e:
            raise RuntimeError(f"{ground} was built before the water names were kept for the placer: "
                               "rebuild the ground map (airmap sheet, or compare-build)") from e
        rows = [(a, flat(g)[0]) for a, g in anchors]
        labels += kinds.water_labels(page, scene, rows)
        rows = [(a, ln) for a, g in page.rows(ground, "sea_name", 27700) for ln in flat(g)]
        labels += kinds.sea_labels(page, rows)
    missing = []     # sheet problems: what the sheet cannot print for want of a built layer
    if "spot" in on:
        t = Path(ground).parent / "terrain.gpkg"
        if t.exists():
            rows = [(a, flat(g)[0]) for a, g in page.rows(t, "spot", 27700)]
            labels += kinds.spot_labels(page, rows)
        else:
            missing.append(_missing("spot heights", "no terrain built"))
    if "landmark" in on:
        lm = Path(ground).parent / "landmarks.gpkg"
        if lm.exists():
            rows = [(a, flat(g)[0]) for a, g in page.rows(lm, "point", 4326)]
            labels += kinds.landmark_labels(page, rows)
        else:
            missing.append(_missing("landmark names", "no landmarks built"))
    keep = (lambda ls: ls) if owns is None else (lambda ls: [l for l in ls if owns(l.anchor)])
    labels = keep(labels)
    unnamed = []
    if "airspace" in on:
        labels, unnamed = _airspace(page, scene, aero, labels, fixed, keep)
    else:
        solve.price(labels, fixed, scene.map, scene.weights(), page.inside)
        solve.solve(labels)
    from airmap.labels import formats
    from airmap.render import aero_style as A
    from airmap.render import style as S
    for lab in labels:
        if lab.kind in ("cas_edge", "cas_inner", "cas_stacked", "sea"):
            continue
        if lab.kind == "zone":
            c = {"tmz": A.AC["tmz_label"], "rmz": A.AC["civil"], "matz": A.AC["civil"],
                 "unclassified": A.AC["unknown"]}.get(lab.attrs["layer"], A.AC["danger"])
        elif lab.kind in formats.COLOUR:
            c = S.C[formats.COLOUR[lab.kind]]
        elif lab.kind == "sea":
            c = S.C["water_name"]
        elif lab.kind == "spot":
            c = S.C["ink"]
        elif lab.kind in ("site", "site_name"):
            c = A.AC["civil"]
        elif lab.kind == "obstacle":
            c = S.C["obstacle"]
        elif lab.kind == "landmark":
            c = S.C["ink"] if lab.attrs["cls"] == "power_station" else S.C["landmark"]
        elif lab.kind == "aerodrome":
            c = A.AC[kinds.AERODROME_COLOURS.get(lab.attrs["category"], "civil")]
        else:
            continue
        colours[lab.id] = f"{c.red()},{c.green()},{c.blue()}"
    for i, (a, p) in enumerate(pts):
        lab = next((l for l in labels if l.id == f"vrp{i}"), None)
        if lab is None or not lab.placed:
            continue
        row, lead = kinds.vrp_rows(lab)
        vrps.append((row, page.to_ll(Point(p.x, p.y))))
        if lead is not None:
            leaders.append(({"name": a["name"]}, page.to_ll(lead)))
    placed = Placed(page, labels, vrps, leaders, colours)
    placed.unnamed = unnamed
    placed.missing = missing
    return placed


def _missing(what, why):
    return {"source": "sheet", "item": what, "problem": why,
            "effect": f"{what} NOT PRINTED: {why}", "bbox": None}


def _cas_attrs(a):
    from airmap.aero import bands
    key = a["label"]
    return {"label": key, "name": bands.short_name(a["name"]),
            "cls": (a.get("classes") or a.get("cls") or "").split(",")[0],
            "limits": key.split(" ", 1)[1] if " " in key else key}


def _named(lab, regions):
    """Which of `regions` ([(attrs, polygon)], each a separate part of the page) a placed
    airspace label names."""
    out = set()
    for i, (a, poly) in enumerate(regions):
        if lab.attrs["label"] != a["label"]:
            continue
        g = lab.chosen.geom if lab.chosen.geom is not None else sbox(*lab.chosen.box)
        tip = lab.chosen.leader and Point(*lab.chosen.leader[:2])      # a name beside its zone points into it
        if poly.intersects(g.buffer(0.5)) or (tip is not None and poly.buffer(0.5).contains(tip)):
            out.add(i)
    return out


def _shorten(labels, price):
    """Add the held-back short-name positions of these labels (priced as the others were)."""
    from dataclasses import replace
    for lab in labels:
        held, lab.extra = lab.extra, []
        tmp = replace(lab, candidates=held)
        price([tmp])
        lab.candidates = sorted(lab.candidates + tmp.candidates, key=lambda c: (c.cost, c.box))
    return bool(labels)


def _parts(regions, inside):
    """Each region cut by the frame into its separate polygons: [(attrs, polygon, region number,
    part number, parts of that region)]. A name on one part does not name another (SAFETY_FIXES_4
    fix 2). Pieces under SMALL_MM2 are left out."""
    out = []
    for i, (a, poly) in enumerate(regions):
        seen = poly.intersection(inside)
        polys = [g for g in getattr(seen, "geoms", [seen]) if g.geom_type == "Polygon"
                 and g.area >= kinds.SMALL_MM2]
        out += [(a, g, i, k, len(polys)) for k, g in enumerate(polys)]
    return out


def _stacked_areas(cas, inside):
    """Where to name the airspace stacked on a control zone (round 10): [(attrs, area)]. cas:
    [(attrs, polygon)] of controlled airspace. An airspace that covers INNER_MIN_MM2 of a zone,
    from the zone's top, is named once, anywhere it lies on airspace with that same top: the zone,
    or an area beside it that stops at the same height and is less cluttered (organiser,
    2026-12-09: LTMA 3500+ south of the Farnborough CTR)."""
    from shapely.ops import unary_union
    out = []
    for z, zone in cas:
        if z["type"] != "CTR" or not z["upper_ft"]:
            continue
        top = z["upper_ft"]
        under = unary_union([g for r, g in cas if r["upper_ft"] == top])
        for a in {r["label"]: r for r, _ in cas if r["lower_ft"] == top
                  and r["type"] != "CTR"}.values():
            above = unary_union([g for r, g in cas if r["label"] == a["label"] and r["lower_ft"] == top])
            on_zone = above.intersection(zone).intersection(inside)
            if on_zone.area < kinds.INNER_MIN_MM2:
                continue
            wide = above.intersection(under).intersection(inside)
            # Only the pieces that reach this zone: a name far off would not be read as its.
            seen = unary_union([p for p in getattr(wide, "geoms", [wide])
                                if p.geom_type == "Polygon" and p.intersection(on_zone).area > 0])
            if any(b["label"] == a["label"] and s.equals(seen) for b, s in out):
                continue          # two zones joined by the same area: one name
            out.append((a, seen))
    return out


def _airspace(page, scene, aero, labels, fixed, keep=lambda ls: ls):
    """Place the airspace names with the other labels. Every part of a region that shows
    FLOOR_MM2 or more of the page needs a name, on an edge or inside it; where the edges give none
    it is named inside, and the whole page placed again. Returns (labels, parts left unnamed)."""
    from shapely.geometry import box as sbox_  # noqa: F401
    from shapely.ops import unary_union
    inside = page.frame.buffer(-get("labels.frame_clear_mm"), join_style=2)
    lines = []
    for a, g in page.rows(aero, "cas_label_line", 4326):
        lines.append((a, g))
    regions = [(a, g) for a, g in page.rows(aero, "cas_region", 4326)]
    parts = _parts(regions, inside)
    cas = [(a, g) for a, g in page.rows(aero, "airspace", 4326) if a["layer"] == "cas"]
    edge = keep(kinds.edge_labels(page, lines, get("air.cas.label_every_mm")))
    for lab in edge:
        lab.weights = {**scene.weights(), "airspace": 2.0, "strip": 0.0}
    stacked = [kinds.area_label(page, f"s{n}", _cas_attrs(a), seen, 3, "cas_stacked")
               for n, (a, seen) in enumerate(_stacked_areas(cas, inside))]
    zones = kinds.zone_labels(page, page.rows(aero, "airspace", 4326), page.rows(aero, "matz", 4326))
    labels = labels + keep(zones)
    price = lambda ls: solve.price(ls, fixed, scene.map, scene.weights(), page.inside)
    stacked = keep(stacked)
    price(labels + edge + stacked)
    extra = []
    for attempt in range(5):
        every = [*labels, *edge, *stacked, *extra]
        for lab in every:
            lab.chosen, lab.overlap, lab.dropped = None, False, ""
        solve.solve(every)
        shortened = _shorten([l for l in every if l.extra and (not l.placed or l.overlap)], price)
        if shortened:        # no free place for the full name: try the type alone
            for lab in every:
                lab.chosen, lab.overlap, lab.dropped = None, False, ""
            solve.solve(every)
        named = set()
        for lab in every:
            if lab.kind in ("cas_edge", "cas_inner") and lab.placed:
                named |= _named(lab, [(a, g) for a, g, *_ in parts])
        have = {l.id for l in extra}
        new = []
        for n, (a, seen, i, k, _) in enumerate(parts):
            if n in named or f"i{i}p{k}" in have:
                continue
            tier = 1 if seen.area >= kinds.FLOOR_MM2 else 2
            new.append(kinds.area_label(page, f"i{i}p{k}", _cas_attrs(a), seen, tier, "cas_inner"))
        if not new:
            break
        new = keep(new)
        if not new:
            break
        price(new)
        extra += new
    unnamed = [({**a, "parts": total}, seen) for n, (a, seen, i, k, total) in enumerate(parts)
               if n not in named and seen.area >= kinds.FLOOR_MM2]
    return every, unnamed
