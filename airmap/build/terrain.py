"""Relief from OS Terrain 50 in feet: polygonised tint bands, 200 ft contours, spot heights.

Read in place from the nested Terrain 50 grid zip. Bands per PLAN 3.4.
Spot heights: surveyed VectorMap District points on summits that stand out (prominence
measured on the Terrain 50 grid). Without VectorMap District, grid summits are used,
which read low (cell averages).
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
from airmap.settings import get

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
        spots = select_spots(spot_candidates(b27700)) or grid_summits(vrt)
    return bands, contours, spots


# Spot heights (organiser, 2026-12-05: trial the prominence rule). A summit is worth
# a height when it stands out: its prominence is the drop from it to the saddle that
# leads to higher ground.
PROMINENCE_PAD_M = 10000.0    # ground searched beyond the area for higher ground
SUMMIT_REACH_M = 250.0        # a surveyed point belongs to a grid summit this close
SUMMIT_MATCH_FT = 60.0        # ... and this close in height (grid cells read low)
MIN_PROMINENCE_FT = get("rules.spot_heights.min_prominence_ft")
SPOT_SPACING_M = get("rules.spot_heights.spacing_m")


def prominence(a):
    """Prominence of every local summit of a height grid: {flat index: prominence}.
    Cells are added from the highest down, joining 8-connected neighbours; where two
    hills meet, the lower one's summit has found its saddle."""
    H, W = a.shape
    flat = a.ravel()
    order = np.argsort(-flat, kind="stable")
    heights = flat.tolist()
    parent = [-1] * flat.size
    peak, out = {}, {}

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in order.tolist():
        parent[i] = i
        peak[i] = i
        y, x = divmod(i, W)
        for yy in range(max(0, y - 1), min(H, y + 2)):
            for xx in range(max(0, x - 1), min(W, x + 2)):
                j = yy * W + xx
                if j == i or parent[j] < 0:
                    continue
                r, s = find(j), find(i)
                if r == s:
                    continue
                hi, lo = (r, s) if heights[peak[r]] >= heights[peak[s]] else (s, r)
                if peak[lo] != i:
                    out[peak[lo]] = heights[peak[lo]] - heights[i]
                parent[lo] = hi
    top = peak[find(int(order[0]))]
    out[top] = heights[top] - float(flat.min())
    return out


def point_prominence(a, gt, x, y, ft, summits):
    """Prominence of the grid summit that a surveyed height at (x, y) stands on, or 0."""
    col, row = int((x - gt[0]) / gt[1]), int((y - gt[3]) / gt[5])
    n = int(SUMMIT_REACH_M / abs(gt[1]))
    H, W = a.shape
    return max((summits.get(r * W + c, 0.0)
                for r in range(max(0, row - n), min(H, row + n + 1))
                for c in range(max(0, col - n), min(W, col + n + 1))
                if abs(a[r, c] - ft) < SUMMIT_MATCH_FT), default=0.0)


def vmd_points(b27700):
    """Surveyed spot heights from VectorMap District (metres) as [(ft, Point)]."""
    from airmap.paths import SRC
    try:
        f = next((SRC / "os" / "VectorMapDistrict").rglob("*.gpkg"))
    except StopIteration:
        return []
    return [(a["height"] / FT, g.geoms[0] if hasattr(g, "geoms") else g)
            for a, g in read(f, "spotheight", b27700)]


def spot_candidates(b27700):
    """[(ft, prominence ft, Point)] for the surveyed heights in the bounds."""
    pts = vmd_points(b27700)
    if not pts:
        return []
    p = PROMINENCE_PAD_M
    wide = (b27700[0] - p, b27700[1] - p, b27700[2] + p, b27700[3] + p)
    with tempfile.TemporaryDirectory() as tmp:
        ds = gdal.Open(grid_vrt(wide, tmp))
        a, gt = ds.ReadAsArray().astype("float32"), ds.GetGeoTransform()
        ds = None
    summits = prominence(a)
    return [(round(ft), round(float(point_prominence(a, gt, g.x, g.y, ft, summits))), g)
            for ft, g in pts]


def select_spots(candidates, min_prom=MIN_PROMINENCE_FT, spacing_m=SPOT_SPACING_M):
    """From [(ft, prominence, Point)]: the heights of summits that stand out, highest
    first, no two closer than spacing_m."""
    out, taken = [], []
    for ft, prom, g in sorted(candidates, key=lambda c: -c[0]):
        if prom < min_prom or any(g.distance(q) < spacing_m for q in taken):
            continue
        taken.append(g)
        out.append(({"ft": int(ft), "prominence_ft": int(prom),
                     "source": "VMD spot height"}, g))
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
