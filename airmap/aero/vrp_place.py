"""Where to put each VRP's name box (organiser, Phase 3 round 3: centred text, moved
clear of airspace lines).

The renderer centres the name in a box whose top edge carries "VRP"; this module picks
the box position from a set of candidates round the marker, preferring one that clears
airspace boundaries and tint bands, the strip where airspace labels run, other VRP
boxes and hazard or site symbols, and, other things being equal, one over water.
Dimensions are paper millimetres at 1:250,000; geometry is computed in EPSG:27700.
"""
import re
import textwrap

from shapely.geometry import LineString, Point, box
from shapely.ops import nearest_points, unary_union
from shapely.strtree import STRtree

from airmap.dimensions import (FIGURES_GAP_MM, FIGURES_H_MM, FIGURES_W_MM, M_PER_MM,
                               OBSTACLE_MM, VRP_CHAR_MM as CHAR_MM, VRP_LINE_MM as LINE_MM,
                               VRP_MARKER_MM as MARKER_MM, VRP_PAD_MM, VRP_TAG_MM as TAG_MM,
                               VRP_WRAP as WRAP)

PAD_X_MM, PAD_Y_MM = VRP_PAD_MM

GAP_MM = 0.7                       # between marker and box
EXTRA_MM = (0.0, 2.0, 4.0)         # further out only when closer positions clash
LEADER_MIN_MM = 2.0                # a box this far from its marker is joined to it
OWN_AERODROME_M = 1500.0           # a VRP this near an aerodrome of its name is that place

# Cost per square millimetre of box covering each kind of thing.
WEIGHT = {"airspace": 10.0, "vrp": 20.0, "symbol": 8.0, "label_strip": 2.0, "land": 0.15}
DISTANCE_COST = 3.0                # per mm moved further out
ORDER_COST = 0.2                   # per step down the preference list


def wrap(name):
    return "\n".join(textwrap.wrap(name.upper(), WRAP, break_long_words=False,
                                   break_on_hyphens=False))


def at_own_aerodrome(name, p, aerodromes):
    """Whether a VRP is an aerodrome the chart already names: 'BEAULIEU (DISUSED AD)'
    beside Beaulieu. aerodromes: [(name, Point)], in the same metric CRS as p."""
    def plain(text):
        text = re.sub(r",.*$|\(DISUSED AD\)|\bAD$", "", text.upper().strip())
        return " ".join(text.split())
    return any(plain(n) == plain(name) and p.distance(q) <= OWN_AERODROME_M
               for n, q in aerodromes)


def size_mm(label):
    lines = label.split("\n")
    return (CHAR_MM * max(map(len, lines)) + 2 * PAD_X_MM,
            LINE_MM * len(lines) + 2 * PAD_Y_MM)


def candidates(w, h):
    """[(dx, top, extra)] in mm: box centre east of the point, top edge below it (y down),
    in order of preference."""
    out = []
    for e in EXTRA_MM:
        near = MARKER_MM / 2 + GAP_MM + e
        side = near + w / 2
        diag = MARKER_MM / 4 + e + w / 2
        down = MARKER_MM / 4 + e + TAG_MM
        up = MARKER_MM / 4 + e + h
        out += [(side, -h / 2, e), (0.0, near + TAG_MM, e), (-side, -h / 2, e),
                (0.0, -(near + h), e), (diag, down, e), (-diag, down, e),
                (diag, -up, e), (-diag, -up, e)]
    return out


def footprint(p, dx, top, w, h):
    """Ground covered by the box and its tag, for a VRP at p (EPSG:27700)."""
    return box(p.x + (dx - w / 2) * M_PER_MM, p.y - (top + h) * M_PER_MM,
               p.x + (dx + w / 2) * M_PER_MM, p.y - (top - TAG_MM) * M_PER_MM)


class _Index:
    def __init__(self, geoms):
        self.geoms = [g for g in geoms if not g.is_empty]
        self.tree = STRtree(self.geoms)

    def area(self, shape):
        hits = [self.geoms[i].intersection(shape) for i in self.tree.query(shape)]
        hits = [h for h in hits if not h.is_empty]
        return unary_union(hits).area if hits else 0.0


def place(vrps, obstructions, land_near=None, within=None):
    """vrps: [(attrs with 'name', Point EPSG:27700)]. Where attrs['named'] the chart
    names the place already, and the box holds only "VRP". obstructions: {kind: [polygons]} for
    the kinds 'airspace', 'label_strip', 'symbol'. land_near(bounds) -> land geometry or
    None. within: a polygon the boxes must stay inside, where any position can. Returns
    [attrs + label, dx, top, w, h] in the same order."""
    fixed = {k: _Index(v) for k, v in obstructions.items()}
    markers = [p.buffer(MARKER_MM / 2 * M_PER_MM, quad_segs=2) for _, p in vrps]
    marker_index = _Index(markers)
    taken, out = [], [None] * len(vrps)
    unit = M_PER_MM ** 2
    # West to east, so that the result does not depend on the input order.
    for i in sorted(range(len(vrps)), key=lambda i: (vrps[i][1].x, vrps[i][1].y)):
        a, p = vrps[i]
        label = "VRP" if a.get("named") else wrap(a["name"])
        w, h = size_mm(label)
        reach = (max(EXTRA_MM) + w + h + 6) * M_PER_MM
        land = land_near(box(p.x - reach, p.y - reach, p.x + reach, p.y + reach).bounds) \
            if land_near else None
        best = None
        choices = candidates(w, h)
        if within is not None:
            choices = [c for c in choices
                       if within.contains(footprint(p, c[0], c[1], w, h))] or choices
        for n, (dx, top, extra) in enumerate(choices):
            f = footprint(p, dx, top, w, h)
            cost = DISTANCE_COST * extra + ORDER_COST * n
            cost += sum(WEIGHT[k] * ix.area(f) / unit for k, ix in fixed.items())
            cost += WEIGHT["vrp"] * (marker_index.area(f)
                                     + sum(f.intersection(t).area for t in taken)) / unit
            if land is not None:
                cost += WEIGHT["land"] * f.intersection(land).area / unit
            if best is None or cost < best[0]:
                best = (cost, dx, top, f)
        _, dx, top, f = best
        taken.append(f)
        out[i] = {**a, "label": label, "dx": round(dx, 2), "top": round(top, 2),
                  "w": round(w, 2), "h": round(h, 2)}
    return out


def leader(p, placed):
    """Line from the marker to the nearest edge of its box (EPSG:27700) for a box far
    enough off that it might not be read as that point's; otherwise None."""
    b = box(p.x + (placed["dx"] - placed["w"] / 2) * M_PER_MM,
            p.y - (placed["top"] + placed["h"]) * M_PER_MM,
            p.x + (placed["dx"] + placed["w"] / 2) * M_PER_MM,
            p.y - placed["top"] * M_PER_MM)
    gap = p.distance(b) / M_PER_MM - MARKER_MM / 2
    if gap < LEADER_MIN_MM:
        return None
    end = nearest_points(b.exterior, p)[0]
    line = LineString([p, end])
    return LineString([line.interpolate(MARKER_MM / 2 * M_PER_MM), end])


def obstacle_footprint(p, cls):
    """Ground covered by an obstacle at p (EPSG:27700): symbol and the figures above."""
    w = OBSTACLE_MM[cls]
    top = p.y + 2 * w * M_PER_MM
    symbol = box(p.x - w / 2 * M_PER_MM, p.y, p.x + w / 2 * M_PER_MM, top)
    figures = box(p.x - FIGURES_W_MM / 2 * M_PER_MM, top + FIGURES_GAP_MM * M_PER_MM,
                  p.x + FIGURES_W_MM / 2 * M_PER_MM,
                  top + (FIGURES_GAP_MM + FIGURES_H_MM) * M_PER_MM)
    return symbol.union(figures)


def obstructions(airspace_rows, band_layers, symbol_points, obstacles=()):
    """Things for VRP boxes to keep off, from the aero build (all input in EPSG:4326)."""
    from airmap.aero.bands import to_m
    rows = lambda name: [to_m(g) for _, g in band_layers[name][1]]
    edge = 0.5 * M_PER_MM
    airspace = rows("cas_band") + rows("prd_band")
    airspace += [g.boundary.buffer(edge) for g in rows("cas_region") + rows("matz_union")]
    airspace += [to_m(g).boundary.buffer(edge) for a, g in airspace_rows
                 if a["layer"] in ("atz", "tmz", "rmz", "danger", "restricted", "prohibited",
                                   "unclassified")
                 and not a["atz_hidden"]]
    strip = [g.buffer(2.0 * M_PER_MM, quad_segs=2) for g in rows("cas_label_line")]
    symbols = [to_m(Point(g.x, g.y)).buffer(2.0 * M_PER_MM, quad_segs=2) for g in symbol_points]
    symbols += [obstacle_footprint(to_m(Point(g.x, g.y)), a["cls"]) for a, g in obstacles]
    return {"airspace": airspace, "label_strip": strip, "symbol": symbols}
