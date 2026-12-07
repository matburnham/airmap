"""AIXM 5.1 airspace parser (PLAN 2.4, 5.6).

Reads the NATS AIP dataset and yields one record per Airspace with its polygon in
EPSG:4326 (lon, lat). Geometry rules, each checked against the 2026-11-26 file:

- GeodesicString: geodesics on WGS84 between vertices, densified.
- LineStringSegment: a parallel of latitude ("following the line of latitude to"):
  straight in lat/lon, densified linearly (trap 3).
- ArcByCenterPoint: startAngle/endAngle are true bearings from the centre (checked:
  all 835 arcs start and end within 0.5 deg of their neighbouring vertices); the arc
  sweeps end - start literally, so signs and values beyond +-180 matter (e.g.
  Portland ATZ -91.9 -> 255.2, Lee-on-Solent ATZ 20.6 -> -247.1).
- CircleByCenterPoint: full circle.
Radii in [nmi_i], m or [ft_i]. Anything else is reported (airmap.issues): the airspace
is drawn if its shape can still be made, and listed as not drawn otherwise.

Vertex notes are kept: "then along the coastline" and similar mark a chord that
should follow the coast (trap 2, fixed in airmap.aero.coast).
"""
import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

from pyproj import Geod
from shapely.geometry import Polygon

from airmap.issues import Pending, flag
from airmap.paths import SRC

NS = {"aixm": "http://www.aixm.aero/schema/5.1", "gml": "http://www.opengis.net/gml/3.2"}
A = "{%s}" % NS["aixm"]
GML = "{%s}" % NS["gml"]
GEOD = Geod(ellps="WGS84")
RADIUS_M = {"[nmi_i]": 1852.0, "m": 1.0, "[ft_i]": 0.3048}
STEP_M = 1000.0      # geodesic densification
STEP_DEG = 2.0       # arc and circle densification
LAT_STEP_DEG = 0.01  # parallel densification (longitude step)


class AixmError(ValueError):
    pass


@dataclass
class Limit:
    value: float
    uom: str   # FT or FL
    ref: str   # SFC, MSL or STD

    @property
    def text(self):
        if self.uom == "FL":
            return f"FL{int(self.value)}"
        if self.ref == "SFC" and self.value == 0:
            return "SFC"
        return f"{int(self.value)} ft {'AGL' if self.ref == 'SFC' else 'ALT'}"


@dataclass
class Vertex:
    lon: float
    lat: float
    note: str = ""


@dataclass
class Segment:
    kind: str                  # geodesic, parallel, arc, circle
    vertices: list             # Vertex list (geodesic, parallel); [centre] for arc/circle
    radius_m: float = 0.0
    start: float = 0.0
    end: float = 0.0


@dataclass
class Airspace:
    uuid: str
    type: str
    local_type: str
    designator: str
    name: str
    classes: list
    activities: list
    lower: Limit
    upper: Limit
    minimum: Limit = None
    notes: list = field(default_factory=list)
    segments: list = field(default_factory=list)   # None: the shape could not be read
    activation: list = field(default_factory=list)  # AirspaceActivation note texts
    # What parse did not understand about this airspace (airmap.issues.Issue list). The
    # build decides whether it matters: only for an airspace that reaches a sheet.
    problems: list = field(default_factory=list)
    bbox: tuple = None   # lon/lat bounds of any vertex that could be read

    @property
    def key(self):
        return (self.type, self.local_type, "|".join(self.activities))


def source():
    return sorted((SRC / "nats").glob("EG_AIP_DS_*_XML/EG_AIP_DS_FULL_*.xml"))[-1]


def _text(el, path):
    e = el.find(path, NS)
    if e is None or e.get("{http://www.w3.org/2001/XMLSchema-instance}nil") == "true":
        return ""
    return (e.text or "").strip()


def _limit(vol, name):
    e = vol.find(f"aixm:{name}Limit", NS)
    if e is None or e.text is None:
        return None
    uom = e.get("uom")
    ref = _text(vol, f"aixm:{name}LimitReference")
    if uom not in ("FT", "FL") or ref not in ("SFC", "MSL", "STD"):
        raise AixmError(f"unexpected {name} limit {e.text} {uom} {ref}")
    return Limit(float(e.text), uom, ref)


def _pos(p):
    lat, lon = map(float, p.find("gml:pos", NS).text.split()[:2])  # EPSG:4326 lat/lon
    return lon, lat


def _vertices(seg):
    out = []
    for p in seg.iterfind("gml:pointProperty/aixm:Point", NS):
        lon, lat = _pos(p)
        note = " ".join((n.text or "").strip() for n in p.iterfind(".//aixm:note", NS))
        out.append(Vertex(lon, lat, note))
    return out


def _segment(seg):
    tag = seg.tag[len(GML):]
    if tag in ("GeodesicString", "LineStringSegment"):
        return Segment("geodesic" if tag == "GeodesicString" else "parallel", _vertices(seg))
    if tag in ("ArcByCenterPoint", "CircleByCenterPoint"):
        r = seg.find("gml:radius", NS)
        if r.get("uom") not in RADIUS_M:
            raise AixmError(f"unexpected radius unit {r.get('uom')}")
        centre = _vertices(seg)
        radius = float(r.text) * RADIUS_M[r.get("uom")]
        if tag == "CircleByCenterPoint":
            return Segment("circle", centre, radius)
        for a in ("startAngle", "endAngle"):
            if seg.find(f"gml:{a}", NS).get("uom") != "deg":
                raise AixmError("arc angle not in degrees")
        return Segment("arc", centre, radius, float(seg.findtext("gml:startAngle", "", NS)),
                       float(seg.findtext("gml:endAngle", "", NS)))
    raise AixmError(f"unrecognised geometry primitive {tag}")


def _rough_bounds(vol):
    """Lon/lat bounds of every position that can be read in a volume, or None."""
    lats, lons = [], []
    for e in vol.iterfind(".//gml:pos", NS):
        try:
            lat, lon = map(float, (e.text or "").split()[:2])
        except ValueError:
            continue
        lats.append(lat)
        lons.append(lon)
    for e in vol.iterfind(".//gml:posList", NS):
        try:
            nums = [float(v) for v in (e.text or "").split()]
        except ValueError:
            continue
        lats += nums[0::2]
        lons += nums[1::2]
    return (min(lons), min(lats), max(lons), max(lats)) if lats else None


def _checked_limit(vol, which, issues, name):
    try:
        return _limit(vol, which)
    except ValueError as e:
        flag(issues, e, "AIXM", name, f"drawn if possible; its {which} limit prints as '?'")
        return Limit(0.0, "?", "?")


def _airspace(el, ts, vol, issues, name):
    notes = [(_text(n, "aixm:purpose"), " ".join((t.text or "").strip()
              for t in n.iterfind(".//aixm:note", NS)))
             for n in ts.findall("aixm:annotation/aixm:Note", NS)]
    if vol.find(".//gml:interior", NS) is not None:
        flag(issues, AixmError(f"{name}: interior ring"), "AIXM", name,
             "outline drawn without the hole: SHAPE WRONG there")
    try:
        segs = [_segment(s) for s in vol.iterfind(
            "aixm:horizontalProjection//gml:exterior//gml:segments/*", NS)]
    except (ValueError, AttributeError, KeyError, IndexError, TypeError) as e:
        flag(issues, e, "AIXM", name, "NOT DRAWN: shape not understood")
        segs = None
    return Airspace(
        uuid=_text(el, "gml:identifier"),
        type=_text(ts, "aixm:type"),
        local_type=_text(ts, "aixm:localType"),
        designator=_text(ts, "aixm:designator"),
        name=_text(ts, "aixm:name"),
        classes=[c.text for c in ts.iterfind(".//aixm:classification", NS) if c.text],
        activities=sorted({a.text for a in ts.iterfind(".//aixm:activity", NS) if a.text}),
        lower=_checked_limit(vol, "lower", issues, name),
        upper=_checked_limit(vol, "upper", issues, name),
        minimum=_checked_limit(vol, "minimum", issues, name),
        notes=notes, segments=segs, bbox=_rough_bounds(vol),
        activation=[" ".join((t.text or "").strip() for t in n.iterfind(".//aixm:note", NS))
                    for n in ts.findall("aixm:activation/aixm:AirspaceActivation/"
                                        "aixm:annotation/aixm:Note", NS)])


def parse(path=None, issues=None):
    """Yield every Airspace in the file (one per volume). What is not understood is kept
    on the airspace (`problems`), not in `issues`, which hears only of what cannot be
    placed. An airspace whose shape cannot be read has segments=None."""
    for _, el in ET.iterparse(path or source(), events=("end",)):
        if el.tag != A + "Airspace":
            continue
        ts = el.find("aixm:timeSlice/aixm:AirspaceTimeSlice", NS)
        name = _text(ts, "aixm:name")
        vols = ts.findall(".//aixm:AirspaceVolume", NS)
        if not vols:
            flag(issues, AixmError(f"{name}: no volumes"), "AIXM", name, "NOT DRAWN")
        for vol in vols:
            pending = None if issues is None else Pending()
            if len(vols) != 1:
                flag(pending, AixmError(f"{len(vols)} volumes"), "AIXM", name,
                     "each volume drawn as a separate airspace")
            try:
                a = _airspace(el, ts, vol, pending, name)
            except (ValueError, AttributeError, KeyError, IndexError, TypeError) as e:
                flag(issues, e, "AIXM", name, "NOT DRAWN: shape not understood")
                continue
            a.problems = pending.items if pending is not None else []
            yield a
        el.clear()


# --- geometry -----------------------------------------------------------------

def _geodesic(p, q):
    _, _, dist = GEOD.inv(p[0], p[1], q[0], q[1])
    n = int(dist // STEP_M)
    mids = GEOD.npts(p[0], p[1], q[0], q[1], n) if n > 0 else []
    return [p, *mids]


def _parallel(p, q):
    n = max(1, int(abs(q[0] - p[0]) / LAT_STEP_DEG))
    return [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n)]


def _sweep(c, r, a0, a1):
    n = max(2, int(math.ceil(abs(a1 - a0) / STEP_DEG)))
    out = []
    for i in range(n + 1):
        az = a0 + (a1 - a0) * i / n
        lon, lat, _ = GEOD.fwd(c.lon, c.lat, az, r)
        out.append((lon, lat))
    return out


SNAP_M = 300.0


def _end_vertex(seg, last):
    if seg.kind in ("geodesic", "parallel") and seg.vertices:
        v = seg.vertices[-1 if last else 0]
        return (v.lon, v.lat)
    return None


def _snap(p, v, issues=None, name=""):
    _, _, d = GEOD.inv(p[0], p[1], v[0], v[1])
    if d > SNAP_M:
        flag(issues, AixmError(f"arc end {d:.0f} m from its neighbouring vertex"),
             "AIXM", name, "drawn with the arc as computed: SHAPE MAY BE WRONG")
        return p
    return v


def ring(segments, chord=None, issues=None, name=""):
    """Exterior ring as (lon, lat) tuples. `chord(i, j, p, q)` may return a list of
    points replacing the straight edge from vertex p to vertex q (coast fix); i and j
    index the segments holding p and q."""
    # Flatten to a vertex sequence with per-edge kind, so edges that cross segment
    # boundaries (last vertex of one segment to the first of the next) are drawn too.
    pts = []  # (point, kind_of_edge_from_here, vertex or None, segment index)
    for si, s in enumerate(segments):
        if s.kind == "circle":
            if len(segments) != 1:
                raise AixmError("circle mixed with other segments")
            return _sweep(s.vertices[0], s.radius_m, 0, 360)[:-1]
        if s.kind == "arc":
            arc = _sweep(s.vertices[0], s.radius_m, s.start, s.end)
            # Snap the computed ends to the published neighbouring vertices: the angles
            # are rounded, so the ends land up to ~130 m off and leave a kink.
            prev = _end_vertex(segments[si - 1], last=True)
            nxt = _end_vertex(segments[(si + 1) % len(segments)], last=False)
            if prev is not None:
                arc[0] = _snap(arc[0], prev, issues, name)
            if nxt is not None:
                arc[-1] = _snap(arc[-1], nxt, issues, name)
            pts += [(p, "arcpt", None, si) for p in arc]
        else:
            # The edge from a segment's last vertex to the next segment's first is not
            # part of either segment: draw it as a geodesic. (In 2026-11-26 such edges
            # have length only where a coast or river note makes them a chord.)
            pts += [((v.lon, v.lat), s.kind if k < len(s.vertices) - 1 else "join", v, si)
                    for k, v in enumerate(s.vertices)]
    out = []
    n = len(pts)
    for k in range(n):
        p, kind, v, si = pts[k]
        q, _, qv, sj = pts[(k + 1) % n]
        if chord and v is not None and v.note:
            rep = chord(si, sj, v, qv)
            if rep is not None:
                out += rep
                continue
        if kind == "parallel" or (v is not None and "line of latitude" in v.note
                                  and abs(q[1] - p[1]) < 1e-6):
            # A vertex note "following the line of latitude" is honoured even inside a
            # GeodesicString (one case, Raasay, 2026-11-26).
            out += _parallel(p, q)
        else:  # geodesic, segment join, or arc point (arc already dense)
            out += _geodesic(p, q)
    # Drop consecutive near-duplicates (segment joins repeat a vertex).
    clean = [out[0]]
    for p in out[1:]:
        if abs(p[0] - clean[-1][0]) > 1e-7 or abs(p[1] - clean[-1][1]) > 1e-7:
            clean.append(p)
    if len(clean) > 1 and clean[0] == clean[-1]:
        clean.pop()
    return clean


def polygon(a, chord=None, repairs=None, issues=None):
    """Shapely polygon for an Airspace. An invalid ring (e.g. a coast walk touching
    the published boundary) is repaired by keeping its largest part; the area lost is
    appended to `repairs` so the build report shows it."""
    poly = Polygon(ring(a.segments, chord, issues, a.name))
    if not poly.is_valid:
        from shapely.validation import make_valid
        fixed = make_valid(poly)
        polys = [g for g in getattr(fixed, "geoms", [fixed]) if g.geom_type == "Polygon"]
        poly = max(polys, key=lambda g: g.area)
        if repairs is not None:
            lost = sum(geodesic_area_km2(g) for g in polys) - geodesic_area_km2(poly)
            repairs.append({"airspace": a.name.strip(), "parts_dropped": len(polys) - 1,
                            "km2_dropped": round(lost, 4)})
    return poly


def geodesic_area_km2(poly):
    return abs(GEOD.geometry_area_perimeter(poly)[0]) / 1e6
