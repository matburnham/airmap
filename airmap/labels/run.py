"""Run the placer for a page (docs/LABELS.md 4.1)."""
from shapely.geometry import Point

from airmap.dimensions import M_PER_MM, VRP_MARKER_MM
from airmap.labels import kinds, solve
from airmap.labels.page import Page, flat
from airmap.labels.scene import Scene
from airmap.settings import get


def keep_clear_boxes(keep_clear_m):
    """Bounding boxes in mm of polygons given in sheet metres."""
    return [tuple(v / M_PER_MM for v in k.bounds) for k in keep_clear_m]


def place_vrps(area, half_h_m, aero, ground, keep_clear_m, rows_ll):
    """Place the name box of each VRP on a sheet. rows_ll: [(attrs, geometry EPSG:4326)] from
    the aero build's `vrp` layer. Returns ([(attrs of the placed box, Point EPSG:4326)],
    [(attrs, leader LineString EPSG:4326)], [Label])."""
    page = Page(area, half_h_m)
    scene = Scene(page, aero, ground)
    pts = [(a, page.to_mm(flat(g)[0])) for a, g in rows_ll]
    labels = kinds.vrp_labels(page, pts)
    r = VRP_MARKER_MM / 2
    markers = [(p.x - r, p.y - r, p.x + r, p.y + r) for _, p in pts]
    fixed = scene.hard_boxes() + markers + keep_clear_boxes(keep_clear_m)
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


def place_page(area, half_h_m, aero, ground, keep_clear_m, vrp_rows_ll, on=None, extra_fixed=()):
    """Place every kind of label named in settings `labels.placed_by_build` (or `on`) on a
    sheet, in one solve. The VRP rows are those of the aero build's `vrp` layer."""
    from airmap.aero.vrp_place import wrap
    on = list(get("labels.placed_by_build") if on is None else on)
    page = Page(area, half_h_m)
    scene = Scene(page, aero, ground)
    labels, colours, vrps, leaders = [], {}, [], []
    pts = [(a, page.to_mm(flat(g)[0])) for a, g in vrp_rows_ll]
    r = VRP_MARKER_MM / 2
    fixed = scene.hard_boxes() + keep_clear_boxes(keep_clear_m) + list(extra_fixed)
    fixed += [(p.x - r, p.y - r, p.x + r, p.y + r) for _, p in pts]
    if "vrp" in on:
        labels += kinds.vrp_labels(page, pts)
    if "town" in on:
        rows = [(a, flat(g)[0]) for a, g in page.rows(ground, "place", 27700)]
        labels += kinds.place_labels(page, rows)
    if "aerodrome" in on:
        rows = [(a, flat(g)[0]) for a, g in page.rows(aero, "aerodrome", 4326)]
        labels += kinds.aerodrome_labels(page, rows)
    solve.price(labels, fixed, scene.map, scene.weights(), page.inside)
    solve.solve(labels)
    from airmap.labels import formats
    from airmap.render import aero_style as A
    from airmap.render import style as S
    for lab in labels:
        if lab.kind in formats.COLOUR:
            c = S.C[formats.COLOUR[lab.kind]]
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
    return Placed(page, labels, vrps, leaders, colours)
