"""CAA chart reference squares from Mapwarper (PLAN 3.2). Local reference only.

For each square in reference/squares.yaml:
  1. Fit the map's control points: scan pixel (x, y up) -> metres in a Transverse
     Mercator centred on the map, second-order polynomial (and its inverse).
  2. Find the scan-pixel box covering the square, fetch it from the unwarped WMS in
     512 px tiles (checking returned sizes) and mosaic.
  3. Warp the mosaic into the square's own TM (centred on the square, like a sheet),
     using a grid of GCPs from the fit, so it overlays our renders exactly
     (to the accuracy of the fit).

Outputs go to data/cache/mapwarper/<map>/ (ignored by git; never commit or re-host).
"""
import io
import json
import math
import subprocess
from pathlib import Path

import numpy as np
import requests
import yaml
from PIL import Image
from pyproj import Transformer

from airmap.paths import CACHE, ROOT
from airmap.fetch.common import USER_AGENT, log

API = "https://mapwarper.net/api/v1/maps/{m}"
WMS = ("https://mapwarper.net/maps/wms/{m}?FORMAT=image%2Fpng&STATUS=unwarped&SERVICE=WMS"
       "&VERSION=1.1.1&REQUEST=GetMap&STYLES=&SRS=EPSG%3A4326"
       "&BBOX={x0},{y0},{x1},{y1}&WIDTH={w}&HEIGHT={h}")
TILE = 512
SQUARES = ROOT / "reference" / "squares.yaml"


def tm_proj(lat, lon):
    return (f"+proj=tmerc +lat_0={lat} +lon_0={lon} +k=1 +x_0=0 +y_0=0 "
            f"+ellps=WGS84 +towgs84=0,0,0 +units=m +no_defs +type=crs")


def poly_terms(u, v):
    return np.column_stack([np.ones_like(u), u, v, u * u, u * v, v * v])


class Fit:
    """Second-order polynomial between scan pixels (y up) and map-centred TM metres."""

    def __init__(self, map_id, s):
        self.dir = CACHE / "mapwarper" / str(map_id)
        self.dir.mkdir(parents=True, exist_ok=True)
        meta_f, gcp_f = self.dir / "map.json", self.dir / "gcps.json"
        if not meta_f.exists():
            meta_f.write_text(s.get(API.format(m=map_id), timeout=60).text)
        if not gcp_f.exists():
            gcp_f.write_text(s.get(API.format(m=map_id) + "/gcps", timeout=60).text)
        a = json.loads(meta_f.read_text())["data"]["attributes"]
        self.map_id, self.width, self.height = map_id, a["width"], a["height"]
        w, so, e, n = map(float, a["bbox"].split(","))
        self.proj = tm_proj((so + n) / 2, (w + e) / 2)
        self.to_tm = Transformer.from_crs("EPSG:4326", self.proj, always_xy=True)
        g = [d["attributes"] if "attributes" in d else d
             for d in json.loads(gcp_f.read_text())["data"]]
        px = np.array([float(d["x"]) for d in g])
        py = self.height - np.array([float(d["y"]) for d in g])  # GCP y is downwards
        E, N = self.to_tm.transform([float(d["lon"]) for d in g], [float(d["lat"]) for d in g])
        E, N = np.array(E), np.array(N)
        self.sp = 10000.0  # normalise pixels for conditioning
        self.sm = 100000.0
        A = poly_terms(px / self.sp, py / self.sp)
        self.ce = np.linalg.lstsq(A, E, rcond=None)[0]
        self.cn = np.linalg.lstsq(A, N, rcond=None)[0]
        B = poly_terms(E / self.sm, N / self.sm)
        self.cx = np.linalg.lstsq(B, px, rcond=None)[0]
        self.cy = np.linalg.lstsq(B, py, rcond=None)[0]
        res = np.hypot(A @ self.ce - E, A @ self.cn - N)
        self.rms = float(np.sqrt(np.mean(res ** 2)))
        log(f"map {map_id}: {len(g)} control points, 2nd-order fit RMS {self.rms:.0f} m, "
            f"max {res.max():.0f} m")

    def pix_to_lonlat(self, x, y_up):
        A = poly_terms(np.atleast_1d(x) / self.sp, np.atleast_1d(y_up) / self.sp)
        return self.to_tm.transform(A @ self.ce, A @ self.cn, direction="INVERSE")

    def lonlat_to_pix(self, lon, lat):
        E, N = self.to_tm.transform(np.atleast_1d(lon), np.atleast_1d(lat))
        B = poly_terms(np.asarray(E) / self.sm, np.asarray(N) / self.sm)
        return B @ self.cx, B @ self.cy


def fetch_box(fit, x0, y0, x1, y1, s):
    """Mosaic the unwarped scan over pixel box (y up) at native resolution."""
    W, H = x1 - x0, y1 - y0
    out = Image.new("RGB", (W, H), "white")
    for ty in range(0, H, TILE):
        for tx in range(0, W, TILE):
            w, h = min(TILE, W - tx), min(TILE, H - ty)
            bx0, by1 = x0 + tx, y1 - ty           # image row 0 is the top (largest y)
            url = WMS.format(m=fit.map_id, x0=bx0, y0=by1 - h, x1=bx0 + w, y1=by1, w=w, h=h)
            r = s.get(url, timeout=120)
            r.raise_for_status()
            im = Image.open(io.BytesIO(r.content)).convert("RGB")
            if im.size != (w, h):
                raise RuntimeError(f"WMS returned {im.size}, asked {(w, h)}: {url}")
            out.paste(im, (tx, ty))
    return out


def build_square(sq, fit, s, res_m=10.0, force=False):
    lat, lon = sq["centre"]
    half = sq["size_km"] * 500.0
    out_tif = fit.dir / f"{sq['id']}.tif"
    if out_tif.exists() and not force:
        log(f"  {sq['id']}: have {out_tif.name}")
        return out_tif
    sq_proj = tm_proj(lat, lon)
    to_ll = Transformer.from_crs(sq_proj, "EPSG:4326", always_xy=True)
    # Pixel box covering the square, with 5% margin.
    cx, cy = [], []
    for fx in np.linspace(-1.05, 1.05, 5):
        for fy in np.linspace(-1.05, 1.05, 5):
            lo, la = to_ll.transform(fx * half, fy * half)
            px, py = fit.lonlat_to_pix(lo, la)
            cx.append(px[0]); cy.append(py[0])
    x0, x1 = int(math.floor(min(cx))), int(math.ceil(max(cx)))
    y0, y1 = int(math.floor(min(cy))), int(math.ceil(max(cy)))
    if x0 < 0 or y0 < 0 or x1 > fit.width or y1 > fit.height:
        raise RuntimeError(f"{sq['id']}: outside scan ({x0},{y0},{x1},{y1})")
    log(f"  {sq['id']}: scan pixels {x0},{y0} to {x1},{y1}")
    raw = fit.dir / f"{sq['id']}_scan.png"
    if force or not raw.exists():
        fetch_box(fit, x0, y0, x1, y1, s).save(raw)
    # GCPs on a grid: image (col, row) -> lon/lat via the fit.
    W, H = x1 - x0, y1 - y0
    gcps = []
    for c in np.linspace(0, W, 7):
        for r_ in np.linspace(0, H, 7):
            lo, la = fit.pix_to_lonlat(x0 + c, y1 - r_)
            gcps += ["-gcp", f"{c:.2f}", f"{r_:.2f}", f"{lo[0]:.8f}", f"{la[0]:.8f}"]
    vrt = fit.dir / f"{sq['id']}_gcp.vrt"
    subprocess.run(["gdal_translate", "-q", "-of", "VRT", "-a_srs", "EPSG:4326", *gcps,
                    str(raw), str(vrt)], check=True)
    subprocess.run(["gdalwarp", "-q", "-overwrite", "-order", "2", "-r", "bilinear",
                    "-t_srs", sq_proj, "-te", str(-half), str(-half), str(half), str(half),
                    "-tr", str(res_m), str(res_m), "-co", "COMPRESS=DEFLATE",
                    str(vrt), str(out_tif)], check=True)
    meta = {"square": sq, "scan_box_y_up": [x0, y0, x1, y1], "fit_rms_m": fit.rms,
            "proj": sq_proj, "res_m": res_m}
    (fit.dir / f"{sq['id']}.json").write_text(json.dumps(meta, indent=2))
    return out_tif


def load_squares(ids=None):
    sq = yaml.safe_load(SQUARES.read_text())["squares"]
    return [q for q in sq if not ids or q["id"] in ids]


def fetch(ids=None, force=False):
    s = requests.Session()
    s.headers["User-Agent"] = USER_AGENT
    fits = {}
    out = []
    for sq in load_squares(ids):
        m = sq["map"]
        if m not in fits:
            fits[m] = Fit(m, s)
        out.append(build_square(sq, fits[m], s, force=force))
    return out
