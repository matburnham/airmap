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
from shapely.geometry import LineString, MultiLineString, Polygon
from shapely.ops import linemerge, transform, unary_union

from airmap.build.area import SCALE

TO_M = Transformer.from_crs("EPSG:4326", "EPSG:27700", always_xy=True)
TO_LL = Transformer.from_crs("EPSG:27700", "EPSG:4326", always_xy=True)

M_PER_MM = SCALE / 1000.0        # 250 m of ground per paper millimetre
WIDE_MM, NARROW_MM, PRD_MM = 3.75, 1.5, 2.5  # organiser, round 1: bands half as wide again
SNAP_M = 20.0                    # closes slits up to 40 m between neighbouring volumes
MIN_REGION_M2 = 1e4              # region fragments below this are slivers
LABEL_MIN_M = 6000.0             # shorter label lines get a point label instead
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
    return (a["lower_ft"] or 0, CLASS_ORDER.index(cls) if cls in CLASS_ORDER else 9)


# Names the chart abbreviates (organiser, 2026-12-04: "Use LTMA").
ABBREVIATIONS = {"LONDON TMA": "LTMA"}


def short_name(name):
    """Label prefix: the name without the sector number ('SOLENT CTA 2' -> 'SOLENT CTA';
    'LONDON TMA 3' -> 'LTMA')."""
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


def cas_bands(union, regions):
    """[(attrs, Polygon)] wide and narrow bands, disjoint, in EPSG:27700, and the
    level-change lines. The narrow band lies wholly on the side of the level change
    with the lower base (organiser, 2026-12-04: it hints that the airspace on that
    side is lower); where both sides have the same base it is split half and half."""
    w, n = WIDE_MM * M_PER_MM, NARROW_MM * M_PER_MM
    wide = union.difference(union.buffer(-w, join_style="mitre"))
    edges = unary_union([r.boundary for _, r in regions])
    level = edges.difference(union.boundary.buffer(2 * SNAP_M))
    narrow = [Polygon() for _ in regions]
    if not level.is_empty:
        rims = [r.boundary.buffer(SNAP_M) for _, r in regions]
        def touch(p, q):
            return not (p[2] < q[0] or q[2] < p[0] or p[3] < q[1] or q[3] < p[1])
        for i, (a, ra) in enumerate(regions):
            for j in range(i + 1, len(regions)):
                b, rb = regions[j]
                if not touch(rims[i].bounds, rims[j].bounds) or not rims[i].intersects(rims[j]):
                    continue
                shared = level.intersection(rims[i]).intersection(rims[j])
                if shared.is_empty or shared.length < 1.0:
                    continue
                la, lb = a["lower_ft"] or 0, b["lower_ft"] or 0
                if la == lb:
                    half = shared.buffer(n / 2, cap_style="flat")
                    narrow[i] = narrow[i].union(half.intersection(ra))
                    narrow[j] = narrow[j].union(half.intersection(rb))
                else:
                    k, r = (i, ra) if la < lb else (j, rb)
                    narrow[k] = narrow[k].union(shared.buffer(n, cap_style="flat")
                                                .intersection(r))
    out = []
    for (a, r), nb in zip(regions, narrow):
        attrs = {"label": a["label"], "cls": (a["classes"] or "").split(",")[0]}
        out.append(({**attrs, "kind": "wide"}, _clean(wide.intersection(r))))
        if not nb.is_empty:
            out.append(({**attrs, "kind": "narrow"}, _clean(nb.difference(wide))))
    return [(a, g) for a, g in out if not g.is_empty], level


def cas_label_lines(union, regions):
    """Lines for curved labels: each region's boundary offset inwards by half the wide
    band. On the extremity that is the middle of the wide band; at a level change it
    runs just inside the narrow band, so the labels on either side face each other.
    Regions too small for a line of LABEL_MIN_M get a point (horizontal label)."""
    w = WIDE_MM * M_PER_MM
    lines, points = [], []
    for a, r in regions:
        key = a["label"]
        text = {"label": key, "name": short_name(a["name"]),
                "cls": (a["classes"] or "").split(",")[0],
                "limits": key.split(" ", 1)[1] if " " in key else key}
        mid = r.buffer(-w / 2, join_style="round")
        got = [l for l in _lines(mid.boundary) if l.length >= LABEL_MIN_M]
        if got:
            lines += [(text, l) for l in got]
        elif r.area > 4e6:  # 2 km x 2 km: room for a horizontal label
            points.append((text, r.representative_point()))
    return lines, points


def sfc_tint(regions, atz_visible):
    """Union of surface-based CAS regions and visible ATZs (EPSG:27700)."""
    parts = [r for a, r in regions if a["lower"] == "SFC"] + list(atz_visible)
    return _clean(unary_union(parts)) if parts else Polygon()


def inside_band(p, mm=PRD_MM):
    return _clean(p.difference(p.buffer(-mm * M_PER_MM, join_style="mitre")))


NESTED_RATIO = 0.98   # smaller than this fraction of a containing area: nested


def prd_bands(areas):
    """Hatched inside bands of P/R/D areas (EPSG:27700), without the doubled hatching
    where areas meet (organiser, Phase 3 round 1): adjoining and overlapping areas
    share one band along the outside of their union. An area wholly inside a larger
    one keeps its own band, so that it still reads as an area. Every area keeps its
    own boundary line (airspace layer). Returns [(attrs, Polygon)]."""
    near = [p.buffer(SNAP_M) for p in areas]
    nested = [i for i, p in enumerate(areas)
              if any(i != j and p.area < NESTED_RATIO * q.area and p.within(near[j])
                     for j, q in enumerate(areas))]
    outer = [near[i] for i in range(len(areas)) if i not in nested]
    parts = []
    if outer:
        parts.append(inside_band(unary_union(outer).buffer(-SNAP_M, join_style="mitre")))
    parts += [inside_band(areas[i]) for i in nested]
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
    prd = prd_bands([to_m(p) for a, p in airspace_rows
                     if a["layer"] in ("danger", "restricted", "prohibited")])
    matz = unary_union([to_m(p).buffer(1.0) for _, p in matz_rows]).buffer(-1.0)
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
        "cas_label_line": ("Line", [(a, to_ll(l)) for a, l in lines], label_schema),
        "cas_label_point": ("Point", [(a, to_ll(p)) for a, p in points], label_schema),
        "sfc_tint": ("Polygon", [({}, to_ll(tint))], {}),
        "prd_band": ("Polygon", [(a, to_ll(g)) for a, g in prd], {"nested": int}),
        "matz_union": ("Polygon", [({"n": len(_polys(matz))}, to_ll(p)) for p in _polys(matz)],
                       {"n": int}),
    }
    report = {"cas_regions": len(regions), "level_change_km": round(level.length / 1000),
              "cas_label_lines": len(lines), "cas_label_points": len(points),
              "cas_without_region": no_region}
    return layers, report
