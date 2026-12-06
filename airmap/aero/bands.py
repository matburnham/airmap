"""Chart-ready airspace geometry (PLAN 2.4, 6.1): tint banding on the snapped union.

Controlled airspace (CAS):
  regions   The displayed CAS cut into non-overlapping regions. Where volumes overlap,
            the one with the lowest base governs (then the stricter class), because
            that is the limit a low-flying pilot meets first. Regions with the same
            label (class and limits) are dissolved, so there is no line between them.
  wide      Band on the inside of the extremity of the union of displayed CAS, in the
            colour of the region it lies in.
  narrow    Band along each level change inside the union (a boundary between regions
            with different labels), wholly on the side with the lower base, in that
            side's colour; split half and half where both bases are equal.
  sfc       Tint over surface-based CAS and visible ATZs (one layer, no double tint).

Neighbouring volumes are densified separately and their shared edges differ by metres,
so the union is closed by SNAP_M first and gaps between regions are given to the
neighbour they share most boundary with; otherwise the slivers would show as false
level changes.

Band widths are paper millimetres at 1:250,000 converted to ground metres; geometry is
computed in EPSG:27700 (scale error under 0.1%) and written back in EPSG:4326.

Also: P/R/D inside bands (hatched on the chart), the MATZ union (amalgamated zones
show one outline, as a combined zone does on the chart) and lines for CAS labels
just inside each region's boundary.
"""
import re

from pyproj import Transformer
from shapely import set_precision
from shapely.geometry import LineString, MultiLineString, Point, Polygon
from shapely.ops import linemerge, substring, transform, unary_union

from airmap.dimensions import M_PER_MM
from airmap.settings import get

TO_M = Transformer.from_crs("EPSG:4326", "EPSG:27700", always_xy=True)
TO_LL = Transformer.from_crs("EPSG:27700", "EPSG:4326", always_xy=True)

WIDE_MM, NARROW_MM, PRD_MM = 3.0, 1.2, 2.5   # CAS bands 20% narrower (organiser, round 4)
SNAP_M = 20.0                    # closes slits up to 40 m between neighbouring volumes
MIN_REGION_M2 = 1e4              # region fragments below this are slivers
LABEL_MIN_M = 6000.0             # shorter label lines get a point label instead
# Distance of the CAS label centreline inside the boundary: half the height of the label
# (9.33 pt with its class box, about 4 mm) plus a margin, so that no part of a label
# crosses into the neighbouring airspace (organiser, round 3).
LABEL_INSET_MM = 2.3
CLASS_ORDER = "ABCDEFG"


def to_m(g):
    return transform(TO_M.transform, g)


def to_ll(g):
    return transform(TO_LL.transform, g)


def _polys(g):
    if g.is_empty:
        return []
    if g.geom_type == "Polygon":
        return [g]
    return [p for p in getattr(g, "geoms", []) if p.geom_type == "Polygon" and not p.is_empty]


def _lines(g):
    if g.is_empty:
        return []
    if g.geom_type == "LineString":
        return [g]
    if g.geom_type == "MultiLineString":
        return list(g.geoms)
    return [x for p in getattr(g, "geoms", []) for x in _lines(p)]


def _clean(g):
    """Valid polygonal part of g, without fragments below MIN_REGION_M2."""
    g = g.buffer(0) if not g.is_valid else g
    parts = [p for p in _polys(g) if p.area >= MIN_REGION_M2]
    return unary_union(parts) if parts else Polygon()


def _priority(a):
    cls = (a["classes"] or "G").split(",")[0]
    if a["lower_ft"] is None and a["lower"] != "SFC":
        raise ValueError(f"{a['name']}: controlled airspace with no usable base reached "
                         "the banding (it should have been drawn as unclassified)")
    return (a["lower_ft"] or 0, CLASS_ORDER.index(cls) if cls in CLASS_ORDER else 9)


# Only the London TMA is abbreviated (organiser, round 1 and again after round 6);
# every other name is printed as published.
ABBREVIATIONS = {"LONDON TMA": "LTMA"}


def short_name(name):
    """Label prefix: the name without the sector number ('SOLENT CTA 2' -> 'SOLENT CTA'),
    with the London TMA abbreviated ('LONDON TMA 3' -> 'LTMA')."""
    base = re.sub(r"\s+\d+[A-Z]?$", "", name.strip())
    return ABBREVIATIONS.get(base, base)


def cas_regions(cas):
    """cas: [(attrs, Polygon EPSG:27700)]. Returns (union, [(attrs, Polygon)]): connected
    regions, disjoint and covering the union; attrs are those of the volume covering
    most of the region (its label is shared by every volume in it)."""
    cas = [(a, set_precision(p, 1.0)) for a, p in cas]
    union = unary_union([p.buffer(SNAP_M, join_style="mitre") for _, p in cas]) \
        .buffer(-SNAP_M, join_style="mitre")
    union = _clean(union)
    covered, pieces = Polygon(), []
    for a, p in sorted(cas, key=lambda r: _priority(r[0])):
        r = p.difference(covered)
        # Opening by SNAP_M drops the slivers left beside an earlier neighbour.
        r = _clean(r.buffer(-SNAP_M, join_style="mitre").buffer(SNAP_M, join_style="mitre")
                   .intersection(p))
        covered = covered.union(p)
        if not r.is_empty:
            pieces.append([a, r])
    # Give each gap (union minus regions) to the neighbour it shares most boundary with.
    rest = union.difference(unary_union([r for _, r in pieces]))
    for gap in _polys(rest):
        near = gap.buffer(SNAP_M)
        best = max(pieces, key=lambda pr: near.intersection(pr[1]).area, default=None)
        if best is not None and near.intersects(best[1]):
            best[1] = best[1].union(gap)
    by_label = {}
    for a, r in pieces:
        by_label.setdefault(a["label"], []).append((a, r))
    regions = []
    for key, prs in by_label.items():
        merged = _clean(unary_union([r for _, r in prs]).intersection(union))
        for part in _polys(merged):
            a = max(prs, key=lambda pr: pr[1].intersection(part).area)[0]
            regions.append((a, part))
    return union, regions


def level_edges(union, regions):
    """The level-change lines, and [(i, j, shared)] for each pair of regions meeting
    along one."""
    edges = unary_union([r.boundary for _, r in regions])
    level = edges.difference(union.boundary.buffer(2 * SNAP_M))
    pairs = []
    if level.is_empty:
        return level, pairs
    rims = [r.boundary.buffer(SNAP_M) for _, r in regions]
    def touch(p, q):
        return not (p[2] < q[0] or q[2] < p[0] or p[3] < q[1] or q[3] < p[1])
    for i in range(len(regions)):
        for j in range(i + 1, len(regions)):
            if not touch(rims[i].bounds, rims[j].bounds) or not rims[i].intersects(rims[j]):
                continue
            shared = level.intersection(rims[i]).intersection(rims[j])
            if not shared.is_empty and shared.length >= 1.0:
                pairs.append((i, j, shared))
    return level, pairs


def shaded_sides(a, b):
    """Which sides of a level change carry the band: (first, second)."""
    la, lb = a["lower_ft"] or 0, b["lower_ft"] or 0
    return la <= lb, lb <= la


def banded_edges(union, regions):
    """For each region, the stretches of its boundary that are shaded on its side: the
    extremity of the union, and level changes where its base is the lower (or equal)."""
    own = [[r.boundary.intersection(union.boundary.buffer(2 * SNAP_M))] for _, r in regions]
    for i, j, shared in level_edges(union, regions)[1]:
        first, second = shaded_sides(regions[i][0], regions[j][0])
        if first:
            own[i].append(shared)
        if second:
            own[j].append(shared)
    return [unary_union(g) for g in own]


def cas_bands(union, regions):
    """[(attrs, Polygon)] wide and narrow bands, disjoint, in EPSG:27700, and the
    level-change lines. The narrow band lies wholly on the side of the level change
    with the lower base (organiser, 2026-12-04: it hints that the airspace on that
    side is lower); where both sides have the same base it is split half and half."""
    w, n = WIDE_MM * M_PER_MM, NARROW_MM * M_PER_MM
    wide = union.difference(union.buffer(-w, join_style="mitre"))
    level, pairs = level_edges(union, regions)
    narrow = [Polygon() for _ in regions]
    for i, j, shared in pairs:
        (a, ra), (b, rb) = regions[i], regions[j]
        first, second = shaded_sides(a, b)
        if first and second:
            half = shared.buffer(n / 2, cap_style="flat")
            narrow[i] = narrow[i].union(half.intersection(ra))
            narrow[j] = narrow[j].union(half.intersection(rb))
        else:
            k, r = (i, ra) if first else (j, rb)
            narrow[k] = narrow[k].union(shared.buffer(n, cap_style="flat").intersection(r))
    out = []
    for (a, r), nb in zip(regions, narrow):
        attrs = {"label": a["label"], "cls": (a["classes"] or "").split(",")[0]}
        out.append(({**attrs, "kind": "wide"}, _clean(wide.intersection(r))))
        if not nb.is_empty:
            out.append(({**attrs, "kind": "narrow"}, _clean(nb.difference(wide))))
    return [(a, g) for a, g in out if not g.is_empty], level


# A label line is cut where the boundary turns this sharply, so that each side of an
# airspace can carry its own label (organiser, round 3: on the chart the Solent CTA is
# labelled along the edge near Hurst Castle).
CORNER_DEG = 40.0
CORNER_SPAN_M = 600.0            # direction measured over this length either side


def split_at_corners(line):
    """Parts of a line between its corners."""
    from math import atan2, degrees
    length = line.length
    if length < 2 * CORNER_SPAN_M:
        return [line]
    def turn(d):
        a, b, c = (line.interpolate(x) for x in (d - CORNER_SPAN_M, d, d + CORNER_SPAN_M))
        t = degrees(atan2(c.y - b.y, c.x - b.x) - atan2(b.y - a.y, b.x - a.x))
        return abs((t + 180) % 360 - 180)
    pts = list(line.coords)
    at, d = [], 0.0
    for p, q in zip(pts, pts[1:]):
        d += LineString([p, q]).length
        if CORNER_SPAN_M < d < length - CORNER_SPAN_M and turn(d) >= CORNER_DEG:
            at.append(d)
    cuts = []                     # one cut per corner: the sharpest vertex of a cluster
    for d in at:
        if cuts and d - cuts[-1] < 2 * CORNER_SPAN_M:
            if turn(d) > turn(cuts[-1]):
                cuts[-1] = d
        else:
            cuts.append(d)
    ends = [0.0] + cuts + [length]
    parts = [substring(line, a, b) for a, b in zip(ends, ends[1:])]
    if line.is_ring and len(parts) > 1:   # the ring's start is not a corner
        a, b, c = (line.interpolate(x % length) for x in (-CORNER_SPAN_M, 0, CORNER_SPAN_M))
        from math import atan2, degrees
        t = degrees(atan2(c.y - b.y, c.x - b.x) - atan2(b.y - a.y, b.x - a.x))
        if abs((t + 180) % 360 - 180) < CORNER_DEG:
            parts = [LineString(list(parts[-1].coords) + list(parts[0].coords)[1:])] + parts[1:-1]
    return parts


# Reading direction of a label line (organiser, round 4): left to right, and on a
# vertical line top to bottom; up to 10 degrees past the vertical, never further (round 11: a label on a line heading
# 55 to 80 degrees was turned 35 degrees past the vertical, upside down). Headings in degrees anticlockwise from east; a line
# is kept as drawn if it heads within [STEEP_DEG - 180, STEEP_DEG), else reversed.
STEEP_DEG = 80.0
HEADING_STEP_M = 500.0


def _reads_forward(p, q):
    from math import atan2, degrees
    return STEEP_DEG - 180 <= degrees(atan2(q.y - p.y, q.x - p.x)) < STEEP_DEG


def orient(line):
    """The line as one or more parts, each drawn the way its label should read. A line
    that turns through the changeover is cut there; stretches too short to carry a
    label of their own (LABEL_MIN_M) stay with a neighbour."""
    length = line.length
    n = max(1, round(length / HEADING_STEP_M))
    at = [length * i / n for i in range(n + 1)]
    pts = [line.interpolate(d) for d in at]
    runs = []                                  # [from, to, forward]
    for d0, d1, p, q in zip(at, at[1:], pts, pts[1:]):
        f = _reads_forward(p, q)
        if runs and runs[-1][2] == f:
            runs[-1][1] = d1
        else:
            runs.append([d0, d1, f])
    while len(runs) > 1:
        k = min(range(len(runs)), key=lambda i: runs[i][1] - runs[i][0])
        if runs[k][1] - runs[k][0] >= LABEL_MIN_M:
            break
        runs[k][2] = not runs[k][2]            # joins its neighbours
        merged = [runs[0]]
        for r in runs[1:]:
            if r[2] == merged[-1][2]:
                merged[-1][1] = r[1]
            else:
                merged.append(r)
        runs = merged
    parts = [(substring(line, a, b), f) for a, b, f in runs]
    if line.is_ring and len(parts) > 1 and parts[0][1] == parts[-1][1]:
        joined = LineString(list(parts[-1][0].coords) + list(parts[0][0].coords)[1:])
        parts = [(joined, parts[0][1])] + parts[1:-1]
    return [p if f else LineString(p.coords[::-1]) for p, f in parts]


def cas_label_lines(union, regions):
    """Lines for curved labels: each region's boundary offset inwards by LABEL_INSET_MM,
    so a label centred on the line lies wholly inside the airspace it describes. Only
    the shaded stretches carry labels (organiser, round 4: names are on the inside edge),
    so a level change is labelled on one side unless both bases are equal. A region with
    no shaded edge of its own (higher than everything round it) is labelled round its
    whole boundary. Regions too small for a line of LABEL_MIN_M get a point
    (horizontal label)."""
    inset = LABEL_INSET_MM * M_PER_MM
    lines, points = [], []
    for (a, r), banded in zip(regions, banded_edges(union, regions)):
        key = a["label"]
        text = {"label": key, "name": short_name(a["name"]),
                "cls": (a["classes"] or "").split(",")[0],
                "limits": key.split(" ", 1)[1] if " " in key else key}
        mid = r.buffer(-inset, join_style="round").boundary
        if not banded.is_empty:
            # Round caps bridge the small gaps in a shared edge, which would otherwise
            # chop the line into pieces too short to label.
            near = banded.buffer(inset + 3 * SNAP_M)
            mid = mid.intersection(near)
            if mid.geom_type != "LineString" and not mid.is_empty:
                mid = linemerge(MultiLineString(_lines(mid)))
        got = [way for l in _lines(mid) for part in split_at_corners(l)
               if part.length >= LABEL_MIN_M
               for way in orient(part) if way.length >= LABEL_MIN_M]
        if got:
            lines += [(text, l) for l in got]
        elif r.area > 4e6:  # 2 km x 2 km: room for a horizontal label
            points.append((text, r.representative_point()))
    return lines, points


def sfc_tint(regions, atz_visible):
    """Union of surface-based CAS regions and visible ATZs (EPSG:27700)."""
    parts = [r for a, r in regions if a["lower"] == "SFC"] + list(atz_visible)
    return _clean(unary_union(parts)) if parts else Polygon()


def outline_pieces(areas):
    """The boundaries of areas (EPSG:27700) as lines, a stretch that two of them share
    given once (Lee-on-Solent and Fleetlands ATZs meet along a straight line)."""
    pieces, drawn = [], []
    for p in areas:
        line = p.boundary
        if drawn:
            line = line.difference(unary_union(drawn).buffer(2 * SNAP_M))
        if line.geom_type != "LineString" and not line.is_empty:
            line = linemerge(MultiLineString(_lines(line)))
        got = [l for l in _lines(line) if l.length > 4 * SNAP_M]   # not corner crumbs
        pieces += got
        drawn += got
    return pieces


def cas_edges(regions):
    """The boundaries of CAS regions as [(class, line)], a stretch that two share given
    once, to the stricter class: a shared edge dotted or dashed twice over would fill
    its own gaps, and a class A boundary stays solid beside class D."""
    def rank(r):
        c = (r[0]["classes"] or "").split(",")[0]
        return CLASS_ORDER.index(c) if c in CLASS_ORDER else len(CLASS_ORDER)
    by_class = {}
    for a, p in sorted(regions, key=rank):
        by_class.setdefault((a["classes"] or "").split(",")[0], []).append(p)
    out, drawn = [], None
    for cls, areas in by_class.items():      # strictest first
        line = unary_union([p.boundary for p in areas])
        if drawn is not None:
            line = line.difference(drawn)
        parts = _lines(line)
        if not parts:
            continue
        merged = linemerge(MultiLineString(parts))
        out += [(cls, l) for l in _lines(merged) if l.length > 4 * SNAP_M]
        taken = merged.buffer(2 * SNAP_M, quad_segs=2)
        drawn = taken if drawn is None else drawn.union(taken)
    return out


def split_at(line, points, reach):
    """line cut at the places nearest to those of `points` within reach of it."""
    cuts = sorted(line.project(p) for p in points if line.distance(p) <= reach)
    kept = []
    for c in cuts:
        if not kept or c - kept[-1] > reach:
            kept.append(c)
    if not line.is_ring:
        kept = [0.0] + [c for c in kept if reach < c < line.length - reach] + [line.length]
        return [substring(line, a, b) for a, b in zip(kept, kept[1:])]
    if not kept:
        return [line]
    out = [substring(line, a, b) for a, b in zip(kept, kept[1:])]
    over = list(substring(line, kept[-1], line.length).coords)     # past the ring's seam
    return out + [LineString(over + list(substring(line, 0.0, kept[0]).coords)[1:])]


def dot_positions(pieces, spacing, clear):
    """Dots along lines (metres): one at each end, the rest evenly spread at about
    `spacing`, and none within `clear` of another, so that dots never run into each
    other where outlines meet or cross (organiser, after round 7)."""
    dots, cells = [], {}

    def add(pt):
        i, j = int(pt.x // clear), int(pt.y // clear)
        if any(pt.distance(q) < clear for di in (-1, 0, 1) for dj in (-1, 0, 1)
               for q in cells.get((i + di, j + dj), ())):
            return
        cells.setdefault((i, j), []).append(pt)
        dots.append(pt)

    ends = [Point(l.coords[k]) for l in pieces if not l.is_ring for k in (0, -1)]
    pieces = [part for l in pieces for part in split_at(l, ends, 3 * SNAP_M)]
    for l in pieces:               # ends first: junctions keep their dot
        if not l.is_ring:
            add(l.interpolate(0.0))
            add(l.interpolate(l.length))
    for l in pieces:
        n = max(1, round(l.length / spacing))
        for k in range(0 if l.is_ring else 1, n):
            add(l.interpolate(k * l.length / n))
    return dots


def atz_dots(areas):
    """Dots for the ATZ outlines (EPSG:27700), size and spacing from the settings."""
    size, spacing = (v * M_PER_MM for v in get("air.atz.dots_mm"))
    return dot_positions(outline_pieces(areas), spacing, 0.5 * (size + spacing))


def inside_band(p, mm=PRD_MM):
    return _clean(p.difference(p.buffer(-mm * M_PER_MM, join_style="mitre")))


NESTED_RATIO = 0.98   # smaller than this fraction of a containing area: nested
# Prohibited and restricted areas up to this size are hatched all over, as the chart
# hatches R101 and R104 at Reading (organiser, round 6). 50 km2 is a circle of just
# over 2 NM radius.
FULL_HATCH_M2 = 50e6


def prd_bands(areas, solid=()):
    """Hatched inside bands of P/R/D areas (EPSG:27700), without the doubled hatching
    where areas meet (organiser, Phase 3 round 1): adjoining and overlapping areas
    share one band along the outside of their union. An area wholly inside a larger
    one keeps its own band, so that it still reads as an area. Every area keeps its
    own boundary line (airspace layer). `solid` areas are hatched all over. Returns
    [(attrs, Polygon)]."""
    near = [p.buffer(SNAP_M) for p in areas]
    nested = [i for i, p in enumerate(areas)
              if any(i != j and p.area < NESTED_RATIO * q.area and p.within(near[j])
                     for j, q in enumerate(areas))]
    outer = [near[i] for i in range(len(areas)) if i not in nested]
    parts = []
    if outer:
        parts.append(inside_band(unary_union(outer).buffer(-SNAP_M, join_style="mitre")))
    parts += [inside_band(areas[i]) for i in nested]
    parts += list(solid)
    if not parts:
        return []
    return [({"nested": len(nested)}, g) for g in _polys(_clean(unary_union(parts)))]


def build(airspace_rows, matz_rows):
    """airspace_rows, matz_rows: [(attrs, geometry EPSG:4326)] from the aero build.
    Returns {layer: (kind, rows in EPSG:4326, schema)} and a report dict."""
    cas = [(a, to_m(p)) for a, p in airspace_rows if a["layer"] == "cas"]
    atz = [to_m(p) for a, p in airspace_rows if a["layer"] == "atz" and not a["atz_hidden"]]
    union, regions = cas_regions(cas)
    bands, level = cas_bands(union, regions)
    lines, points = cas_label_lines(union, regions)
    tint = sfc_tint(regions, atz)
    prd_areas = [(a["layer"], to_m(p)) for a, p in airspace_rows
                 if a["layer"] in ("danger", "restricted", "prohibited")]
    solid = [p for k, p in prd_areas if k != "danger" and p.area <= FULL_HATCH_M2]
    prd = prd_bands([p for k, p in prd_areas if k == "danger" or p.area > FULL_HATCH_M2],
                    solid)
    matz = unary_union([to_m(p).buffer(1.0) for _, p in matz_rows]).buffer(-1.0)
    dots = atz_dots(atz)
    governed = {a["label"] for a, _ in regions}
    no_region = sorted({a["name"] for a, _ in cas if a["label"] not in governed})
    label_schema = {"label": str, "name": str, "cls": str, "limits": str}
    layers = {
        "cas_band": ("Polygon", [(a, to_ll(g)) for a, g in bands],
                     {"label": str, "cls": str, "kind": str}),
        "cas_region": ("Polygon", [({"label": a["label"], "name": a["name"],
                                     "lower": a["lower"],
                                     "cls": (a["classes"] or "").split(",")[0]}, to_ll(r))
                                    for a, r in regions],
                       {"label": str, "name": str, "lower": str, "cls": str}),
        "cas_edge": ("Line", [({"cls": c}, to_ll(l)) for c, l in cas_edges(regions)],
                     {"cls": str}),
        "cas_label_line": ("Line", [(a, to_ll(l)) for a, l in lines], label_schema),
        "cas_label_point": ("Point", [(a, to_ll(p)) for a, p in points], label_schema),
        "sfc_tint": ("Polygon", [({}, to_ll(tint))], {}),
        "prd_band": ("Polygon", [(a, to_ll(g)) for a, g in prd], {"nested": int}),
        "matz_union": ("Polygon", [({"n": len(_polys(matz))}, to_ll(p)) for p in _polys(matz)],
                       {"n": int}),
        "atz_dot": ("Point", [({}, to_ll(p)) for p in dots], {}),
    }
    report = {"cas_regions": len(regions), "level_change_km": round(level.length / 1000),
              "cas_label_lines": len(lines), "cas_label_points": len(points),
              "cas_without_region": no_region}
    return layers, report
