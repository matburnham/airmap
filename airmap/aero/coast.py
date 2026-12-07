"""Coast-following airspace boundaries (PLAN 5.6 trap 2).

Some boundaries say "then along the coastline" at a vertex, but the data holds only
a straight chord to the next vertex. The chord is replaced by the coast between the
two vertices, taken from the same Zoomstack `land` polygons as the drawn coastline,
so the airspace edge sits on the printed coast.

General rules (no airspace is traced by hand):
- Both vertices near one coast ring: walk the ring between them. Where both ways round
  are possible (an island) a compass word in the note ("the east coast of ...")
  chooses the side; otherwise the shorter way is taken.
- Vertices on different land masses ("the east coast of Raasay and Rona"): walk the
  first to its narrowest crossing to the second, cross, and walk on.
- A path much longer than the chord (an inlet followed literally, as the chart does:
  organiser, 2026-12-04) is used and listed for checking.
- If none of this works the chord is kept and the airspace is reported.
"""
import re

import yaml
from pyproj import Transformer
from shapely.geometry import LineString, Point, box
from shapely.ops import nearest_points, substring, unary_union

from airmap.build.candidates import ZS
from airmap.build.gio import read
from airmap.paths import ROOT

COAST_NOTE = re.compile(r"\b(coast|coastline)\b", re.I)
# Any other "then along the <feature>" (e.g. "then along the river", Ballykinler, NI)
# keeps the chord and is listed in the report: only coasts are walked.
ALONG_NOTE = re.compile(r"\balong the\b(?!\s+line of latitude)", re.I)
COMPASS = re.compile(r"\b(north|south|east|west)(?:ern)?\s+coast", re.I)
VECTORS = {"north": (0, 1), "south": (0, -1), "east": (1, 0), "west": (-1, 0)}
NEAR_M = 1000.0       # vertex to coast
LONG_RATIO = 4.0      # coast path / chord beyond which the path is listed for checking
LONG_EXTRA_M = 3000.0
MAX_RATIO = 20.0      # beyond this the walk has gone wrong: keep the chord
MAX_HOP_M = 5000.0    # widest sea crossing between two land masses
MIN_PAD_M = 20000.0   # land searched beyond the vertices
SIMPLIFY_M = 10.0     # as the drawn land (airmap.build.candidates.zs_land)

TO_BNG = Transformer.from_crs("EPSG:4326", "EPSG:27700", always_xy=True)
TO_LL = Transformer.from_crs("EPSG:27700", "EPSG:4326", always_xy=True)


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


def _along(ring, a, b, frame, direction):
    """The coast from point a to point b round one ring, or None."""
    if a.distance(b) < 1.0:
        return LineString([a, b])
    # A way round that touches the search frame is following the cut edge of the
    # land patch, not the coast.
    ways = [LineString(w) for w in _walk(ring, ring.project(a), ring.project(b))
            if len(w) > 1 and LineString(w).distance(frame.exterior) > 1.0]
    if not ways:
        return None
    if direction and len(ways) > 1:
        dx, dy = VECTORS[direction]
        def side(w):
            pts = [w.interpolate(i / 50, normalized=True) for i in range(51)]
            return sum(p.x * dx + p.y * dy for p in pts) / len(pts)
        return max(ways, key=side)
    return min(ways, key=lambda l: l.length)


def coast_path(land, p, q, frame, direction=None):
    """(path, sea crossing in metres) along `land` from p to q, or (None, reason)."""
    rings = list(_rings(land))
    if not rings:
        return None, "no land near the vertices"
    one = min(rings, key=lambda r: max(r.distance(p), r.distance(q)))
    off = max(one.distance(p), one.distance(q))
    if off <= NEAR_M:
        path = _along(one, p, q, frame, direction)
        return (path, 0.0) if path else (None, "no coast path inside the search area")
    first = min(rings, key=lambda r: r.distance(p))
    second = min(rings, key=lambda r: r.distance(q))
    if max(first.distance(p), second.distance(q)) > NEAR_M:
        return None, f"vertices not on a coast ({off:.0f} m)"
    a, b = nearest_points(first, second)
    if a.distance(b) > MAX_HOP_M:
        return None, f"vertices on land masses {a.distance(b):.0f} m apart"
    one, two = _along(first, p, a, frame, direction), _along(second, b, q, frame, direction)
    if one is None or two is None:
        return None, "no coast path inside the search area"
    return LineString([*one.coords, *two.coords]), a.distance(b)


class CoastFixer:
    """Callable for airmap.aero.aixm.ring(chord=...). Records every case in .report;
    a case with "check" set should be compared with the chart, and a status starting
    "chord kept" means the drawn shape is wrong there."""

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
        if qv is None:
            case["status"] = "chord kept: next vertex is an arc"
            return None
        p = Point(*TO_BNG.transform(v.lon, v.lat))
        q = Point(*TO_BNG.transform(qv.lon, qv.lat))
        chord = p.distance(q)
        pad = max(MIN_PAD_M, 2 * chord)
        b = (min(p.x, q.x) - pad, min(p.y, q.y) - pad, max(p.x, q.x) + pad, max(p.y, q.y) + pad)
        # Zoomstack land comes in tile-sized pieces: dissolve them so the coast is
        # one ring per landmass.
        frame = box(*b)
        land = unary_union([g for _, g in read(ZS, "land", b)]).intersection(frame)
        m = COMPASS.search(v.note)
        path, hop = coast_path(land, p, q, frame, m and m.group(1).lower()) \
            if not land.is_empty else (None, "no land near the vertices")
        if path is None:
            case["status"] = f"chord kept: {hop}"
            return None
        case.update(chord_m=round(chord), coast_m=round(path.length))
        if path.length > MAX_RATIO * chord + LONG_EXTRA_M:
            case["status"] = "chord kept: coast path implausibly long"
            return None
        checks = []
        if hop:
            checks.append(f"crosses {hop:.0f} m of sea between land masses")
        if path.length > LONG_RATIO * chord + LONG_EXTRA_M:
            checks.append("much longer than the chord")
        if checks:
            case["check"] = "; ".join(checks)
        path = path.simplify(SIMPLIFY_M)
        case["status"] = "coast"
        coords = [TO_LL.transform(x, y) for x, y in path.coords]
        # Start exactly at the published vertex; the next vertex follows in the ring.
        return [(v.lon, v.lat), *coords[1:-1]]


CHECKED_FILE = ROOT / "reference" / "coast_checked.yaml"
CHECKED_TOLERANCE_M = 200


def is_checked(case, entries=None):
    """True when a coast case has been compared with the chart by someone (an entry of
    reference/coast_checked.yaml for the same airspace and note, and a coast path of
    the length they saw, and a straight line between the vertices of the length they saw)."""
    if entries is None:
        entries = yaml.safe_load(CHECKED_FILE.read_text())["checked"]
    return any(e["airspace"].strip() == case["airspace"].strip() and e["note"] == case["note"]
               and abs(e["coast_m"] - case["coast_m"]) <= CHECKED_TOLERANCE_M
               and abs(e.get("chord_m", float("inf")) - case["chord_m"]) <= CHECKED_TOLERANCE_M
               for e in entries)
