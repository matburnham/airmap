"""Phase 1 review sheets: one A3 page per reference square, all panels at 1:250,000.

  Row 1: CAA chart (scan, georeferenced by our fit) | A Zoomstack | B VectorMap District
  Row 2: OS 1:250k raster (benchmark)                | C Roads/Rivers/Names | chart + A overlay
Magenta crosses: true VRP positions (shows georeferencing error on the scans).

The PDF embeds the chart scan: local review only, never commit or distribute (PLAN 9).
"""
import csv
import glob
import re
import sys
from pathlib import Path

from osgeo import gdal, ogr, osr
from qgis.core import (Qgis, QgsApplication, QgsCoordinateReferenceSystem,
                       QgsLayoutExporter, QgsLayoutItemLabel, QgsLayoutItemMap,
                       QgsLayoutMeasurement, QgsLayoutPoint, QgsLayoutSize, QgsPrintLayout,
                       QgsProject, QgsRasterLayer, QgsRectangle, QgsUnitTypes, QgsVectorLayer)
from qgis.PyQt.QtCore import Qt

from airmap.build.area import SCALE, Area
from airmap.paths import BUILD, CACHE, SRC
from airmap.reference.mapwarper import load_squares
from airmap.render import style as S

OUT = BUILD / "compare"
CHART_DIR = CACHE / "mapwarper"
# Power lines over the roads and railways they cross (organiser, Phase 3 round 1).
ORDER = ["land", "relief", "foreshore", "wood", "urban", "water", "coastline", "cliff", "contour",
         "river", "rail", "road", "roundabout", "etl", "station", "junction", "spot", "river_name", "sea_name", "water_name", "place"]
TERRAIN = {"relief", "contour", "spot"}
CAND_TITLE = {"A": "A  OS Open Zoomstack", "B": "B  OS VectorMap District",
              "C": "C  Open Roads + Rivers + Names (polygons from A)",
              "D": "D  Hybrid: Zoomstack roads, VMD urban, OS 250k names"}

PAGE_W, PAGE_H = 420.0, 297.0
M, GAP, TITLE_H, CAP_H = 8.0, 6.0, 12.0, 5.0


def dms(s):
    d, mi, se, h = re.match(r"(\d{2,3})(\d{2})(\d{2}(?:\.\d+)?)([NSEW])", s.strip()).groups()
    v = int(d) + int(mi) / 60 + float(se) / 3600
    return -v if h in "SW" else v


def truth_layer():
    """True VRP positions (EPSG:4326) as a small GeoPackage."""
    path = OUT / "truth.gpkg"
    if path.exists():
        return path
    src = next((SRC / "nats").glob("EG_VRP_DS_*_CSV/*.csv"))
    drv = ogr.GetDriverByName("GPKG")
    ds = drv.CreateDataSource(str(path))
    sr = osr.SpatialReference()
    sr.ImportFromEPSG(4326)
    sr.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    lyr = ds.CreateLayer("vrp", sr, ogr.wkbPoint)
    lyr.CreateField(ogr.FieldDefn("name", ogr.OFTString))
    with open(src, newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            f = ogr.Feature(lyr.GetLayerDefn())
            f.SetField("name", row["VRP name"])
            g = ogr.Geometry(ogr.wkbPoint)
            g.AddPoint_2D(dms(row["Longitude"]), dms(row["Latitude"]))
            f.SetGeometry(g)
            lyr.CreateFeature(f)
    ds = None
    return path


def ras250_vrt():
    vrt = OUT / "ras250.vrt"
    if not vrt.exists():
        tifs = sorted(glob.glob(str(SRC / "os" / "250kScaleColourRaster" / "**" / "*.tif"),
                                recursive=True))
        gdal.BuildVRT(str(vrt), tifs, outputSRS="EPSG:27700")
    return vrt


class Panels:
    def __init__(self, project, area):
        self.p = project
        self.area = area
        self.d = OUT / area.id

    def add(self, lyr):
        if not lyr.isValid():
            raise RuntimeError(f"invalid layer {lyr.name()} {lyr.source()}")
        self.p.addMapLayer(lyr, False)
        return lyr

    def vec(self, gpkg, name, title=None):
        return self.add(QgsVectorLayer(f"{gpkg}|layername={name}", title or name, "ogr"))

    def truth(self):
        lyr = self.vec(truth_layer(), "vrp", "truth")
        S.style(lyr, "truth")
        return lyr

    def vrp(self):
        # From the aero build: it places the name boxes.
        lyr = self.vec(BUILD / "aero" / "aero.gpkg", "vrp", "VRP")
        S.style(lyr, "vrp")
        return lyr

    def candidate(self, cand, overlay=False, names=True):
        """Layers for a candidate, top first (QGIS map item order)."""
        gpkg = self.d / f"{cand}.gpkg"
        if not gpkg.exists():
            return None
        out = []
        for name in ORDER:
            if overlay and name not in ("land", "road", "urban", "rail"):
                continue
            if not names and name == "place":
                continue
            src = self.d / "terrain.gpkg" if name in TERRAIN else gpkg
            table = "land" if name == "coastline" else name
            if table not in layer_names(src) or (overlay and name == "coastline"):
                continue
            lyr = self.vec(src, table, f"{cand} {name}")
            (S.overlay if overlay else S.style)(lyr, name)
            out.append(lyr)
        return list(reversed(out))

    def landmarks(self):
        gpkg = self.d / "landmarks.gpkg"
        if not gpkg.exists():
            return []
        pts = self.vec(gpkg, "point", "landmarks")
        S.style(pts, "landmark")
        lns = self.vec(gpkg, "line", "landmark lines")
        S.style(lns, "landmark_line")
        out = [pts, lns]
        if "obstacle" in layer_names(gpkg):
            obs = self.vec(gpkg, "obstacle", "NATS obstacles")
            S.style(obs, "obstacle")
            out.insert(0, obs)
        return out

    def raster(self, path, title):
        if not Path(path).exists():
            return None
        return self.add(QgsRasterLayer(str(path), title, "gdal"))


def layer_names(gpkg):
    ds = ogr.Open(str(gpkg))
    return {ds.GetLayer(i).GetName() for i in range(ds.GetLayerCount())}


def landmark_counts(area):
    import json
    f = OUT / area.id / "landmarks.json"
    if not f.exists():
        return "not built"
    return ", ".join(f"{k} {v}" for k, v in json.loads(f.read_text()).items())


def add_label(layout, text, x, y, w, h, tf):
    lab = QgsLayoutItemLabel(layout)
    lab.setText(text)
    lab.setTextFormat(tf)
    lab.attemptMove(QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters))
    lab.attemptResize(QgsLayoutSize(w, h, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(lab)


def add_map(layout, crs, area, layers, x, y, size, caption):
    mp = QgsLayoutItemMap(layout)
    mp.attemptMove(QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters))
    mp.attemptResize(QgsLayoutSize(size, size, QgsUnitTypes.LayoutMillimeters))
    mp.setCrs(crs)
    mp.setLayers(layers)
    mp.setKeepLayerSet(True)
    mp.setBackgroundColor(S.C["sea"])
    mp.setFrameEnabled(True)
    mp.setFrameStrokeWidth(QgsLayoutMeasurement(0.2, QgsUnitTypes.LayoutMillimeters))
    mp.setExtent(QgsRectangle(-area.half_w, -area.half_h, area.half_w, area.half_h))
    mp.setScale(SCALE)
    layout.addLayoutItem(mp)
    add_label(layout, caption, x, y + size + 0.8, size, CAP_H, S.text_format(7, bold=True))


def page(sq, notes=""):
    area = Area.from_square(sq)
    project = QgsProject.instance()
    project.clear()
    crs = QgsCoordinateReferenceSystem.fromProj(area.proj)
    project.setCrs(crs)
    P = Panels(project, area)
    truth = P.truth()
    chart = P.raster(CHART_DIR / str(sq["map"]) / f"{area.id}.tif", "CAA chart")
    ras = P.raster(ras250_vrt(), "OS 250k raster")
    size = 2 * area.half_w / SCALE * 1000

    layout = QgsPrintLayout(project)
    layout.initializeDefaults()
    layout.pageCollection().page(0).setPageSize(
        QgsLayoutSize(PAGE_W, PAGE_H, QgsUnitTypes.LayoutMillimeters))
    add_label(layout, f"{sq['title']}  —  1:250,000 base-map comparison  —  square "
              f"{area.id}, {sq['size_km']} km ({size:.0f} mm), centre {area.lat:.3f}°N "
              f"{abs(area.lon):.3f}°{'W' if area.lon < 0 else 'E'}",
              M, M, PAGE_W - 2 * M, 8, S.text_format(11, bold=True))
    y1 = M + TITLE_H
    y2 = y1 + size + CAP_H + GAP
    xs = [M + i * (size + GAP) for i in range(3)]
    def cand(c, names=True):
        cl = P.candidate(c, names=names)
        return [P.vrp()] + P.landmarks() + cl if cl else None

    d_all, d_quiet, a_all = cand("D"), cand("D", names=False), cand("A")
    ov = P.candidate("D", overlay=True)
    panels = [
        (xs[0], y1, [truth, chart] if chart else [truth], "CAA 1:250k chart (© CAA, reference only)"),
        (xs[1], y1, d_all, CAND_TITLE["D"]),
        (xs[2], y1, d_quiet, "D without place names (legibility)"),
        (xs[0], y2, [truth, ras] if ras else [truth], "OS 1:250k Scale Colour Raster (benchmark)"),
        (xs[1], y2, a_all, CAND_TITLE["A"] + " (restyled, for comparison)"),
        (xs[2], y2, [truth] + P.landmarks() + ov + [chart] if chart and ov else None,
         "Chart with D and OSM landmarks overlaid (magenta: D; purple: OSM)"),
    ]
    for x, y, layers, cap in panels:
        if layers is None:
            layers, cap = [truth], cap + "  (not built yet)"
        add_map(layout, crs, area, layers, x, y, size, cap)
    nx = xs[2] + size + GAP
    add_label(layout,
              "How to review\n\n"
              "Print at actual size (A3, no fit to page). Each panel is "
              f"{size:.0f} mm = {sq['size_km']} km.\n\n"
              "Round 4 (after the third review): place names smaller and lighter "
              "(villages regular dark grey); VRP names wrapped onto lines with VRP the "
              "same size; stations ringed black; pylons kept upright; OSM masts dropped "
              "(the NATS obstacle list is the only obstacle source).\n\n"
              "VRPs on our panels are drawn CAA-style from the NATS VRP dataset. Magenta "
              "crosses on the chart and OS panels are the same true positions, showing "
              "the scan's georeferencing error (fit RMS about 75 m = 0.3 mm).\n\n"
              "Purple: OpenStreetMap landmarks kept for v1 (lighthouses, windmills, hill "
              "figures, power stations; labelled diamonds), runways as "
              "lines. Black glyphs: NATS obstacles, italic "
              "AMSL over (AGL).\n\n"
              f"OSM objects in square: {landmark_counts(area)}\n\n"
              f"Looks at: {sq.get('looks_at', '')}\n\n{notes}",
              nx, y1, PAGE_W - nx - M, 2 * size, S.text_format(8))
    return layout


def main(ids):
    QgsApplication.setPrefixPath("/usr", True)
    app = QgsApplication([], False)
    app.initQgis()
    pdfs = []
    for sq in load_squares(ids or None):
        layout = page(sq)
        pdf = OUT / f"review_{sq['id']}.pdf"
        s = QgsLayoutExporter.PdfExportSettings()
        s.dpi = 300
        s.rasterizeWholeImage = False
        s.textRenderFormat = Qgis.TextRenderFormat.AlwaysText
        res = QgsLayoutExporter(layout).exportToPdf(str(pdf), s)
        if res != QgsLayoutExporter.Success:
            raise RuntimeError(f"export failed for {sq['id']}: {res}")
        print(pdf, flush=True)
        pdfs.append(pdf)
    app.exitQgis()
    return pdfs


if __name__ == "__main__":
    main(sys.argv[1:])
