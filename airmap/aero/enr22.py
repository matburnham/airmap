"""MATZ from AIP ENR 2.2 para 2.4 (PLAN 6.1; not in the AIXM).

Each row gives the mid-point of the longest runway, the core radius and limits, and up
to two stubs as "heading to AD / length / limits". A stub is 4 NM wide (2 NM either
side of the centre-line), projected outward from the core along the reciprocal of the
heading, from the core edge to core radius + length. Exceptions described only in the
Remarks column are in reference/matz_overrides.yaml (reviewed).

Output parts carry their own limits (core from the surface, stubs from 1000 ft AAL),
so the chart can draw the outline of the union and the core/stub division.
"""
import html
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from pyproj import Geod, Transformer
from shapely.affinity import rotate, translate
from shapely.geometry import Point, Polygon, box
from shapely.ops import transform, unary_union

from airmap.issues import around, flag
from airmap.paths import CACHE, ROOT

NM = 1852.0
STUB_HALF_WIDTH_NM = 2.0
OVERRIDES = ROOT / "reference" / "matz_overrides.yaml"
EXPECTED_ROWS = 27


class Enr22Error(ValueError):
    pass


@dataclass
class Stub:
    heading: float      # deg T, inbound to the aerodrome
    length_nm: float
    upper_ft: int
    lower_ft: int       # 0 = surface


@dataclass
class Matz:
    name: str
    lat: float
    lon: float
    elevation_ft: int
    radius_nm: float
    upper_ft: int
    lower_ft: int
    stubs: list = field(default_factory=list)
    remark: str = ""
    override: dict = None


def source():
    pages = sorted((CACHE / "nats" / "aip_html").glob("*-AIRAC/EG-ENR-2.2-en-GB.html"))
    if not pages:
        raise Enr22Error("ENR 2.2 page not fetched (bin/airmap fetch --only nats)")
    return pages[-1]


def _cells(row):
    out = []
    for c in re.findall(r"<t[dh]\b.*?</t[dh]>", row, re.S):
        t = re.sub(r"<br\s*/?>", " / ", c)
        t = re.sub(r"<[^>]+>", "", t)
        out.append(re.sub(r"\s+", " ", html.unescape(t)).strip())
    return out


def _dms(d, hemi, deg_digits):
    deg = int(d[:deg_digits])
    mi = int(d[deg_digits:deg_digits + 2])
    se = float(d[deg_digits + 2:])
    v = deg + mi / 60 + se / 3600
    return -v if hemi in "SW" else v


POS = re.compile(r"(\d{6}(?:\.\d+)?)([NS])\s*(\d{7}(?:\.\d+)?)([EW])")
UPPER = re.compile(r"Upper Limit:\s*(\d+)\s*FT", re.I)
LOWER = re.compile(r"Lower Limit:\s*(SFC|\d+)", re.I)
STUB = re.compile(r"^(\d{3})\s*/?\s*(\d+(?:\.\d+)?)\s*NM")


def _limits(text):
    up, lo = UPPER.search(text), LOWER.search(text)
    if not up or not lo:
        raise Enr22Error(f"limits not found in {text!r}")
    return int(up.group(1)), 0 if lo.group(1).upper() == "SFC" else int(lo.group(1))


MATZ_REACH_KM = 40   # a MATZ, with its stubs, reaches less than this from the aerodrome


def _row_bbox(m):
    try:
        return around(_dms(m.group(3), m.group(4), 3), _dms(m.group(1), m.group(2), 2),
                      MATZ_REACH_KM)
    except (ValueError, IndexError):
        return None


def _row(c, m, overrides, issues):
    """One table row (its cells, position match) -> Matz."""
    name = c[0][:m.start()].strip(" /")
    lat, lon = _dms(m.group(1), m.group(2), 2), _dms(m.group(3), m.group(4), 3)
    remark = c[7] if c[7] not in ("—", "-") else ""
    ov = overrides.get(name)
    if ov is not None and not remark.startswith(ov["remark_starts"]):
        flag(issues, Enr22Error(f"{name}: remark changed; review "
                                "reference/matz_overrides.yaml"), "ENR 2.2", name,
             "drawn with the previously reviewed exception: SHAPE MAY BE WRONG",
             around(lon, lat, MATZ_REACH_KM), key=name)
    if ov is None and "non-standard" in remark.lower():
        # A shape described only in the remark would otherwise be drawn standard.
        flag(issues, Enr22Error(f"{name}: non-standard remark not reviewed; "
                                "add it to reference/matz_overrides.yaml"), "ENR 2.2", name,
             "drawn as a standard MATZ: SHAPE MAY BE WRONG", around(lon, lat, MATZ_REACH_KM), key=name)
    if "rectangle" in (ov or {}):
        return Matz(name, lat, lon, int(c[1]), ov["core_radius"], ov["limits"]["upper"],
                    ov["limits"]["core_lower"], [], remark, ov)
    rad = re.search(r"Radius:\s*(\d+(?:\.\d+)?)\s*NM", c[2])
    if not rad:
        raise Enr22Error(f"{name}: core radius not found in {c[2]!r}")
    up, lo = _limits(c[2])
    stubs = []
    for cell in (c[3], c[4]):
        if cell in ("—", "-", ""):
            continue
        try:
            sm = STUB.match(cell)
            if not sm:
                raise Enr22Error(f"{name}: stub not understood: {cell!r}")
            su, sl = _limits(cell)
        except Enr22Error as e:
            flag(issues, e, "ENR 2.2", name, "STUB NOT DRAWN", around(lon, lat, MATZ_REACH_KM),
                 key=name)
            continue
        stubs.append(Stub(float(sm.group(1)), float(sm.group(2)), su, sl))
    return Matz(name, lat, lon, int(c[1]), float(rad.group(1)), up, lo, stubs, remark, ov)


def _is_header(row, cells):
    """A header row has <th> cells; the numbering row holds only column numbers."""
    return "<th" in row or all(not c or c.isdigit() for c in cells)


def parse(path=None, issues=None):
    s = Path(path or source()).read_text(encoding="utf-8")
    k = s.find("MATZ Participating Aerodromes")
    if k < 0:
        flag(issues, Enr22Error("para 2.4 table not found"), "ENR 2.2", "MATZ table",
             "NO MATZ IS DRAWN")
        return []
    rows = re.findall(r"<tr\b.*?</tr>", s[k:s.find("</table>", k)], re.S)
    overrides = yaml.safe_load(OVERRIDES.read_text())
    out = []
    for r in rows:
        c = _cells(r)
        if _is_header(r, c):
            continue
        m = POS.search(c[0]) if c else None
        if len(c) < 8 or not m:
            # Not a header, so a MATZ whose row this code cannot read (a changed position
            # format, a merged cell): never skip it silently.
            flag(issues, Enr22Error("row not understood: "
                                    f"{len(c)} cells, position {'found' if m else 'not found'}"),
                 "ENR 2.2", (c[0][:40] if c and c[0] else "unnamed row"), "MATZ NOT DRAWN")
            continue
        name = c[0][:m.start()].strip(" /")
        try:
            out.append(_row(c, m, overrides, issues))
        except ValueError as e:
            flag(issues, e, "ENR 2.2", name, "MATZ NOT DRAWN", _row_bbox(m), key=name)
    if len(out) != EXPECTED_ROWS:
        flag(issues, Enr22Error(f"{len(out)} MATZ rows, expected {EXPECTED_ROWS}: review "
                                "the table"), "ENR 2.2", "MATZ table",
             "the rows understood are drawn: compare the table; an item MAY BE MISSING")
    missing = set(overrides) - {z.name for z in out}
    for name in sorted(missing):
        flag(issues, Enr22Error(f"overrides for unknown MATZ: {name}"), "ENR 2.2", name,
             "the reviewed exception is not applied", key=name)
    return out


_GEOD = Geod(ellps="WGS84")
# On 2026-11-26, 25 of 27 MATZ centres are within 250 m of their aerodrome; the furthest are Middle
# Wallop (947 m) and Leuchars (1,480 m). 2 km warns on none of them and on a wrong digit (1.2 to 7 km
# and more). A centre wrong by under 2 km passes: the only check of a MATZ centre (SAFETY_FIXES_4).
MATZ_CENTRE_KM = 2


def _fold(name):
    return re.sub(r"[^A-Z]", "", name.upper())


def check_centres(zones, ads, issues):
    """Compare each MATZ centre with the aerodrome of the same name (from another source).
    Neither position is known to be right when they differ: the MATZ is drawn as published
    and the sheets at both places carry the warning."""
    by_name = {}
    for a in ads:
        by_name.setdefault(_fold(a.name), []).append(a)
    for z in zones:
        mine = by_name.get(_fold(z.name))
        here = around(z.lon, z.lat, MATZ_REACH_KM)
        if not mine:
            problem, where = (f"no aerodrome named {z.name} in the aerodrome list: "
                              "centre not checked"), here
        else:
            a = min(mine, key=lambda a: _km(z.lon, z.lat, a.lon, a.lat))
            d = _km(z.lon, z.lat, a.lon, a.lat)
            if d <= MATZ_CENTRE_KM:
                continue
            problem = f"centre {d:.0f} km from {a.name}"
            there = around(a.lon, a.lat, MATZ_REACH_KM)
            where = (min(here[0], there[0]), min(here[1], there[1]),
                     max(here[2], there[2]), max(here[3], there[3]))
        issues.add("ENR 2.2", z.name, problem,
                   "drawn at the published centre: POSITION MAY BE WRONG", where, key=z.name)


def _km(lon1, lat1, lon2, lat2):
    _, _, m = _GEOD.inv(lon1, lat1, lon2, lat2)
    return m / 1000


# --- geometry -----------------------------------------------------------------

def _local(z):
    """Azimuthal equidistant projection centred on the aerodrome (metres)."""
    proj = f"+proj=aeqd +lat_0={z.lat} +lon_0={z.lon} +ellps=WGS84 +units=m"
    fwd = Transformer.from_crs("EPSG:4326", proj, always_xy=True)
    inv = Transformer.from_crs(proj, "EPSG:4326", always_xy=True)
    return fwd, inv


def _bearing_rect(bearing, near, far, left, right):
    """Rectangle along `bearing` (deg T) from `near` to `far` metres from the origin,
    `left`/`right` metres either side (looking outward along the bearing)."""
    r = box(near, -right, far, left)            # along +x, left is +y
    return rotate(r, 90 - bearing, origin=(0, 0))  # x axis -> bearing


def parts(z, all_matz=None):
    """[(kind, lower_ft, upper_ft, Polygon lon/lat)] for one MATZ."""
    fwd, inv = _local(z)
    to_ll = lambda g: transform(inv.transform, g)
    ov = z.override or {}
    core = Point(0, 0).buffer(z.radius_nm * NM, 256)
    if "rectangle" in ov:
        rc = ov["rectangle"]
        rect = _bearing_rect(rc["axis"], -rc["length"] / 2 * NM, rc["length"] / 2 * NM,
                             rc["width"] / 2 * NM, rc["width"] / 2 * NM)
        dx = rc["offset"] * NM * math.sin(math.radians(rc["offset_bearing"]))
        dy = rc["offset"] * NM * math.cos(math.radians(rc["offset_bearing"]))
        rect = translate(rect, dx, dy)
        lim = ov["limits"]
        return [("core", lim["core_lower"], lim["upper"], to_ll(rect.intersection(core))),
                ("stub", lim["outer_lower"], lim["upper"], to_ll(rect.difference(core)))]
    out = []
    core_parts = [core]
    other = next((m for m in all_matz or () if m.name == ov.get("join_east_with")), None)
    if other is not None:
        ox, oy = fwd.transform(other.lon, other.lat)
        r1, r2 = z.radius_nm * NM, other.radius_nm * NM
        core_parts.append(Polygon([(0, 0), (r1, 0), (ox + r2, oy), (ox, oy)]))
    out.append(("core", z.lower_ft, z.upper_ft, to_ll(unary_union(core_parts))))
    south = ov.get("stub_width_south")
    for s in z.stubs:
        out_bearing = (s.heading + 180) % 360
        left = right = STUB_HALF_WIDTH_NM * NM
        if south:
            # The side of the centre-line facing south gets the extended width.
            left_bearing = (out_bearing - 90) % 360
            if 90 < left_bearing < 270:
                left = south * NM
            else:
                right = south * NM
        rect = _bearing_rect(out_bearing, 0, (z.radius_nm + s.length_nm) * NM, left, right)
        out.append(("stub", s.lower_ft, s.upper_ft, to_ll(rect.difference(core))))
    return out
