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

An override is a hand trace: a list of legs, each a walk along the drawn coast with
the land on a stated side (no shortest-way guess), or a straight hop between islands.
"""
import re

from pyproj import Transformer
from shapely.geometry import LineString, Point, box
from shapely.geometry.polygon import orient
from shapely.ops import substring, unary_union

from airmap.build.candidates import ZS
from airmap.build.gio import read

COAST_NOTE = re.compile(r"\b(coast|coastline)\b", re.I)
# Any other "then along the <feature>" (e.g. "then along the river", Ballykinler, NI)
# keeps the chord and is listed in the report: only coasts are walked.
ALONG_NOTE = re.compile(r"\balong the\b(?!\s+line of latitude)", re.I)
NEAR_M = 1000.0       # vertex to coast
MAX_RATIO = 4.0       # coast path / chord
MAX_EXTRA_M = 3000.0
SIMPLIFY_M = 10.0     # as the drawn land (airmap.build.candidates.zs_land)

TO_BNG = Transformer.from_crs("EPSG:4326", "EPSG:27700", always_xy=True)
TO_LL = Transformer.from_crs("EPSG:27700", "EPSG:4326", always_xy=True)

# Reviewed hand traces, keyed by (airspace name, start of the vertex note). Each leg is
# (kind, to): kind "coast" walks the drawn coast with the land on the left (walking
# from the vertex towards `to`), "coast_right" with the land on the right, "line" is a
# straight hop; `to` is (lon, lat), or None for the next published vertex. Organiser
# to check against the current CAA chart (PLAN 7.3).
OVERRIDES = {
    # The boundary runs north up the east coast of Raasay, crosses Caol Rona at its
    # narrowest point, then up the east coast of Rona to the next vertex.
    ("RAASAY", "then along the east coast of Raasay and Rona"): [
        ("coast", (-5.99101, 57.50595)),
        ("line", (-5.98045, 57.51492)),
        ("coast", None),
    ],
    # The literal coast west from near Whiten Head into the Kyle of Durness: round
    # Loch Eriboll and Faraid Head (about 97 km against a 17.6 km chord).
    ("CAPE WRATH (SOUTH EAST)", "then along the coastline"): [
        ("coast", None),
    ],
}
LEG_PAD_M = 20000.0


def _oriented_rings(geom):
    """Rings with the land on the left when walked forwards."""
    for poly in getattr(geom, "geoms", [geom]):
        poly = orient(poly, 1.0)
        yield poly.exterior
        yield from poly.interiors


def _leg(a, b, land_left):
    """Coast path (BNG coords) from point a to point b with the land on one side."""
    bb = (min(a.x, b.x) - LEG_PAD_M, min(a.y, b.y) - LEG_PAD_M,
          max(a.x, b.x) + LEG_PAD_M, max(a.y, b.y) + LEG_PAD_M)
    frame = box(*bb)
    land = unary_union([g for _, g in read(ZS, "land", bb)]).intersection(frame)
    d, ring = min(((max(r.distance(a), r.distance(b)), r) for r in _oriented_rings(land)),
                  key=lambda t: t[0])
    if d > NEAR_M:
        raise ValueError(f"override leg ends are not on one coast ({d:.0f} m)")
    f, bwd = _walk(ring, ring.project(a), ring.project(b))
    path = LineString(f if land_left else bwd)
    if path.distance(frame.exterior) <= 1.0:
        raise ValueError("override leg runs off the search area")
    return list(path.simplify(SIMPLIFY_M).coords)


def _trace(legs, v, qv):
    pos = Point(*TO_BNG.transform(v.lon, v.lat))
    out = [(pos.x, pos.y)]
    for kind, to in legs:
        if to is None:
            if qv is None:
                raise ValueError("override ends at the next vertex, which is an arc")
            to = (qv.lon, qv.lat)
        nxt = Point(*TO_BNG.transform(*to))
        if kind == "line":
            out.append((nxt.x, nxt.y))
        else:
            out.extend(_leg(pos, nxt, kind == "coast")[1:])
        pos = nxt
    return out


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
            if ALONG_NOTE.search(v.note):
                self.report.append({"airspace": self.name, "note": v.note,
                                    "from": (v.lon, v.lat),
                                    "to": (qv.lon, qv.lat) if qv else None,
                                    "status": "chord kept: follows a feature other than "
                                              "the coast"})
            return None
        case = {"airspace": self.name, "note": v.note, "from": (v.lon, v.lat),
                "to": (qv.lon, qv.lat) if qv else None}
        self.report.append(case)
        legs = next((l for (n, note), l in OVERRIDES.items()
                     if n == self.name and v.note.startswith(note)), None)
        if legs is not None:
            path = LineString(_trace(legs, v, qv))
            q = qv and Point(*TO_BNG.transform(qv.lon, qv.lat))
            case.update(status="hand trace (override)", coast_m=round(path.length),
                        chord_m=round(Point(path.coords[0]).distance(q)) if q else None)
            coords = [TO_LL.transform(x, y) for x, y in path.coords]
            return [(v.lon, v.lat), *coords[1:-1]]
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
            case["status"] = ("chord kept: no land near the vertices" if best is None else
                              f"chord kept: vertices not on one coast ({best[0]:.0f} m)")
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
