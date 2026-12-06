"""Layers and page items shared by the sheets: a project's access to the ground map of an area,
and the label and map items of the review squares' pages."""
from pathlib import Path

from osgeo import ogr
from qgis.core import (QgsLayoutItemLabel, QgsLayoutItemMap, QgsLayoutMeasurement, QgsLayoutPoint,
                       QgsLayoutSize, QgsRasterLayer, QgsRectangle, QgsUnitTypes, QgsVectorLayer)

from airmap.build.area import SCALE
from airmap.paths import BUILD, CACHE
from airmap.render import style as S

OUT = BUILD / "compare"           # the ground map of each area: <area id>/D.gpkg
CHART_DIR = CACHE / "mapwarper"
# Power lines over the roads and railways they cross (organiser, Phase 3 round 1).
ORDER = ["land", "relief", "foreshore", "wood", "urban", "water", "coastline", "cliff", "contour",
         "river", "rail", "road", "roundabout", "etl", "station", "junction", "spot", "river_name", "sea_name", "water_name", "place"]
TERRAIN = {"relief", "contour", "spot"}

PAGE_W, PAGE_H = 420.0, 297.0
M, GAP, TITLE_H, CAP_H = 8.0, 6.0, 12.0, 5.0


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

    def candidate(self, cand, names=True):
        """Layers for a candidate, top first (QGIS map item order)."""
        gpkg = self.d / f"{cand}.gpkg"
        if not gpkg.exists():
            return None
        out = []
        for name in ORDER:
            if not names and name == "place":
                continue
            src = self.d / "terrain.gpkg" if name in TERRAIN else gpkg
            table = "land" if name == "coastline" else name
            if table not in layer_names(src):
                continue
            lyr = self.vec(src, table, f"{cand} {name}")
            S.style(lyr, name)
            out.append(lyr)
        return list(reversed(out))

    def raster(self, path, title):
        if not Path(path).exists():
            return None
        return self.add(QgsRasterLayer(str(path), title, "gdal"))


def layer_names(gpkg):
    ds = ogr.Open(str(gpkg))
    return {ds.GetLayer(i).GetName() for i in range(ds.GetLayerCount())}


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
