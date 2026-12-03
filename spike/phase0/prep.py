"""Phase 0 spike: cut the data for one A3 sheet over the Solent into spike.gpkg.

Throwaway code. It proves the toolchain, not the data rules: airspace comes from
the NATS KML footprints (the real AIXM parser is Phase 2), base map is raw
Zoomstack (generalisation is Phase 1).

Run inside the toolchain container (see spike/phase0/run.sh).
"""
import math
import os
import re
import subprocess
import sys
import zipfile

from osgeo import gdal, ogr, osr
from pyproj import Transformer

gdal.UseExceptions()
ogr.UseExceptions()

from sheet_params import HALF_W_M, HALF_H_M, PAD_M, PROJ

ZOOMSTACK = "/oneoff/OS_Open_Zoomstack.gpkg"
TERR50 = "/os/terr50_gagg_gb.zip"
KMZ = "/nats/EG_AIP_DS_FULL_20261126_KML/EG_AIP_DS_FULL_20261126.kmz"
VRP = "/nats/EG_VRP_DS_AREA1_FULL_20260903_CSV/EG_VRP_DS_AREA1_FULL_20260903.csv"
OUT_DIR = "/work/build/spike"
OUT = f"{OUT_DIR}/spike.gpkg"

FT = 0.3048


def sheet_bounds():
    """Bounds of the padded sheet area in EPSG:27700 and EPSG:4326."""
    tm = PROJ
    hw, hh = HALF_W_M + PAD_M, HALF_H_M + PAD_M
    corners = [(x, y) for x in (-hw, 0, hw) for y in (-hh, 0, hh)]
    out = {}
    for epsg in (27700, 4326):
        t = Transformer.from_crs(tm, f"EPSG:{epsg}", always_xy=True)
        pts = [t.transform(x, y) for x, y in corners]
        xs, ys = zip(*pts)
        out[epsg] = (min(xs), min(ys), max(xs), max(ys))
    return out


def run(cmd):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def base_layers(b27700):
    layers = ["land", "foreshore", "surfacewater", "woodland", "urban_areas",
              "roads_national", "roads_regional", "rail", "railway_stations",
              "names", "etl"]
    x0, y0, x1, y1 = b27700
    for lyr in layers:
        run(["ogr2ogr", "-f", "GPKG", "-update", "-append", OUT, ZOOMSTACK, lyr,
             "-nln", f"os_{lyr}", "-spat", str(x0), str(y0), str(x1), str(y1),
             "-clipsrc", "spat_extent"])


def relief(b27700):
    """Polygonised relief bands and 200 ft contours from Terrain 50, in feet."""
    x0, y0, x1, y1 = b27700
    letters = "VWXYZQRSTULMNOPFGHJKABCDE"  # OS 500 km/100 km letter grid

    def tile_bounds(name):
        a, b = name[0].upper(), name[1].upper()
        i1, i2 = letters.index(a), letters.index(b)
        e = ((i1 % 5) - 2) * 500000 + (i2 % 5) * 100000
        n = (i1 // 5 - 1) * 500000 + (i2 // 5) * 100000
        e += int(name[2]) * 10000
        n += int(name[3]) * 10000
        return e, n, e + 10000, n + 10000

    paths = []
    with zipfile.ZipFile(TERR50) as z:
        for inner in z.namelist():
            m = re.search(r"/([a-z]{2}\d\d)_OST50GRID_\d+\.zip$", inner)
            if not m:
                continue
            te0, tn0, te1, tn1 = tile_bounds(m.group(1))
            if te1 < x0 or te0 > x1 or tn1 < y0 or tn0 > y1:
                continue
            paths.append(f"/vsizip//vsizip/{TERR50}/{inner}/{m.group(1).upper()}.asc")
    print(f"Terrain 50 tiles: {len(paths)}")
    vrt_m = f"{OUT_DIR}/terr50_m.vrt"
    gdal.BuildVRT(vrt_m, paths, outputSRS="EPSG:27700")
    # Metres to feet as a VRT scale (no resampling).
    vrt_ft = f"{OUT_DIR}/terr50_ft.vrt"
    gdal.Translate(vrt_ft, vrt_m, format="VRT", outputType=gdal.GDT_Float32,
                   scaleParams=[[0, 1, 0, 1 / FT]])
    levels_band = ["200", "400", "600", "800", "1000", "1400"]
    tmp_poly = f"{OUT_DIR}/relief_tmp.gpkg"
    tmp_line = f"{OUT_DIR}/contour_tmp.gpkg"
    for f in (tmp_poly, tmp_line):
        if os.path.exists(f):
            os.remove(f)
    run(["gdal_contour", "-p", "-amin", "lo_ft", "-amax", "hi_ft",
         "-fl", *levels_band, "-nln", "relief", vrt_ft, tmp_poly])
    run(["gdal_contour", "-a", "ft", "-i", "200", "-nln", "contour", vrt_ft, tmp_line])
    # Keep bands above 200 ft only; light smoothing; drop slivers.
    run(["ogr2ogr", "-f", "GPKG", "-update", "-append", OUT, tmp_poly, "-nln", "relief",
         "-dialect", "SQLite", "-sql",
         "SELECT lo_ft, hi_ft, ST_SimplifyPreserveTopology(geom, 25) AS geom "
         "FROM relief WHERE lo_ft >= 200 AND ST_Area(geom) > 250000"])
    run(["ogr2ogr", "-f", "GPKG", "-update", "-append", OUT, tmp_line, "-nln", "contour",
         "-dialect", "SQLite", "-sql",
         "SELECT CAST(ft AS INTEGER) AS ft, ST_Simplify(geom, 25) AS geom "
         "FROM contour WHERE ft > 0 AND ST_Length(geom) > 1500"])
    os.remove(tmp_poly)
    os.remove(tmp_line)


def parse_limits(desc):
    up = re.search(r"Upper limit:\s*([^<]+)", desc or "")
    lo = re.search(r"Lower limit:\s*([^<]+)", desc or "")
    cl = re.search(r"Class:\s*([A-G,\s]+)", desc or "")
    return (up.group(1).strip() if up else "", lo.group(1).strip() if lo else "",
            cl.group(1).strip() if cl else "")


def limit_ft(text):
    """Very rough numeric value for the spike's 5000 ft display cut."""
    t = text.upper()
    if t.startswith("SFC") or t.startswith("GND"):
        return 0
    m = re.match(r"FL\s*(\d+)", t)
    if m:
        return int(m.group(1)) * 100
    m = re.match(r"([\d,]+)\s*FT", t)
    return int(m.group(1).replace(",", "")) if m else 99999


def airspace(b4326):
    """Footprints of CTA/CTR/TMA/ATZ/danger areas from the NATS KML (spike only)."""
    ds = ogr.Open(KMZ)
    sections = {"CTA", "CTR", "FIR", "OTHER:TMZ", "RAS", "TMA", "UIR", "Danger",
                "Prohibited", "Restricted", "D_OTHER"}
    wanted = {"CTA", "CTR", "TMA", "RAS", "Danger"}
    srs = osr.SpatialReference()
    srs.ImportFromEPSG(4326)
    out = ogr.Open(OUT, update=1)
    lyr_out = out.CreateLayer("airspace", srs, ogr.wkbPolygon)
    for name, typ in [("kind", ogr.OFTString), ("name", ogr.OFTString),
                      ("cls", ogr.OFTString), ("lower", ogr.OFTString),
                      ("upper", ogr.OFTString), ("lower_ft", ogr.OFTInteger),
                      ("label", ogr.OFTString)]:
        lyr_out.CreateField(ogr.FieldDefn(name, typ))
    x0, y0, x1, y1 = b4326
    section = None
    started = False
    n = 0
    for i in range(ds.GetLayerCount()):
        lyr = ds.GetLayerByIndex(i)
        lname = re.sub(r" \(#\d+\)$", "", lyr.GetName())
        if lname == "Airspaces":
            started = True
            continue
        if not started:
            continue
        if lname in sections:
            section = lname
        if lname == "Significant Points":
            break
        if section not in wanted:
            continue
        lyr.SetSpatialFilterRect(x0, y0, x1, y1)
        for f in lyr:
            g = f.GetGeometryRef()
            if g is None:
                continue
            g = g.Clone()
            if g.GetGeometryType() in (ogr.wkbMultiPolygon25D, ogr.wkbMultiPolygon):
                g = g.GetGeometryRef(0).Clone()  # first face = horizontal footprint
            g.FlattenTo2D()
            fname = f.GetField("Name") or ""
            up, lo, cl = parse_limits(f.GetField("description"))
            kind = section
            if section == "RAS":
                if " ATZ" not in fname:
                    continue
                kind = "ATZ"
            lo_ft = limit_ft(lo)
            if kind in ("CTA", "CTR", "TMA") and lo_ft > 5000:
                continue
            o = ogr.Feature(lyr_out.GetLayerDefn())
            o.SetField("kind", kind)
            o.SetField("name", fname)
            o.SetField("cls", cl or lname)
            o.SetField("lower", lo)
            o.SetField("upper", up)
            o.SetField("lower_ft", lo_ft)
            short = lambda s: re.sub(r"\s*FT\s*(ALT|AMSL)?", "", s).replace("FL ", "FL")
            o.SetField("label", f"{cl or ''} {short(lo)}-{short(up)}".strip())
            o.SetGeometry(g)
            lyr_out.CreateFeature(o)
            n += 1
    print(f"airspace features: {n}")


def dms(s):
    m = re.match(r"(\d{2,3})(\d{2})(\d{2}(?:\.\d+)?)([NSEW])", s.strip())
    d, mi, se, h = m.groups()
    v = int(d) + int(mi) / 60 + float(se) / 3600
    return -v if h in "SW" else v


def vrps(b4326):
    import csv
    srs = osr.SpatialReference()
    srs.ImportFromEPSG(4326)
    srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    out = ogr.Open(OUT, update=1)
    lyr = out.CreateLayer("vrp", srs, ogr.wkbPoint)
    for name in ("name", "aerodrome"):
        lyr.CreateField(ogr.FieldDefn(name, ogr.OFTString))
    for name in ("lat", "lon"):
        lyr.CreateField(ogr.FieldDefn(name, ogr.OFTReal))
    x0, y0, x1, y1 = b4326
    n = 0
    with open(VRP, newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            lat, lon = dms(row["Latitude"]), dms(row["Longitude"])
            if not (x0 <= lon <= x1 and y0 <= lat <= y1):
                continue
            f = ogr.Feature(lyr.GetLayerDefn())
            f.SetField("name", row["VRP name"])
            f.SetField("aerodrome", row["Associated Aerodrome"])
            f.SetField("lat", lat)
            f.SetField("lon", lon)
            p = ogr.Geometry(ogr.wkbPoint)
            p.AddPoint_2D(lon, lat)
            f.SetGeometry(p)
            lyr.CreateFeature(f)
            n += 1
    print(f"VRPs: {n}")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    if os.path.exists(OUT):
        os.remove(OUT)
    b = sheet_bounds()
    print("bounds 27700", b[27700])
    print("bounds 4326", b[4326])
    steps = sys.argv[1:] or ["base", "relief", "airspace", "vrp"]
    if "base" in steps:
        base_layers(b[27700])
    if "relief" in steps:
        relief(b[27700])
    if "airspace" in steps:
        airspace(b[4326])
    if "vrp" in steps:
        vrps(b[4326])


if __name__ == "__main__":
    main()
