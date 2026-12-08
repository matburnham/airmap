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


def load():
    """The recorded {"checked": date, "areas": {uuid: {name, km2, bbox}}}, or None."""
    try:
        return json.loads(FILE.read_text())
    except (OSError, ValueError):
        return None


VRP_FILE = ROOT / "reference" / "vrp_positions.json"


def load_vrps():
    """The recorded {"checked": date, "positions": {name: [lon, lat]}}, or None. Positions
    derived from the NATS VRP file, not the file itself."""
    try:
        return json.loads(VRP_FILE.read_text())
    except (OSError, ValueError):
        return None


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
