"""Generalisation recipes for 1:250,000 (PLAN 5.8). Distances in metres, metric CRS.

At 1:250,000, 0.1 mm on paper is 25 m and 1 mm^2 is 0.0625 km^2.
"""
from shapely import (LineString, MultiLineString, MultiPolygon, Polygon, line_merge,
                     make_valid, set_precision, unary_union)
from shapely.geometry import box

MM = 250.0           # metres per paper millimetre
MM2 = MM * MM        # square metres per paper mm^2


def polygons(geom):
    """Polygon parts of any geometry."""
    if geom is None or geom.is_empty:
        return []
    if isinstance(geom, Polygon):
        return [geom]
    if hasattr(geom, "geoms"):
        return [p for g in geom.geoms for p in polygons(g)]
    return []


def lines(geom):
    if geom is None or geom.is_empty:
        return []
    if isinstance(geom, LineString):
        return [geom]
    if hasattr(geom, "geoms"):
        return [p for g in geom.geoms for p in lines(g)]
    return []


def fill_holes(poly, min_hole):
    keep = [r for r in poly.interiors if Polygon(r).area >= min_hole]
    return Polygon(poly.exterior, keep)


def area_recipe(geoms, close=0.0, min_area=0.0, min_hole=0.0, simplify=0.0, clip=None,
                smooth=0):
    """Union; close gaps (buffer out then in); drop small parts and holes; simplify.

    Returns a list of polygons.
    """
    g = unary_union([make_valid(x) for x in geoms])
    if close:
        g = g.buffer(close, quad_segs=4).buffer(-close, quad_segs=4)
    parts = [fill_holes(p, min_hole) for p in polygons(g) if p.area >= min_area]
    if simplify:
        parts = [p.simplify(simplify, preserve_topology=True) for p in parts]
    if smooth:
        parts = [chaikin_polygon(p, smooth) for p in parts]
    if clip is not None:
        parts = [q for p in parts for q in polygons(p.intersection(clip))]
    return [p for p in parts if p.is_valid and not p.is_empty]


def chaikin_coords(coords, n, closed):
    pts = list(coords)
    for _ in range(n):
        if closed:
            pts = pts[:-1]
            new = []
            for i in range(len(pts)):
                a, b = pts[i], pts[(i + 1) % len(pts)]
                new += [(0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]),
                        (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])]
            pts = new + [new[0]]
        else:
            new = [pts[0]]
            for a, b in zip(pts[:-1], pts[1:]):
                new += [(0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]),
                        (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])]
            pts = new + [pts[-1]]
    return pts


def chaikin_polygon(p, n=2):
    if len(p.exterior.coords) < 4:
        return p
    ext = chaikin_coords(p.exterior.coords, n, True)
    holes = [chaikin_coords(r.coords, n, True) for r in p.interiors if len(r.coords) >= 4]
    q = Polygon(ext, holes)
    return q if q.is_valid else make_valid(q)


def chaikin_line(l, n=2):
    if len(l.coords) < 3:
        return l
    closed = l.is_closed
    return LineString(chaikin_coords(l.coords, n, closed))


def line_recipe(geoms, simplify=0.0, smooth=0, min_length=0.0, merge=True, clip=None,
                drop_closed_below=0.0):
    """Merge, simplify, smooth lines; drop short pieces and small closed loops."""
    ls = [l for g in geoms for l in lines(g)]
    if merge and ls:
        ls = lines(line_merge(MultiLineString(ls)))
    out = []
    for l in ls:
        if simplify:
            l = l.simplify(simplify, preserve_topology=False)
        if smooth:
            l = chaikin_line(l, smooth)
        if l.length < min_length:
            continue
        if drop_closed_below and l.is_closed and l.length < drop_closed_below:
            continue
        if clip is not None:
            out += lines(l.intersection(clip))
        else:
            out.append(l)
    return out
