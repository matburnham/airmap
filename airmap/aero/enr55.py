"""Aerial sporting and recreational sites from AIP ENR 5.5 (PLAN 2.4, 6.1).

The page is one table; every value is a <span class="SD"> followed by a hidden token
naming its field (TAIRSPACE;TXT_NAME;id, TAIRSPACE_VERTEX;GEO_LAT;id, ...), so rows are
read by token, not layout. The kind of site comes from its name. Name markers:
(W) winch, (T) aerotow (not "training"), (W AND T) / (W & T) both, (AD) the activity
is additional at an aerodrome. Training and unusual-activity aerodromes are rows
named "... TRAINING AERODROME" / "... UNUSUAL ACT AERODROME" (T and U marks).
"""
import html
import math
import re
from dataclasses import dataclass
from pathlib import Path

from airmap.issues import around, flag
from airmap.paths import CACHE

PAIR = re.compile(r'<span class="SD"[^>]*>(.*?)</span>\s*<span class="sdParams"[^>]*>(.*?)</span>',
                  re.S)
ELEV = re.compile(r"Site elevation:\s*(?:(-?\d+)\s*FT|(SL)\b)", re.I)  # SL = sea level
KINDS = [  # (name pattern, kind); first match wins, and a name matching two is flagged
    (r"\bHANG[\s-]?GLID(?:ER|ING)\b|\bPARA[\s-]?GLID(?:ER|ING)\b", "hang_glider"),
    (r"(?<!HANG )(?<!HANG-)(?<!PARA )(?<!PARA-)\bGLID(?:ER|ING) (?:SITE|CLUB)\b", "glider"),
    (r"\bMICROLIGHT\b", "microlight"),
    (r"\bPARACHUTE\b", "parachute"),
    (r"\bKITE\b", "kite"),
    (r"\bMODEL AIRCRAFT\b", "model"),
    (r"\bROCKET\b", "rocket"),
    (r"\bBALLOON\b", "balloon"),
    (r"\bHELICOPTER LANDING SITE\b|\bHELIPORT\b", "heliport"),
    (r"\bTRAINING\b.*\bAERODROME\b|\bUNUSUAL ACT AERODROME\b", "aerodrome_mark"),
]
EXPECTED = {"glider": 81, "microlight": 76, "parachute": 28, "hang_glider": 12}


class Enr55Error(ValueError):
    pass


@dataclass
class Site:
    kind: str
    name: str
    lon: float
    lat: float
    elevation_ft: int = None
    upper: float = None        # value
    upper_uom: str = ""        # FT or FL
    upper_ref: str = ""        # AGL, AMSL, ALT ...
    winch: bool = False
    aerotow: bool = False
    at_aerodrome: bool = False
    training: bool = False
    unusual: bool = False
    remarks: str = ""

    @property
    def winch_top_ft(self):
        """Maximum cable altitude AMSL (PLAN 2.4). Gliders: elevation + notified upper
        limit AGL. Hang/para winch sites: elevation + max(2000 ft, upper limit AGL).
        None for a glider site without (W): an aerotow-only site has no cable, even
        when it notifies an upper limit (Bicester, Milfield)."""
        if not (self.winch or self.kind == "hang_glider"):
            return None
        if self.elevation_ft is None or self.upper is None or self.upper_uom != "FT":
            return None
        agl = self.upper if self.upper_ref in ("AGL", "SFC") else None
        if agl is None:
            return None
        if self.kind == "hang_glider":
            agl = max(2000, agl)
        return self.elevation_ft + agl

    @property
    def needs_winch_label(self):
        # Winch sites need elevation and upper limit to give the cable altitude;
        # aerotow-only (T) glider sites are notified without an upper limit.
        return self.winch or self.kind == "hang_glider"

    @property
    def winch_label(self):
        """'/n.n' thousands of ft, rounded up (Brighstone 2550 -> '/2.6'); '/?' for a
        cable whose altitude cannot be worked out."""
        t = self.winch_top_ft
        if t is None:
            return "/?" if self.needs_winch_label else None
        return f"/{math.ceil(t / 100) / 10:.1f}"


def source():
    pages = sorted((CACHE / "nats" / "aip_html").glob("*-AIRAC/EG-ENR-5.5-en-GB.html"))
    if not pages:
        raise Enr55Error("ENR 5.5 page not fetched (bin/airmap fetch --only nats)")
    return pages[-1]


def _dms(d, hemi, deg_digits):
    v = int(d[:deg_digits]) + int(d[deg_digits:deg_digits + 2]) / 60 \
        + float(d[deg_digits + 2:]) / 3600
    return -v if hemi in "SW" else v


SITE_REACH_KM = 5   # the symbol and its 1 NM ring lie well inside this


def _kinds(name):
    return [k for pat, k in KINDS if re.search(pat, name)]


def _kind(name):
    found = _kinds(name)
    return found[0] if found else None


# The markers in a site's name that are understood. Others hold place names ("NR
# ASHBOURNE"), and are not a problem unless they look like a launch method.
KNOWN_MARKS = {"AD", "W", "T", "W AND T", "W & T", "MIL", "TRAINING UNUSUAL ACT AERODROME"}
WINCH_WORDS = {"W", "WINCH", "WINCHING", "AUTO", "AUTOTOW"}
AEROTOW_WORDS = {"T", "TOW", "AEROTOW", "AUTOTOW"}
LAUNCH_WORDS = WINCH_WORDS | AEROTOW_WORDS


def launch_marks(name):
    """(winch, aerotow, markers that look like a launch method but are not understood).
    An unfamiliar marker with a launch word is taken to be a winch if it says winch:
    the cable altitude is then printed, the cautious reading."""
    winch = aerotow = False
    unknown = []
    for mark in re.findall(r"\(([^)]*)\)", name):
        if mark in KNOWN_MARKS:
            winch |= mark in ("W", "W AND T", "W & T")
            aerotow |= mark in ("T", "W AND T", "W & T")
            continue
        words = set(re.findall(r"[A-Z]+", mark.upper()))
        if words & LAUNCH_WORDS:
            unknown.append(mark)
            winch |= bool(words & WINCH_WORDS)
            aerotow |= bool(words & AEROTOW_WORDS)
    return winch, aerotow, unknown


def parse(path=None, issues=None):
    s = Path(path or source()).read_text(encoding="utf-8")
    t0 = s.find("<table")
    rows = re.findall(r"<tr\b.*?</tr>", s[t0:s.find("</table>", t0)], re.S)
    out = []
    for r in rows:
        f = {}
        notes = []
        for v, tok in PAIR.findall(r):
            v = html.unescape(re.sub(r"<[^>]+>", "", v)).strip()
            key = tok.split(";")[1]
            if key.startswith("ANNOTATION"):
                notes.append(v)
            else:
                f.setdefault(key, v)
        if "TXT_NAME" not in f:
            if f:   # fields but no name: a site whose name this code cannot find
                flag(issues, Enr55Error("row has no name: " + ", ".join(
                    f"{k} {v}" for k, v in f.items())), "ENR 5.5",
                     "unnamed row at " + (f.get("GEO_LAT") or f.get("GEO_LAT_ARC") or "?")
                     + " " + (f.get("GEO_LONG") or f.get("GEO_LONG_ARC") or "?"),
                     "SITE NOT DRAWN")
            continue
        name = re.sub(r"\s+", " ", f["TXT_NAME"])
        lat_s = f.get("GEO_LAT") or f.get("GEO_LAT_ARC")
        lon_s = f.get("GEO_LONG") or f.get("GEO_LONG_ARC")
        m1 = re.fullmatch(r"(\d{6}(?:\.\d+)?)([NS])", lat_s or "")
        m2 = re.fullmatch(r"(\d{7}(?:\.\d+)?)([EW])", lon_s or "")
        try:
            if not (m1 and m2):
                raise Enr55Error(f"{name}: position not understood ({lat_s!r}, {lon_s!r})")
        except Enr55Error as e:
            flag(issues, e, "ENR 5.5", name, "SITE NOT DRAWN",
                 around(_dms(m2.group(1), m2.group(2), 3), _dms(m1.group(1), m1.group(2), 2),
                        SITE_REACH_KM) if m1 and m2 else None)
            continue
        lon, lat = _dms(m2.group(1), m2.group(2), 3), _dms(m1.group(1), m1.group(2), 2)
        here = around(lon, lat, SITE_REACH_KM)
        kind = _kind(name)
        if len(_kinds(name)) > 1:
            flag(issues, Enr55Error(f"name matches more than one kind: {', '.join(_kinds(name))}"),
                 "ENR 5.5", name, f"drawn as {kind}: KIND MAY BE WRONG", here)
        if kind is None:   # drawn, as a ring and a "?": a site must never vanish
            kind = "unknown"
        site = Site(kind, name, lon, lat)
        site.winch, site.aerotow, odd = launch_marks(name)
        for mark in odd:
            flag(issues, Enr55Error(f"launch marker not understood: ({mark})"), "ENR 5.5",
                 name, "drawn as a winch site: check" if site.winch
                 else "drawn without a cable altitude: cable altitude MAY BE MISSING", here)
        site.at_aerodrome = "AD" in set(re.findall(r"\(([^)]*)\)", name))
        site.training = "TRAINING" in name
        site.unusual = "UNUSUAL ACT" in name
        up = f.get("VAL_DIST_VER_UPPER", "-")
        if re.fullmatch(r"\d+(\.\d+)?", up):
            site.upper = float(up)
            site.upper_uom = f.get("UOM_DIST_VER_UPPER", "")
            site.upper_ref = f.get("CODE_DIST_VER_UPPER", "")
        text = " ".join(notes)
        site.remarks = text
        em = ELEV.search(text)
        if em:
            site.elevation_ft = int(em.group(1)) if em.group(1) else 0
        out.append(site)
    counts = {k: sum(1 for s in out if s.kind == k) for k in EXPECTED}
    if counts != EXPECTED:
        flag(issues, Enr55Error(f"site counts {counts}, expected {EXPECTED}: review ENR 5.5"),
             "ENR 5.5", "site table", "the sites understood are drawn: compare the table; an item MAY BE MISSING")
    # Winch sites need both to give the cable altitude; aerotow-only (T) glider sites
    # are notified without an upper limit.
    for s in out:
        if not s.needs_winch_label:
            continue
        if s.elevation_ft is None or s.upper is None:
            problem = f"winch sites without elevation or upper limit: {s.name}"
        elif s.winch_top_ft is None:
            problem = f"winch sites whose upper limit is not FT AGL: {s.name}"
        else:
            continue
        flag(issues, Enr55Error(problem), "ENR 5.5", s.name,
             "drawn with the cable altitude as '/?': cable altitude NOT PRINTED", around(s.lon, s.lat, SITE_REACH_KM))
    for s in out:
        if s.kind == "unknown":
            flag(issues, Enr55Error(f"site kind not recognised: {s.name!r}"), "ENR 5.5", s.name,
                 "drawn as an unknown site, with its cable altitude" if s.winch_label
                 else "drawn as an unknown site: a cable altitude MAY BE MISSING",
                 around(s.lon, s.lat, SITE_REACH_KM))
    return out
