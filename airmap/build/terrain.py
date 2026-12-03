"""Relief from OS Terrain 50 in feet: polygonised tint bands, 200 ft contours, spot heights.

Read in place from the nested Terrain 50 grid zip. Bands per PLAN 3.4.
Spot heights: Terrain 50 vector product if it has them (to be checked); until then
summits detected on the 50 m grid, which read low (cell averages) - noted on output.
"""
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

import numpy as np
from osgeo import gdal
from shapely.geometry import Point, box

from airmap.paths import CACHE
from airmap.build import generalise as G
from airmap.build.gio import read

FT = 0.3048
BANDS = [200, 400, 600, 800, 1000, 1400]
TERR50 = CACHE / "os" / "terr50_gagg_gb.zip"
LETTERS = "VWXYZQRSTULMNOPFGHJKABCDE"


def tile_bounds(name):
    i1, i2 = LETTERS.index(name[0].upper()), LETTERS.index(name[1].upper())
    e = ((i1 % 5) - 2) * 500000 + (i2 % 5) * 100000 + int(name[2]) * 10000
    n = (i1 // 5 - 1) * 500000 + (i2 // 5) * 100000 + int(name[3]) * 10000
    return e, n, e + 10000, n + 10000


def grid_vrt(b27700, out_dir):
    x0, y0, x1, y1 = b27700
    paths = []
    with zipfile.ZipFile(TERR50) as z:
        for inner in z.namelist():
            m = re.search(r"/([a-z]{2}\d\d)_OST50GRID_\d+\.zip$", inner)
            if not m:
                continue
            te0, tn0, te1, tn1 = tile_bounds(m.group(1))
            if te1 < x0 or te0 > x1 or tn1 < y0 or tn0 > y1:
                continue
            paths.append(f"/vsizip//vsizip/{TERR50.resolve()}/{inner}/{m.group(1).upper()}.asc")
    vrt_m = str(Path(out_dir) / "t50_m.vrt")
    gdal.BuildVRT(vrt_m, paths, outputSRS="EPSG:27700")
    vrt_ft = str(Path(out_dir) / "t50_ft.vrt")
    gdal.Translate(vrt_ft, vrt_m, format="VRT", outputType=gdal.GDT_Float32,
                   projWin=[x0, y1, x1, y0], scaleParams=[[0, 1, 0, 1 / FT]])
    return vrt_ft


def relief(b27700):
    """Return (bands, contours, spots) as lists of (attrs, geom) in EPSG:27700."""
    clip = box(*b27700)
    with tempfile.TemporaryDirectory() as tmp:
        vrt = grid_vrt(b27700, tmp)
        poly, line = f"{tmp}/p.gpkg", f"{tmp}/l.gpkg"
        subprocess.run(["gdal_contour", "-q", "-p", "-amin", "lo", "-amax", "hi", "-fl",
                        *map(str, BANDS), "-nln", "b", vrt, poly], check=True)
        subprocess.run(["gdal_contour", "-q", "-a", "ft", "-i", "200", "-nln", "c", vrt, line],
                       check=True)
        bands = []
        for lo in BANDS:
            geoms = [g for a, g in read(poly, "b") if a["lo"] is not None
                     and round(a["lo"]) == lo]
            # Bands are cumulative from here: everything at or above `lo`.
            for p in G.area_recipe(geoms, close=0, min_area=0.15e6, min_hole=0.15e6,
                                   simplify=20, smooth=2, clip=clip):
                bands.append(({"lo_ft": lo}, p))
        contours = [({"ft": int(round(a["ft"]))}, l) for a, l in read(line, "c") if a["ft"] > 0]
        by_ft = {}
        for a, l in contours:
            by_ft.setdefault(a["ft"], []).append(l)
        contours = [({"ft": ft, "index": int(ft % 1000 == 0)}, l)
                    for ft, ls in sorted(by_ft.items())
                    for l in G.line_recipe(ls, simplify=20, smooth=2, min_length=500,
                                           drop_closed_below=2500)]
        spots = vmd_spots(b27700) or grid_summits(vrt)
    return bands, contours, spots


def vmd_spots(b27700, radius_m=5000):
    """Surveyed spot heights from VectorMap District (metres), thinned: keep a point
    only if it is the highest within radius_m."""
    from airmap.paths import SRC
    try:
        f = next((SRC / "os" / "VectorMapDistrict").rglob("*.gpkg"))
    except StopIteration:
        return []
    pts = sorted(((a["height"], g) for a, g in read(f, "spotheight", b27700)),
                 key=lambda t: -t[0])
    out, taken = [], []
    for h, g in pts:
        if any(g.distance(q) < radius_m for q in taken):
            continue
        taken.append(g)
        out.append(({"ft": int(round(h / FT)), "source": "VMD spot height"}, g))
    return out


def grid_summits(vrt, radius_m=2000, min_ft=300, min_drop_ft=150):
    """Local maxima within radius, with a minimum drop to the window minimum."""
    ds = gdal.Open(vrt)
    a = ds.ReadAsArray().astype("float32")
    gt = ds.GetGeoTransform()
    r = int(radius_m / abs(gt[1]))
    from numpy.lib.stride_tricks import sliding_window_view
    def filt(arr, fn):  # separable square-window filter
        p = np.pad(arr, ((r, r), (0, 0)), mode="edge")
        t = fn(sliding_window_view(p, 2 * r + 1, axis=0), axis=-1)
        p = np.pad(t, ((0, 0), (r, r)), mode="edge")
        return fn(sliding_window_view(p, 2 * r + 1, axis=1), axis=-1)
    mx = filt(a, np.max)
    mn = filt(a, np.min)
    ys, xs = np.nonzero((a >= mx) & (a >= min_ft) & (a - mn >= min_drop_ft))
    out, taken = [], []
    for y, x in sorted(zip(ys, xs), key=lambda p: -a[p]):
        px = gt[0] + (x + 0.5) * gt[1]
        py = gt[3] + (y + 0.5) * gt[5]
        if any((px - qx) ** 2 + (py - qy) ** 2 < radius_m ** 2 for qx, qy in taken):
            continue
        taken.append((px, py))
        out.append(({"ft": int(round(a[y, x])), "source": "t50 grid summit"}, Point(px, py)))
    return out
