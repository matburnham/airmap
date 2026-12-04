"""Coast-following airspace boundaries (PLAN 5.6 trap 2).

Some boundaries say "then along the coastline" at a vertex, but the data holds only
a straight chord to the next vertex. The chord is replaced by the coast between the
two vertices, taken from the same Zoomstack `land` polygons as the drawn coastline,
so the airspace edge sits on the printed coast.

Rule: find the land ring nearest to both vertices; take the shorter way round it
between their projections. If the vertices are not near one ring, or the path is
implausibly long against the chord (an estuary or a different island), the chord is
kept and the case is reported for a reviewed override (OVERRIDES, by airspace name
and vertex).
"""
import re

from pyproj import Transformer
from shapely.geometry import LineString, Point, box
from shapely.ops import substring, unary_union

from airmap.build.candidates import ZS
from airmap.build.gio import read

COAST_NOTE = re.compile(r"\b(coast|coastline)\b", re.I)
NEAR_M = 1000.0       # vertex to coast
MAX_RATIO = 4.0       # coast path / chord
MAX_EXTRA_M = 3000.0
SIMPLIFY_M = 10.0     # as the drawn land (airmap.build.candidates.zs_land)

TO_BNG = Transformer.from_crs("EPSG:4326", "EPSG:27700", always_xy=True)
TO_LL = Transformer.from_crs("EPSG:27700", "EPSG:4326", always_xy=True)

# Reviewed replacement paths (lon, lat), keyed by (airspace name, vertex note prefix).
OVERRIDES = {}


def _rings(geom):
    for poly in getattr(geom, "geoms", [geom]):
        yield poly.exterior
        yield from poly.interiors


def _walk(ring, dp, dq):
    """Coordinates along a closed ring from distance dp to dq, both ways round."""
    L = ring.length
    line = LineString(ring.coords)
    def fwd(a, b):
        if b >= a:
            return list(substring(line, a, b).coords)
        return list(substring(line, a, L).coords) + list(substring(line, 0, b).coords)[1:]
    f = fwd(dp, dq)
    b = fwd(dq, dp)[::-1]
    return f, b


class CoastFixer:
    """Callable for airmap.aero.aixm.ring(chord=...). Records every case in .report."""

    def __init__(self, airspace_name):
        self.name = airspace_name
        self.report = []

    def __call__(self, si, sj, v, qv):
        if not COAST_NOTE.search(v.note):
            return None
        case = {"airspace": self.name, "note": v.note, "from": (v.lon, v.lat),
                "to": (qv.lon, qv.lat) if qv else None}
        self.report.append(case)
        key = (self.name, v.note[:40])
        if key in OVERRIDES:
            case["status"] = "override"
            return [(v.lon, v.lat), *OVERRIDES[key]]
        if qv is None:
            case["status"] = "chord kept: next vertex is an arc"
            return None
        p = Point(*TO_BNG.transform(v.lon, v.lat))
        q = Point(*TO_BNG.transform(qv.lon, qv.lat))
        chord = p.distance(q)
        pad = max(5000.0, chord)
        b = (min(p.x, q.x) - pad, min(p.y, q.y) - pad, max(p.x, q.x) + pad, max(p.y, q.y) + pad)
        best = None
        # Zoomstack land comes in tile-sized pieces: dissolve them so the coast is
        # one ring per landmass.
        frame = box(*b)
        land = unary_union([g for _, g in read(ZS, "land", b)]).intersection(frame)
        if not land.is_empty:
            for r in _rings(land):
                d = max(r.distance(p), r.distance(q))
                if best is None or d < best[0]:
                    best = (d, r)
        if best is None or best[0] > NEAR_M:
            case["status"] = f"chord kept: vertices not on one coast ({best and best[0]:.0f} m)"
            return None
        ring = best[1]
        f, bwd = _walk(ring, ring.project(p), ring.project(q))
        # A way round that touches the search frame is following the cut edge of the
        # land patch, not the coast.
        ways = [LineString(w) for w in (f, bwd)
                if LineString(w).distance(frame.exterior) > 1.0]
        if not ways:
            case["status"] = "chord kept: no coast path inside the search area"
            return None
        path = min(ways, key=lambda l: l.length)
        case.update(chord_m=round(chord), coast_m=round(path.length), off_m=round(best[0]))
        if path.length > MAX_RATIO * chord + MAX_EXTRA_M:
            case["status"] = "chord kept: coast path implausibly long"
            return None
        path = path.simplify(SIMPLIFY_M)
        case["status"] = "coast"
        coords = [TO_LL.transform(x, y) for x, y in path.coords]
        # Start exactly at the published vertex; the next vertex follows in the ring.
        return [(v.lon, v.lat), *coords[1:-1]]
