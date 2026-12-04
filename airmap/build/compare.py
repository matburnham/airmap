"""Build the Phase 1 comparison data for reference squares: terrain + each candidate."""
import time

from shapely.geometry import box

from airmap.paths import BUILD
from airmap.build import candidates as C
from airmap.build import terrain
from airmap.build.area import Area
from airmap.build.gio import write
from airmap.fetch.common import log
from airmap.reference.mapwarper import load_squares

OUT = BUILD / "compare"
BUILDERS = {"A": C.candidate_a, "B": C.candidate_b, "C": C.candidate_c,
            "D": C.candidate_d}


def register(name, fn):
    BUILDERS[name] = fn


def build(ids=None, cands=None, skip_terrain=False):
    for sq in load_squares(ids):
        area = Area.from_square(sq)
        b = area.bounds(27700, pad=1500)
        clip = box(*b)
        d = OUT / area.id
        if not skip_terrain:
            t0 = time.time()
            bands, contours, spots = terrain.relief(b)
            write(d / "terrain.gpkg", "relief", "Polygon", 27700, bands, {"lo_ft": int})
            write(d / "terrain.gpkg", "contour", "Line", 27700, contours, {"ft": int, "index": int})
            write(d / "terrain.gpkg", "spot", "Point", 27700, spots, {"ft": int, "source": str})
            log(f"{area.id} terrain: {len(bands)} band parts, {len(contours)} contours, "
                f"{len(spots)} spots ({time.time() - t0:.0f} s)")
        if not cands or "L" in cands:
            build_landmarks(area, d)
        for c in [c for c in (cands or BUILDERS) if c != "L"]:
            t0 = time.time()
            layers = BUILDERS[c](b, clip)
            counts = {}
            for name, rows in layers.items():
                kind, schema = C.SCHEMA[name]
                counts[name] = write(d / f"{c}.gpkg", name, kind, 27700, rows, schema)
            log(f"{area.id} {c}: {counts} ({time.time() - t0:.0f} s)")


def build_landmarks(area, d):
    from collections import Counter
    from airmap.build import landmarks
    rows = list(landmarks.extract(area.bounds(4326, pad=1500)))
    from airmap.build import obstacles
    b = area.bounds(4326, pad=1500)
    obs = [(a, g) for a, g in obstacles.parse()
           if b[0] <= g.x <= b[2] and b[1] <= g.y <= b[3]]
    write(d / "landmarks.gpkg", "obstacle", "Point", 4326, obs, obstacles.SCHEMA)
    pts = dedupe([r for r in rows if r[1].geom_type == "Point"], area)
    pts = drop_near(pts, obs, area, "mast", 500)
    lns = [r for r in rows if r[1].geom_type != "Point"]
    schema = {"cls": str, "name": str, "ref": str, "surface": str}
    write(d / "landmarks.gpkg", "point", "Point", 4326, pts, schema)
    write(d / "landmarks.gpkg", "line", "Line", 4326,
          [(a, g.boundary if g.geom_type.endswith("Polygon") else g) for a, g in lns], schema)
    counts = Counter(a["cls"] for a, _ in pts + lns)
    (d / "landmarks.json").write_text(__import__("json").dumps(dict(sorted(counts.items()))))
    log(f"{area.id} landmarks: {dict(sorted(counts.items()))}")


def dedupe(rows, area, metres=300):
    """Drop a point if one of the same class lies within `metres` (node + area duplicates)."""
    from pyproj import Transformer
    t = Transformer.from_crs("EPSG:4326", area.proj, always_xy=True)
    kept, seen = [], {}
    for a, g in sorted(rows, key=lambda r: -len(r[0]["name"] or "")):  # prefer named
        x, y = t.transform(g.x, g.y)
        near = seen.setdefault(a["cls"], [])
        if any((x - qx) ** 2 + (y - qy) ** 2 < metres ** 2 for qx, qy in near):
            continue
        near.append((x, y))
        kept.append((a, g))
    return kept


def drop_near(rows, others, area, cls, metres):
    """Drop points of class `cls` within `metres` of any of `others` (e.g. OSM masts
    that are already charted as NATS obstacles)."""
    from pyproj import Transformer
    t = Transformer.from_crs("EPSG:4326", area.proj, always_xy=True)
    ox = [t.transform(g.x, g.y) for _, g in others]
    out = []
    for a, g in rows:
        if a["cls"] == cls:
            x, y = t.transform(g.x, g.y)
            if any((x - qx) ** 2 + (y - qy) ** 2 < metres ** 2 for qx, qy in ox):
                continue
        out.append((a, g))
    return out
