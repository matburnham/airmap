"""Airspace areas as checked against the AIP (SAFETY_FIXES_2, fix 2b).

An arc's direction, a coast walk or a repaired ring can change an airspace's shape
with no sign in the data. `reference/airspace_areas.json` holds the geodesic area of
every airspace the build draws, for the cycle somebody compared with the AIP. The build
warns where an area is now different. Re-record the file when a new cycle has been
checked (like sanity.EXPECTED):

    python3 -m airmap.aero.shapes record
"""
import json
import sys

from airmap.paths import ROOT

FILE = ROOT / "reference" / "airspace_areas.json"
REL = 0.02          # a change of more than this share ...
ABS_KM2 = 0.5       # ... and more than this many km2 is reported
# Coast-fixed airspace also moves with new coastline data: REL is meant to absorb that.


AREA_KEYS = ("type", "name", "lower", "upper", "ident", "km2", "bbox")


def _read(file, what, top, entry=None, keys=()):
    """The JSON of a record file. A record that is missing, unreadable, empty, or in an older
    form stops the build: a check that is off silently is worse than none (SAFETY_FIXES_4 fix 6)."""
    from airmap.aero.sanity import SourceError
    name = f"reference/{file.name}"
    try:
        d = json.loads(file.read_text())
    except (OSError, ValueError):
        d = None
    if not isinstance(d, dict) or not isinstance(d.get(top), dict) or not d.get("checked"):
        raise SourceError(f"{name} is missing or unreadable: {what} cannot be checked")
    if not d[top]:
        raise SourceError(f"{name} is empty: {what} cannot be checked")
    for k, e in d[top].items():
        if entry is not None and not (isinstance(e, entry) and all(
                (key in e) if isinstance(e, dict) else True for key in keys)):
            raise SourceError(f"{name} is in an older form: re-record it with "
                              "python3 -m airmap.aero.shapes record")
    return d


def load():
    """The recorded {"checked": date, "areas": {uuid: {name, type, lower, upper, ident, km2,
    bbox}}}. Stops the build (SourceError) if it is missing, unreadable, empty or in an older form."""
    return _read(FILE, "airspace shapes", "areas", dict, AREA_KEYS)


VRP_FILE = ROOT / "reference" / "vrp_positions.json"


def load_vrps():
    """The recorded {"checked": date, "positions": {name: [lon, lat]}}: positions derived from
    the NATS VRP file, not the file itself. Stops the build if missing, unreadable or empty."""
    d = _read(VRP_FILE, "VRP positions", "positions", list)
    if any(len(v) != 2 for v in d["positions"].values()):
        from airmap.aero.sanity import SourceError
        raise SourceError("reference/vrp_positions.json is in an older form: re-record it with "
                          "python3 -m airmap.aero.shapes record")
    return d


def changed(now, then):
    return abs(now - then) > ABS_KM2 and abs(now - then) > REL * then


MOVED_M = 250       # an edge of the bounds that moved more than this (1 mm on the chart)


def moved_m(bounds, then):
    """Most any edge of `bounds` (west, south, east, north; degrees) differs from `then`, in metres."""
    import math
    lat = (bounds[1] + bounds[3] + then[1] + then[3]) / 4
    dx = max(abs(bounds[0] - then[0]), abs(bounds[2] - then[2])) * 111320 * math.cos(math.radians(lat))
    dy = max(abs(bounds[1] - then[1]), abs(bounds[3] - then[3])) * 110574
    return max(dx, dy)


def union(a, b):
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def record(log=print):
    from airmap.aero import aixm, build
    from airmap.issues import Issues
    from airmap.aero.sanity import CHECKED
    rows = build.airspace_layer({}, Issues(), reference={"note": "Re-record with python3 -m airmap.aero.shapes record when a new cycle has been "
                                 "checked against the AIP (see airmap/aero/shapes.py)",
                           "checked": CHECKED, "areas": {}})
    areas = {}
    for a, poly in rows:
        areas[a["uuid"]] = {"name": a["name"], "type": a["type"], "lower": a["lower"], "ident": a["ident"], "upper": a["upper"], "km2": round(aixm.geodesic_area_km2(poly), 3),
                            "bbox": [round(v, 5) for v in poly.bounds]}
    FILE.write_text(json.dumps({"note": "Re-record with python3 -m airmap.aero.shapes record when a new cycle has been "
                                 "checked against the AIP (see airmap/aero/shapes.py)",
                           "checked": CHECKED, "areas": dict(sorted(areas.items()))},
                               indent=0) + "\n")
    record_vrps(log)
    log(f"{len(areas)} airspace areas recorded in {FILE} (cycle {CHECKED})")


def record_vrps(log=print):
    import re
    from airmap.aero import build
    src = build._vrp_file()
    date = re.search(r"(\d{4})(\d{2})(\d{2})", src.name)
    pos = {n: [round(lon, 5), round(lat, 5)] for n, lon, lat, _, _ in build.read_vrps(src)}
    VRP_FILE.write_text(json.dumps({"note": "VRP positions derived from the NATS VRP file; "
                                    "re-record with python3 -m airmap.aero.shapes record",
                                    "checked": "-".join(date.groups()),
                                    "positions": dict(sorted(pos.items()))}, indent=0) + "\n")
    log(f"{len(pos)} VRP positions recorded in {VRP_FILE}")


if __name__ == "__main__":
    if sys.argv[1:] == ["record"]:
        record()
    else:
        sys.exit("usage: python3 -m airmap.aero.shapes record")
