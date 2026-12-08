"""Phase 2 aeronautical build: build/aero/aero.gpkg (EPSG:4326) and report.md.

Layers
  airspace     drawn AIXM airspace within the chart limit (2.4), GB only
  matz         ENR 2.2 MATZ parts (core, stub) with limits
  site         ENR 5.5 glider, microlight, parachute, hang-glider sites; T/U marks
  site_ring    1 NM circles round glider and hang-glider sites
  aerodrome    AIXM + aerosite CSV (6.4); runway lines in `runway`
  obstacle     NATS obstacles (cranes excluded); `wind_farm` areas; `cable` spans
  vrp          NATS VRPs, and whether the chart names the place already (the boxes are the label placer's)
  cas_band, cas_region, cas_edge, cas_label_line, cas_label_point, sfc_tint, prd_band,
  matz_union, atz_dot
               chart-ready airspace geometry (bands.py)

The report checks counts against PLAN 8 and lists every case needing review:
multi-class airspace, coast fixes, hidden ATZs, NOTAM classification, aerodrome
merges and the areas filtered out as outside GB.
"""
import csv
import json
import re
import time
from collections import Counter
from datetime import datetime, timezone

from pyproj import Geod, Transformer
from shapely.geometry import Point, Polygon
from shapely.geometry import box as shp_box
from shapely.ops import transform, unary_union

from airmap.aero import aerodromes as AD
from airmap.aero import aixm, bands, coast, enr22, enr55, gb, obstacle_groups, sanity, shapes, vrp_place
from airmap.aero import select as S
from airmap.build import obstacles
from airmap.build.candidates import ZS
from airmap.build.gio import read, write
from airmap.dimensions import SITE_RING_RADIUS_M
from airmap.issues import Issues, Pending, around as issue_around, flag, line as issue_line
from airmap.paths import BUILD, MANIFEST, SRC

OUT = BUILD / "aero"
GEOD = Geod(ellps="WGS84")
TO_M = Transformer.from_crs("EPSG:4326", "EPSG:27700", always_xy=True)
FT_PER_FL = 100  # standard atmosphere; used only to compare limits

AIRSPACE_SCHEMA = {
    "layer": str, "type": str, "local_type": str, "name": str, "designator": str,
    "ident": str, "classes": str, "classes_aip": str, "label": str, "lower": str, "upper": str, "lower_ft": int,
    "upper_ft": int, "upper_plus": bool, "notam_only": bool, "coast_fixed": bool,
    "atz_hidden": bool, "activities": str, "uuid": str,
    "upper_normal": str, "ocnl": bool,
}

NORMAL_LIMIT = re.compile(r"Vertical Limit:?\s*([\d,]+)\s*FT ALT(?:\s+H24)?\s*(?:\.|\n|$)", re.I)
SCHEDULED_LIMIT = re.compile(r"Vertical Limit:?\s*[\d,]+\s*FT ALT (?!H24)\w", re.I)
OCNL = re.compile(r"OCNL notified", re.I)


def vertical_notes(a):
    """(normal upper text, occasional flag) from P/R/D remarks. The AIXM upper limit is
    the occasional maximum; 'Vertical Limit 5000 FT ALT.' (or '... H24') gives the normal
    ceiling, which the chart prints first: 'D014/5.0 OCNL/15.0'. Areas with a scheduled
    intermediate limit (e.g. D125) keep the maximum alone (the chart's upward arrow
    is deferred, 6.2)."""
    text = " ".join(t for _, t in a.notes)
    m = NORMAL_LIMIT.search(text)
    if not m or not OCNL.search(text) or SCHEDULED_LIMIT.search(text):
        return "", False
    return m.group(1).replace(",", ""), True


def _ft(limit):
    if limit is None or limit.uom == "?":
        return None
    return int(limit.value * FT_PER_FL if limit.uom == "FL" else limit.value)


def _short(limit):
    """Chart label form: 'SFC', '1500', 'FL55', 'UNL' (FL999); '700AGL' for a height
    above the surface, '?' for a limit the parser did not understand."""
    if limit is None:
        return ""
    if limit.uom == "?":
        return "?"
    if limit.uom == "FL" and limit.value >= 999:
        return "UNL"
    if limit.uom == "FL":
        return f"FL{int(limit.value)}"
    if limit.value == 0:
        return "SFC"
    return f"{int(limit.value)}" + ("AGL" if limit.ref == "SFC" else "")


UPPER_AIRSPACE_FL = 195  # UK airspace above FL195 is class C


def _upper_plus(a):
    """Legend rule (3.1): CAS with an upper limit of FL195 or above shows the base
    followed by '+' ("A 2500'+" for the LTMA); otherwise both limits are printed
    ("D SFC-FL105", "D 2000'-5500'"). Organiser, 2026-12-04, after round 1: the
    'above the chart limit' variant (a11ebf9) was wrong."""
    u = a.upper
    return u is not None and u.uom == "FL" and u.value >= UPPER_AIRSPACE_FL


def _label_classes(a):
    """Classes for the label. A volume reaching above FL195 with more than one class
    carries class C for the part above FL195 (UK upper airspace): label the class
    below ('A,C' -> 'A' for Manchester TMA 1; 'D,C' -> 'D' for Scottish TMA 1, 5)."""
    above = a.upper is not None and a.upper.uom == "FL" and a.upper.value > UPPER_AIRSPACE_FL
    if above and len(a.classes) > 1 and "C" in a.classes:
        below = [c for c in a.classes if c != "C"]
        if below:
            return below
    return a.classes


def _feet(text):
    """Chart form of a limit in a CAS label: feet carry an apostrophe ("1500'");
    SFC and flight levels do not."""
    if text.endswith("AGL"):
        return text[:-3] + "' AGL"
    return text + "'" if text.isdigit() else text


def cas_label(a):
    """'D SFC-FL105', "D 1500'-FL105", "A 3500'+". Only CAS carries a class letter;
    ATZ and TMZ labels do not (organiser, 2026-12-04)."""
    lo = _feet(_short(a.lower))
    tail = "+" if _upper_plus(a) else "-" + _feet(_short(a.upper))
    return f"{','.join(_label_classes(a))} {lo}{tail}"


def _ident(a):
    """EGD026 -> D026, EGR104 -> R104, EGP611 -> P611."""
    m = re.match(r"EG([PRD]\d+[A-Z]?)", a.designator)
    return m.group(1) if m else a.designator


AGL_OK = {S.HANGGLIDING, S.PARACHUTE}  # labelled from ENR 5.5, not from these limits


def _agl(a):
    """True when a limit is a height above the surface (other than the surface)."""
    return any(l is not None and l.ref == "SFC" and l.value != 0 for l in (a.lower, a.upper))


def within_cas(poly, top_ft, cas):
    """True when controlled airspace covers the whole of poly continuously from the
    surface to top_ft (organiser, after the first full sheet: Southampton, under its
    CTR and Solent CTA 2, has no ATZ marked). cas: [(attrs, polygon)]. Between each
    pair of successive limits the volumes spanning that slice must cover poly, so a
    gap under a raised base leaves it uncovered."""
    spans = [("SFC" == a["lower"], 0 if a["lower"] == "SFC" else a["lower_ft"],
              a["upper_ft"], p) for a, p in cas
             if a["upper_ft"] is not None and (a["lower"] == "SFC" or a["lower_ft"] is not None)]
    if not any(surface for surface, *_ in spans):
        return False
    inner = poly.buffer(-1e-5)         # about 1 m: separately drawn edges differ
    spans = [s for s in spans if s[3].intersects(inner)]
    levels = sorted({0, top_ft} | {h for _, lo, hi, _ in spans for h in (lo, hi)
                                   if 0 < h < top_ft})
    for floor, ceiling in zip(levels, levels[1:]):
        cover = [p for surface, lo, hi, p in spans
                 if lo <= floor and hi >= ceiling and (surface or floor > 0)]
        if not cover or not inner.within(unary_union(cover)):
            return False
    return len(levels) > 1


CHART_CLASSES = {"A", "C", "D", "E"}  # the classes the chart styles draw (aero_style)


AIRSPACE_COUNTS = {"controlled airspace (CAS)": S.CAS, "ATZ": S.ATZ, "TMZ": S.TMZ,
                   "RMZ": S.RMZ, "danger (D)": S.DANGER, "restricted (R)": S.RESTRICTED,
                   "prohibited (P)": S.PROHIBITED}


def _cas_or_unknown(a, issues):
    """CAS layer for a volume the build understands; UNCLASSIFIED (drawn as an unknown
    area, outside the banding and the ATZ test) when a limit or the class is not
    understood. An unknown base must never stand in for the surface, and a class with
    no style rule would be left undrawn (SAFETY_FIXES 1 and 3)."""
    if any(l is not None and l.uom == "?" for l in (a.lower, a.upper)) or a.lower is None \
            or a.upper is None:
        flag(issues, S.SelectionError(f"{a.name}: limits not understood "
                                      f"({_short(a.lower)}-{_short(a.upper)})"),
             "AIXM", a.name, "drawn as an unknown area over the airspace below it; "
                             "LIMITS MAY BE WRONG (not known)")
        return S.UNCLASSIFIED
    classes = _label_classes(a)
    if not classes or not set(classes) <= CHART_CLASSES:
        flag(issues, S.SelectionError(f"{a.name}: class {','.join(classes) or 'none'} "
                                      "not expected for controlled airspace"),
             "AIXM", a.name, "drawn as an unknown area over the airspace below it; "
                             "CLASS MAY BE WRONG (not known)")
        return S.UNCLASSIFIED
    return S.CAS


REPAIR_WARN_KM2 = 0.05      # a repaired ring that loses this much is warned


def airspace_layer(report, issues=None, reference=None):
    """Airspace rows for the chart. Without an `issues` collector anything not
    understood raises; with one it is drawn if possible and recorded (airmap.issues)."""
    rows, all_cas, atz = [], [], []
    multi, coast_cases, outside, above, see_above = [], [], Counter(), Counter(), set()
    repairs, reaching = [], []
    selected, extent = Counter(), sanity.Extent("AIXM", issues)
    # Areas recorded when a cycle was checked against the AIP (airmap/aero/shapes.py).
    explicit = reference is not None
    reference = reference if explicit else shapes.load()
    if reference is None or "areas" not in reference or (not explicit and not reference["areas"]):
        raise sanity.SourceError("reference/airspace_areas.json is missing or unreadable: "
                                 "airspace shapes cannot be checked")
    areas = reference["areas"]
    deferred, long_arcs = [], 0
    for a in aixm.parse(issues=issues):
        # What is wrong with this airspace is told only if it reaches a chart: not for
        # airspace never drawn, outside GB or above the chart limit (SAFETY_FIXES 4a).
        local = None if issues is None else Pending()
        if local is not None:
            local.items += a.problems
        lyr = S.layer(a, local)
        selected[lyr] += 1
        if lyr is None:
            continue
        bad = S.limits_problem(a)
        if bad:
            flag(local, S.SelectionError(bad), "AIXM", a.name,
                 "drawn as an unknown area: LIMITS MAY BE WRONG (they do not make sense)")
        long_arcs += sum(1 for s in a.segments or () if s.kind == "arc"
                         and abs(s.end - s.start) > 180)
        if a.segments is None:
            box_ = shp_box(*a.bbox) if a.bbox else None
            if (box_ is not None and gb.polygon_region(box_)) or \
                    (not bad and not S.within_chart_limit(a, local)):
                continue
            local.release(issues, a.bbox)
            continue
        fx = coast.CoastFixer(a.name)
        try:
            n_repairs = len(repairs)
            poly = aixm.polygon(a, fx, repairs, local)
            if local is not None and len(repairs) > n_repairs \
                    and repairs[-1]["km2_dropped"] >= REPAIR_WARN_KM2:
                local.add("AIXM", a.name,
                          f"outline crosses itself; {repairs[-1]['parts_dropped']} parts, "
                          f"{repairs[-1]['km2_dropped']:.2f} km² left out",
                          "drawn as its largest part: SHAPE MAY BE WRONG")
        except ValueError as e:
            flag(local, e, "AIXM", a.name, "NOT DRAWN: shape not understood")
            local.release(issues, a.bbox)
            continue
        coast_cases += fx.report
        where = gb.polygon_region(poly)
        if where:
            outside[(lyr, where)] += 1
            continue
        for c in fx.report:
            if c["status"].startswith("chord kept") and local is not None:
                local.add("AIXM", a.name, c["status"],
                          "drawn with a straight line: SHAPE WRONG there")
            if c.get("check") and c["status"] == "coast" and local is not None \
                    and not coast.is_checked(c):
                local.add("AIXM", a.name,
                          f"boundary follows the coast for {c['coast_m'] / 1000:.1f} km "
                          f"against a {c['chord_m'] / 1000:.1f} km straight line "
                          f"({c['check']})",
                          "drawn along the coast: CHECK AGAINST THE AIP")
        shown = bool(bad) or S.within_chart_limit(a, local)    # in doubt, shown
        if not shown:
            above[lyr] += 1
            continue
        if not extent.ok(a.name, poly.bounds):
            continue
        if bad:
            lyr = S.UNCLASSIFIED
        elif lyr == S.CAS:
            lyr = _cas_or_unknown(a, local)
        if lyr not in AGL_OK and _agl(a):
            # Labels read limits as altitudes (PLAN 2.4): say AGL, and have it looked at.
            flag(local, S.SelectionError(f"{a.name}: limit above ground level "
                                         f"({a.lower.text}-{a.upper.text})"),
                 "AIXM", a.name, "drawn with 'AGL' in its label")
        bounds = poly.bounds
        if gb.region(*poly.representative_point().coords[0]):
            reaching.append(f"{a.name.strip()} ({_short(a.lower)}-{_short(a.upper)})")
        h24 = S.see_above_h24(a)
        if h24 is not None:
            see_above.add(f"{a.name.strip()} ({'H24 limit in remarks' if h24 else 'UNRESOLVED'})")
        if len(a.classes) > 1:
            multi.append(f"{a.name}: {','.join(a.classes)} ({_short(a.lower)}-{_short(a.upper)})"
                         + (f" -> label {cas_label(a)}" if lyr == S.CAS else " (no class shown)"))
        attrs = {
            "layer": lyr, "type": a.type, "local_type": a.local_type, "name": a.name.strip(),
            "designator": a.designator, "ident": _ident(a), "classes": ",".join(_label_classes(a)),
            "classes_aip": ",".join(a.classes),
            "lower": _short(a.lower), "upper": _short(a.upper), "lower_ft": _ft(a.lower),
            "upper_ft": _ft(a.upper),
            "upper_plus": lyr == S.CAS and _upper_plus(a),
            "label": (cas_label(a) if lyr == S.CAS else
                      f"? {a.name.strip()} {_short(a.lower)}-{_short(a.upper)}"
                      if lyr == S.UNCLASSIFIED else ""),
            "notam_only": lyr in (S.DANGER, S.RESTRICTED, S.PROHIBITED) and S.notam_only(a),
            "coast_fixed": any(c["status"] in ("coast", "override") for c in fx.report),
            "atz_hidden": False, "activities": "|".join(a.activities), "uuid": a.uuid,
        }
        attrs["upper_normal"], attrs["ocnl"] = (vertical_notes(a) if lyr in
                                                (S.DANGER, S.RESTRICTED, S.PROHIBITED)
                                                else ("", False))
        rows.append([attrs, poly])
        if local is not None:
            deferred.append((attrs, poly, bounds, local))
        if lyr == S.CAS:
            all_cas.append((attrs, poly))
        if lyr == S.ATZ:
            atz.append([attrs, poly])
    extent.finish()
    report["airspace_selected"] = {str(k): v for k, v in selected.items()}
    report["long_arcs"] = long_arcs
    if issues is not None:
        _check_record(deferred, rows, areas, reference.get("checked"), issues)
    # ATZs wholly within controlled airspace are not shown (2.4).
    hidden = []
    for attrs, poly in atz:
        if within_cas(poly, attrs["upper_ft"] or 0, all_cas):
            attrs["atz_hidden"] = True
            hidden.append(attrs["name"])
    report["airspace"] = {
        "drawn_by_layer": dict(Counter(a["layer"] for a, _ in rows)),
        "above_chart_limit": dict(above),
        "outside_gb": {f"{k[0]} ({k[1]})": v for k, v in outside.items()},
        "reaching_from_outside_gb": sorted(reaching),
        "repaired_polygons": repairs,
        "multi_class": multi,
        "atz_hidden": sorted(hidden),
        "notam_only": sorted({a["name"] for a, _ in rows if a["notam_only"]}),
        "ocnl": sorted(f"{a['ident']}: {a['upper_normal']} ft, OCNL {a['upper']}"
                       for a, _ in rows if a["ocnl"]),
        "see_above": sorted(see_above),
        "coast": [{k: v for k, v in c.items() if k in ("airspace", "note", "status",
                                                         "chord_m", "coast_m", "check")}
                  for c in coast_cases],
    }
    return [(a, p) for a, p in rows]


def _check_record(deferred, rows, areas, checked, issues):
    """Compare each drawn airspace with the record of the cycle checked against the AIP
    (airmap/aero/shapes.py): by uuid, else by (type, name, base, ident) when exactly one recorded
    airspace of that key was not drawn by its uuid. Also names recorded airspace that is no
    longer drawn. Each airspace's own problems are released here, at its bounds."""
    drawn = {attrs["uuid"] for attrs, *_ in deferred} | {a["uuid"] for a, _ in rows}
    free = {}
    for u, e in areas.items():
        if u not in drawn and e.get("type") is not None:
            free.setdefault((e["type"], e["name"], e.get("lower"), e.get("ident")), []).append(u)
    claimed, by_name = set(), 0
    for attrs, poly, bounds, local in deferred:
        then, u = areas.get(attrs["uuid"]), attrs["uuid"]
        if then is None:
            found = free.get((attrs["type"], attrs["name"], attrs["lower"], attrs["ident"]), [])
            if len(found) == 1 and found[0] not in claimed:
                u = found[0]
                claimed.add(u)
                then, by_name = areas[u], by_name + 1
            else:
                local.add("AIXM", attrs["name"], f"not in the cycle checked on {checked}",
                          "SHAPE AND LIMITS MAY BE WRONG: compare with the AIP", bounds)
        if then is not None:
            now = aixm.geodesic_area_km2(poly)
            then_box = then.get("bbox")
            if shapes.changed(now, then["km2"]):
                local.add("AIXM", attrs["name"], f"area {now:.1f} km², {then['km2']:.1f} km² in "
                          f"the cycle checked on {checked}",
                          "SHAPE MAY BE WRONG: compare with the AIP",
                          shapes.union(bounds, then_box) if then_box else None)
            if then_box:
                m = shapes.moved_m(bounds, then_box)
                if m > shapes.MOVED_M:
                    local.add("AIXM", attrs["name"], f"outline moved: its bounds differ by up "
                              f"to {m:.0f} m from the cycle checked on {checked}",
                              "SHAPE MAY BE WRONG: compare with the AIP",
                              shapes.union(bounds, then_box))
            if "lower" in then and "upper" in then and (attrs["lower"], attrs["upper"]) \
                    != (then["lower"], then["upper"]):
                local.add("AIXM", attrs["name"], f"limits {attrs['lower']}-{attrs['upper']}, "
                          f"{then['lower']}-{then['upper']} in the cycle checked on {checked}",
                          "drawn with the limits now published: LIMITS MAY BE WRONG; compare "
                          "with the AIP", bounds)
        local.release(issues, bounds)
    if by_name:
        issues.add("AIXM", "airspace identifiers", f"{by_name} airspaces matched by name: their "
                   f"identifiers differ from the cycle checked on {checked}", "checked by name")
    matched = drawn | claimed
    for u, e in areas.items():
        if u not in matched:
            issues.add("AIXM", e["name"], f"drawn in the cycle checked on {checked}, not drawn now",
                       "MAY BE MISSING: compare with the AIP", tuple(e["bbox"]) if e.get("bbox") else None)


def site_rings(rows):
    """The 1 NM circle round each glider and hang-glider site, as ground geometry:
    right at any latitude and in any projection or viewer."""
    n = 144
    azimuths = [i * 360 / n for i in range(n)]
    out = []
    for a, p in rows:
        if a["kind"] not in ("glider", "hang_glider", "unknown"):
            continue
        lon, lat, _ = GEOD.fwd([p.x] * n, [p.y] * n, azimuths, [SITE_RING_RADIUS_M] * n)
        out.append(({"kind": a["kind"], "name": a["name"]}, Polygon(zip(lon, lat))))
    return out


def run(log=print):
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    gpkg = OUT / "aero.gpkg"
    if gpkg.exists():
        gpkg.unlink()
    report = {"built": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "sources": _sources()}
    issues = Issues()

    air = airspace_layer(report, issues)
    sel = report["airspace_selected"]
    got = {key: sel.get(str(lyr), 0) for key, lyr in AIRSPACE_COUNTS.items()}
    got[sanity.LONG_ARCS] = report["long_arcs"]
    sanity.counts(got, issues)
    write(gpkg, "airspace", "Polygon", 4326, air, AIRSPACE_SCHEMA)
    log(f"airspace: {len(air)} ({time.time() - t0:.0f} s)")

    ads, adrep = AD.combine()
    extent = sanity.Extent("aerodromes", issues)
    ads = [a for a in ads if extent.ok(a.name, (a.lon, a.lat))]
    extent.finish()
    ads_all = ads   # also the Channel Islands, Isle of Man and Northern Ireland: VRPs there are checked against them
    ads = [a for a in ads if gb.in_gb(a.lon, a.lat)]

    zones = enr22.parse(issues=issues)
    enr22.check_centres(zones, ads, issues)
    got["MATZ"] = len(zones)
    sanity.counts({"MATZ": len(zones)}, issues)
    extent = sanity.Extent("ENR 2.2", issues)
    zones = [z for z in zones if extent.ok(z.name, (z.lon, z.lat), key=z.name)]
    extent.finish()
    mrows = [({"name": z.name, "part": k, "lower_ft": lo, "upper_ft": up,
               "elevation_ft": z.elevation_ft}, p)
             for z in zones for k, lo, up, p in enr22.parts(z, zones)]
    write(gpkg, "matz", "Polygon", 4326, mrows,
          {"name": str, "part": str, "lower_ft": int, "upper_ft": int, "elevation_ft": int})
    report["matz"] = {"zones": len(zones), "overrides": [z.name for z in zones if z.override]}

    layers, report["bands"] = bands.build(air, mrows)
    for name, (kind, rows, schema) in layers.items():
        write(gpkg, name, kind, 4326, rows, schema)
    log(f"bands: {report['bands']['cas_regions']} CAS regions ({time.time() - t0:.0f} s)")

    sites = enr55.parse(issues=issues)
    kinds = Counter(s.kind for s in sites)
    site_counts = {k: kinds.get(k, 0) for k in ("glider", "microlight", "parachute", "hang_glider")}
    got.update(site_counts)
    sanity.counts(site_counts, issues)
    extent = sanity.Extent("ENR 5.5", issues)
    sites = [s for s in sites if extent.ok(s.name, (s.lon, s.lat))]
    extent.finish()
    keep = [s for s in sites if s.kind in ("glider", "microlight", "parachute", "hang_glider",
                                            "unknown")
            or s.training or s.unusual]
    srows = [({"kind": s.kind, "name": s.name, "elevation_ft": s.elevation_ft,
               "winch": s.winch, "aerotow": s.aerotow, "at_aerodrome": s.at_aerodrome,
               "training": s.training, "unusual": s.unusual,
               "winch_top_ft": s.winch_top_ft, "winch_label": s.winch_label or ""},
              Point(s.lon, s.lat)) for s in keep if gb.in_gb(s.lon, s.lat)]
    write(gpkg, "site", "Point", 4326, srows,
          {"kind": str, "name": str, "elevation_ft": int, "winch": bool, "aerotow": bool,
           "at_aerodrome": bool, "training": bool, "unusual": bool, "winch_top_ft": int,
           "winch_label": str})
    report["sites"] = {"parsed": dict(Counter(s.kind for s in sites)),
                       "drawn_in_gb": dict(Counter(r[0]["kind"] for r in srows)),
                       "outside_gb": [f"{s.name} ({gb.region(s.lon, s.lat)})" for s in keep
                                      if not gb.in_gb(s.lon, s.lat)]}

    write(gpkg, "site_ring", "Polygon", 4326, site_rings(srows),
          {"kind": str, "name": str})

    got["aerodromes (in GB)"] = len(ads)
    sanity.counts({"aerodromes (in GB)": len(ads)}, issues)
    osm_lines = AD.osm_runway_lines()
    adrep["osm_runways"] = AD.add_osm_runways(ads, osm_lines)
    adrep["minor_runways"] = AD.add_minor_runways(ads, osm_lines)
    fl = AD.fields(ads)
    with_field = {id(a) for a, _ in fl}
    write(gpkg, "field", "Polygon", 4326,
          [({"aerodrome": a.name, "category": a.category}, g) for a, g in fl],
          {"aerodrome": str, "category": str})
    adrep["fields"] = len(fl)
    write(gpkg, "aerodrome", "Point", 4326,
          [({"name": a.name, "category": a.category, "icao": a.icao,
             "elevation_ft": int(a.elevation_ft) if a.elevation_ft is not None else None,
             "sources": "+".join(a.sources), "has_runways": bool(a.runways),
             "has_field": id(a) in with_field, "heli": a.heli},
            Point(a.lon, a.lat)) for a in ads],
          {"name": str, "category": str, "icao": str, "elevation_ft": int, "sources": str,
           "has_runways": bool, "has_field": bool, "heli": bool})
    outline = {id(a): g for a, g in fl}
    write(gpkg, "runway", "Line", 4326,
          [({"aerodrome": a.name, "category": a.category,
             "source": "osm" if "osm" in a.sources else "aixm", "on_field": on,
             "minor": minor}, part)
           for a in ads
           for minor, rs in ((False, a.runways), (True, a.minor_runways)) for r in rs
           for on, part in (AD.split_by_field(r, outline.get(id(a))) if not minor
                            else [(False, r)])],
          {"aerodrome": str, "category": str, "source": str, "on_field": bool,
           "minor": bool})
    report["aerodromes"] = {"by_category": dict(Counter(a.category for a in ads)), **adrep}

    obs = list(obstacles.parse(issues=issues))
    got["obstacles"] = len(obs)
    sanity.counts({"obstacles": len(obs)}, issues)
    sanity.values(obs, issues)
    extent = sanity.Extent("obstacles", issues)
    obs = [r for r in obs if extent.ok(r[0]["remark"] or r[0]["type"], (r[1].x, r[1].y))]
    extent.finish()
    obs = [r for r in obs if gb.in_gb(r[1].x, r[1].y)]
    obs, grouped = obstacle_groups.combine(obs)
    wf = obstacle_groups.wind_farms(obs)
    write(gpkg, "obstacle", "Point", 4326, obs,
          {**obstacles.SCHEMA, "farm": int, "farm_major": bool, "farm_top": bool})
    write(gpkg, "wind_farm", "Polygon", 4326, wf,
          {"n": int, "major": bool, "elev_ft": int, "agl_ft": int})
    cb = obstacle_groups.cables(obs)
    write(gpkg, "cable", "Line", 4326, cb,
          {"span_m": int, "inferred": bool, "top_ft": int, "remark": str})
    report["obstacles"] = {"points": dict(Counter(a["cls"] for a, _ in obs)),
                           "grouped": grouped, "wind_farms": len(wf), "major_wind_farms": sum(a["major"] for a, _ in wf),
                           "cable_spans": [f"{a['remark']} ({a['span_m']} m)" for a, _ in cb]}

    vrps = _vrps(issues, ads_all)
    got["VRPs"] = len(vrps)
    sanity.counts({"VRPs": len(vrps)}, issues)
    named = [(a.name, bands.to_m(Point(a.lon, a.lat))) for a in ads]
    vrps = [({**a, "named": vrp_place.at_own_aerodrome(a["name"], bands.to_m(g), named)}, g)
            for a, g in vrps]
    # Where each name box goes is the label placer's choice, for each sheet (airmap/labels)
    write(gpkg, "vrp", "Point", 4326, vrps, {"name": str, "aerodrome": str, "named": bool})
    report["vrp"] = len(vrps)

    report["checks"] = _checks(got)
    report["warnings"] = issues.summarised()          # what sheets, squares and tiles read
    report["warnings_items"] = issues.as_dicts()      # every item
    (OUT / "report.json").write_text(json.dumps(report, indent=1, default=str))
    (OUT / "report.md").write_text(_markdown(report))
    if issues:
        log(f"\n*** {len(issues)} WARNINGS: the source data holds things the build does "
            "not fully understand ***")
        for i in report["warnings"]:
            log(f"  {issue_line(i)}")
    log(f"aero build: {gpkg} ({time.time() - t0:.0f} s)")
    return report


VRP_AERODROME_KM = 60   # furthest of 362 VRPs from their aerodromes was 51.7 km (2026-09-03)
VRP_MOVED_M = 100       # a VRP further than this from its recorded position is reported


def _vrp_dms(s):
    m = re.match(r"(\d{2,3})(\d{2})(\d{2}(?:\.\d+)?)([NSEW])", s.strip())
    d, mi, se, h = m.groups()
    v = int(d) + int(mi) / 60 + float(se) / 3600
    return -v if h in "SW" else v


def read_vrps(src=None):
    """[(name, lon, lat, associated aerodrome, [ICAO codes])] straight from the NATS CSV."""
    out = []
    with open(src or _vrp_file(), newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            codes = [c.strip() for c in r.get("ICAO Code", "").split(",") if c.strip()]
            out.append((r["VRP name"], _vrp_dms(r["Longitude"]), _vrp_dms(r["Latitude"]),
                        r.get("Associated Aerodrome", ""), codes))
    return out


def _union_box(a, b):
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def _vrps(issues=None, ads=None, src=None):
    """VRP points. Each is compared with the aerodromes of its ICAO codes (from another
    source: `ads`, when given) and with reference/vrp_positions.json (the file checked)."""
    from airmap.aero import shapes
    src = src or _vrp_file()
    extent = sanity.Extent("VRPs", issues)
    ref = shapes.load_vrps()
    known = ref["positions"]
    by_icao = {}
    for a in ads or []:
        if a.icao:
            by_icao.setdefault(a.icao, []).append(a)
    out = []
    for name, lon, lat, assoc, codes in read_vrps(src):
        if not extent.ok(name, (lon, lat)):
            continue
        effect = "drawn as published: POSITION MAY BE WRONG"
        key = (name, lon, lat)      # this VRP: its problems, found at two places, are one item
        here = issue_around(lon, lat, 2)
        was = known.get(name)
        if was is not None:
            _, _, m = GEOD.inv(lon, lat, was[0], was[1])
            if m > VRP_MOVED_M:
                flag(issues, ValueError(f"{m:.0f} m from its position in the VRP file of "
                                        f"{ref.get('checked')}"), "VRPs", name, effect,
                     _union_box(here, issue_around(was[0], was[1], 2)), key)
        if ads is not None and gb.in_gb(lon, lat):
            near = [a for c in codes for a in by_icao.get(c, [])]
            if not near:
                flag(issues, ValueError(f"its aerodrome {', '.join(codes) or assoc} is not in "
                                        "the aerodrome list: position not checked"),
                     "VRPs", name, effect, here, key)
            else:
                d, a = min((GEOD.inv(lon, lat, a.lon, a.lat)[2] / 1000, a) for a in near)
                if d > VRP_AERODROME_KM:
                    flag(issues, ValueError(f"{d:.0f} km from {a.name}"), "VRPs", name, effect,
                         _union_box(here, issue_around(a.lon, a.lat, 2)), key)
        if gb.in_gb(lon, lat):
            out.append(({"name": name, "aerodrome": assoc}, Point(lon, lat)))
    extent.finish()
    return out


def _vrp_file():
    return next((SRC / "nats").glob("EG_VRP_DS_*_CSV/*.csv"))


def _sources():
    """The manifest's record of each source, and for the NATS ones the file the build actually
    reads (`read`): a sheet compares the two (sheet.data_dates)."""
    try:
        m = json.loads(MANIFEST.read_text())["sources"]
    except (OSError, KeyError, ValueError):
        return {}
    out = {k: {f: v.get(f) for f in ("file_name", "effective", "airac_folder", "md5",
                                      "stale_cache", "dated") if v.get(f) is not None}
           for k, v in m.items() if k.startswith(("nats", "os_OpenZoomstack"))}
    reads = {"nats_aip": aixm.source().name, "nats_obstacles": obstacles.source().name,
             "nats_vrp": _vrp_file().name,
             "nats_aip_html": f"{enr22.source().parent.name}, {enr55.source().parent.name}"}
    for k, name in reads.items():
        out.setdefault(k, {})["read"] = name
    out.setdefault("nats_aip_html", {})["pages"] = {"ENR 2.2": enr22.source().parent.name,
                                                   "ENR 5.5": enr55.source().parent.name}
    return out


def _checks(got):
    return {k: {"expected": v, "got": got.get(k), "ok": got.get(k) == v}
            for k, v in sanity.EXPECTED.items()}


def _markdown(r):
    L = [f"# Aeronautical build report", "", f"Built {r['built']}.", ""]
    w = r.get("warnings", [])
    L += [f"## Warnings: {len(w)}", ""]
    L += [f"- {issue_line(i)}" for i in w] or ["None: everything in the sources was understood."]
    every = r.get("warnings_items", w)
    if len(every) != len(w):
        L += ["", f"## Every warning: {len(every)}", ""] + [f"- {issue_line(i)}" for i in every]
    L += [""]
    L += ["## Count checks (PLAN 8)", "", "| Item | Expected | Got | |", "|---|---|---|---|"]
    for k, c in r["checks"].items():
        L.append(f"| {k} | {c['expected']} | {c['got']} | {'ok' if c['ok'] else '**FAIL**'} |")
    a = r["airspace"]
    L += ["", "## Airspace", "", f"Drawn by layer: {a['drawn_by_layer']}",
          f"Above the chart limit (not drawn): {a['above_chart_limit']}",
          f"Wholly outside GB (not drawn): {a['outside_gb']}",
          "Centred outside GB but reaching beyond the out-of-scope boxes (drawn): "
          + (", ".join(a["reaching_from_outside_gb"]) or "none"),
          "Invalid rings repaired (largest part kept): "
          + ("; ".join(f"{r['airspace']} ({r['parts_dropped']} parts, {r['km2_dropped']} km2)"
                       for r in a["repaired_polygons"]) or "none"), "",
          "### More than one class (PLAN 7.4)", ""]
    L += [f"- {m}" for m in a["multi_class"]] or ["- none"]
    L += ["", "### ATZs hidden inside controlled airspace", ""]
    L += [f"- {m}" for m in a["atz_hidden"]] or ["- none"]
    L += ["", "### Coast-following boundaries (trap 2)", "",
          "| Airspace | Note | Result | Chord m | Coast m |", "|---|---|---|---|---|"]
    for c in a["coast"]:
        status = c["status"] + (f" (check: {c['check']})" if c.get("check") else "")
        L.append(f"| {c['airspace']} | {c['note'][:60]} | {status} | "
                 f"{c.get('chord_m', '')} | {c.get('coast_m', '')} |")
    L += ["", f"### NOTAM-only areas (broken boundary): {len(a['notam_only'])}", "",
          ", ".join(a["notam_only"]), "",
          f"Normal ceiling with an occasional maximum (label 'ident/normal OCNL/max'): "
          f"{len(a['ocnl'])}", "", "; ".join(a["ocnl"]), "",
          "Activation 'See above.' (ENR 5.1: refers to the area's remarks; solid when "
          "they give an H24 limit): "
          + ", ".join(a["see_above"]), ""]
    b = r["bands"]
    L += ["### Tint banding (PLAN 2.4)", "",
          f"{b['cas_regions']} CAS regions; level changes {b['level_change_km']} km; "
          f"label lines {b['cas_label_lines']}, label points {b['cas_label_points']}.",
          "Volumes that govern no region (wholly under a lower volume): "
          + (", ".join(b["cas_without_region"]) or "none"), ""]
    L += ["## MATZ", "", f"{r['matz']['zones']} zones; reviewed overrides: "
          f"{', '.join(r['matz']['overrides'])}", ""]
    s = r["sites"]
    L += ["## ENR 5.5 sites", "", f"Parsed: {s['parsed']}", f"Drawn (GB): {s['drawn_in_gb']}",
          f"Outside GB: {', '.join(s['outside_gb'])}", ""]
    ad = r["aerodromes"]
    L += ["## Aerodromes", "", f"By category (GB): {ad['by_category']}", "",
          f"- Not flagged for any sheet (not drawn): {', '.join(ad['unflagged'])}",
          f"- Not flagged, kept because military: {', '.join(ad.get('unflagged_kept', []))}",
          f"- Navaid rows merged: {len(ad['nav_merged'])}; unmatched: {', '.join(ad['nav_unmatched'])}",
          f"- AIXM = CSV: {', '.join(ad['aixm_matched'])}",
          f"- Near but different (kept both): {'; '.join(ad['name_conflicts'])}",
          f"- Field outlines from OSM: {ad['fields']}",
          f"- OSM runway patterns (hard surfaces, within {AD.OSM_RUNWAY_M:.0f} m): "
          f"{ad['osm_runways']}",
          f"- further OSM runways drawn thin at aerodromes with runways: "
          f"{ad['minor_runways']}", ""]
    o = r["obstacles"]
    L += ["## Obstacles", "", f"Points (GB, cranes excluded): {o['points']}",
          f"Wind farms: {o['wind_farms']} ({o['major_wind_farms']} with 10+ turbines)", "",
          f"Neighbouring obstacles drawn as one multiple symbol (the highest is labelled): "
          f"{len(o['grouped'])}", ""]
    L += [f"- {c}" for c in o["grouped"]]
    L += ["", "Inferred cable spans (review against the chart):", ""]
    L += [f"- {c}" for c in o["cable_spans"]]
    L += ["", f"## VRPs: {r['vrp']}", "", "## Sources", "", "```",
          json.dumps(r["sources"], indent=1), "```", ""]
    return "\n".join(L)
