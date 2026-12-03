"""Phase 0 spike: build one QGIS project in the sheet projection and export an A3 PDF.

Throwaway styling written in code. The real style source is per-layer QML (PLAN 5.1).
Rules exercised here: colour alpha only (no layer opacity, blend modes or effects),
label halos allowed, polygonised relief, graticule, marginalia, text kept as text.
"""
import math
import os
import resource
import sys
import time

from qgis.core import (
    Qgis, QgsApplication, QgsCoordinateReferenceSystem, QgsCoordinateTransform,
    QgsFillSymbol, QgsLayoutExporter, QgsLayoutItemLabel, QgsLayoutItemMap,
    QgsLayoutItemMapGrid, QgsLayoutItemPolyline, QgsLayoutItemScaleBar,
    QgsLayoutItemShape, QgsLayoutMeasurement, QgsLayoutPoint, QgsLayoutSize,
    QgsLineSymbol, QgsMarkerSymbol, QgsPalLayerSettings, QgsPointXY,
    QgsPrintLayout, QgsProject, QgsRectangle, QgsRuleBasedRenderer,
    QgsSimpleFillSymbolLayer, QgsSimpleLineSymbolLayer, QgsTextBufferSettings,
    QgsTextFormat, QgsUnitTypes, QgsVectorLayer, QgsVectorLayerSimpleLabeling,
    QgsCategorizedSymbolRenderer, QgsRendererCategory, QgsLayoutItemPage,
    QgsRuleBasedLabeling, QgsProperty,
)
from qgis.PyQt.QtCore import QPointF, Qt
from qgis.PyQt.QtGui import QColor, QFont, QPolygonF

from sheet_params import (
    CENTRE_LAT, CENTRE_LON, HALF_H_M, HALF_W_M, MAP_H_MM, MAP_W_MM, MAP_X_MM,
    MAP_Y_MM, PAGE_H_MM, PAGE_W_MM, PROJ, SCALE, STRIP_MM, MARGIN_MM,
)

GPKG = "/work/build/spike/spike.gpkg"
OUT_DIR = "/work/build/spike"
FONT = "Fira Sans"
FONT_C = "Fira Sans Condensed"

# Colours defined once (stand-in for project colours in the real build).
C = {
    "sea": QColor(200, 226, 240),
    "land": QColor(255, 255, 255),
    "relief": {200: QColor(255, 252, 225), 400: QColor(254, 246, 200),
               600: QColor(252, 238, 170), 800: QColor(248, 226, 140),
               1000: QColor(240, 210, 110)},
    "contour": QColor(190, 150, 90),
    "wood": QColor(196, 226, 176),
    "urban": QColor(250, 222, 120),
    "urban_edge": QColor(120, 100, 60),
    "water": QColor(150, 200, 230),
    "motorway": QColor(40, 90, 200),
    "primary": QColor(230, 120, 40),
    "a_road": QColor(240, 150, 60),
    "b_road": QColor(250, 220, 90),
    "road_edge": QColor(60, 60, 60),
    "rail": QColor(30, 30, 30),
    "cas": QColor(30, 80, 190),
    "cas_band": QColor(30, 80, 190, 70),      # colour alpha, not layer opacity
    "ctr_tint": QColor(30, 80, 190, 28),
    "atz": QColor(30, 80, 190),
    "danger": QColor(200, 30, 50),
    "danger_band": QColor(200, 30, 50, 55),
    "test": QColor(255, 0, 255),               # test markers, found in the PDF by colour
    "ink": QColor(0, 0, 0),
}


def layer(name, title=None):
    lyr = QgsVectorLayer(f"{GPKG}|layername={name}", title or name, "ogr")
    if not lyr.isValid():
        raise RuntimeError(f"layer {name} invalid")
    QgsProject.instance().addMapLayer(lyr, False)
    return lyr


def fill(color, outline=None, width=0.0):
    sl = QgsSimpleFillSymbolLayer()
    sl.setColor(color)
    if outline is None:
        sl.setStrokeStyle(Qt.NoPen)
    else:
        sl.setStrokeColor(outline)
        sl.setStrokeWidth(width)
    return QgsFillSymbol([sl])


def line(color, width, style=Qt.SolidLine):
    sl = QgsSimpleLineSymbolLayer(color, width)
    sl.setPenStyle(style)
    sl.setPenCapStyle(Qt.RoundCap)
    return sl


def text_format(size, color=None, bold=False, italic=False, family=FONT, halo=0.0):
    tf = QgsTextFormat()
    f = QFont(family)
    f.setBold(bold)
    f.setItalic(italic)
    tf.setFont(f)
    tf.setSize(size)
    tf.setSizeUnit(Qgis.RenderUnit.Points)
    tf.setColor(color or C["ink"])
    if halo:
        b = QgsTextBufferSettings()
        b.setEnabled(True)
        b.setSize(halo)
        b.setSizeUnit(Qgis.RenderUnit.Millimeters)
        b.setColor(QColor(255, 255, 255))
        tf.setBuffer(b)
    return tf


def labels(lyr, expr, tf, placement=None, extra=None):
    s = QgsPalLayerSettings()
    s.fieldName = expr
    s.isExpression = True
    s.setFormat(tf)
    if placement is not None:
        s.placement = placement
    if extra:
        extra(s)
    lyr.setLabeling(QgsVectorLayerSimpleLabeling(s))
    lyr.setLabelsEnabled(True)


def rule_renderer(rules):
    root = QgsRuleBasedRenderer.Rule(None)
    for label, expr, sym in rules:
        r = QgsRuleBasedRenderer.Rule(sym, filterExp=expr, label=label)
        root.appendChild(r)
    return QgsRuleBasedRenderer(root)


def build_layers():
    """Return layers top first (QGIS map item order)."""
    L = []

    land = layer("os_land", "land")
    land.setRenderer(QgsRuleBasedRenderer(fill(C["land"])))

    relief = layer("relief")
    relief.setRenderer(rule_renderer([
        (f"{lo} ft", f'"lo_ft" = {lo}', fill(col)) for lo, col in C["relief"].items()
    ]))

    contour = layer("contour")
    contour.setRenderer(QgsRuleBasedRenderer(QgsLineSymbol([line(C["contour"], 0.12)])))

    wood = layer("os_woodland", "woodland")
    wood.setRenderer(QgsRuleBasedRenderer(fill(C["wood"])))

    urban = layer("os_urban_areas", "urban")
    urban.setRenderer(QgsRuleBasedRenderer(fill(C["urban"], C["urban_edge"], 0.15)))

    water = layer("os_surfacewater", "water")
    water.setRenderer(QgsRuleBasedRenderer(fill(C["water"])))

    rail = layer("os_rail", "rail")
    rail.setRenderer(QgsRuleBasedRenderer(QgsLineSymbol([line(C["rail"], 0.35)])))

    def road(col, w):
        return QgsLineSymbol([line(C["road_edge"], w + 0.25), line(col, w)])

    roads_r = layer("os_roads_regional", "roads regional")
    roads_r.setRenderer(rule_renderer([
        ("A", "\"type\" = 'A Road'", road(C["a_road"], 0.55)),
        ("B", "\"type\" = 'B Road'", road(C["b_road"], 0.4)),
    ]))
    roads_n = layer("os_roads_national", "roads national")
    roads_n.setRenderer(rule_renderer([
        ("Motorway", "\"type\" = 'Motorway'", road(C["motorway"], 0.8)),
        ("Primary", "\"type\" <> 'Motorway'", road(C["primary"], 0.7)),
    ]))
    # Symbol levels: all casings first, then all fills, so joins do not show.
    for lyr in (roads_r, roads_n):
        r = lyr.renderer()
        for rule in r.rootRule().children():
            sym = rule.symbol()
            sym.symbolLayer(0).setRenderingPass(0)
            sym.symbolLayer(1).setRenderingPass(1)
        r.setUsingSymbolLevels(True)
    labels(roads_n, '"number"', text_format(6, bold=True, family=FONT_C, halo=0.5),
           extra=lambda s: setattr(s, "placement", Qgis.LabelPlacement.Line))

    # Airspace: inner tint band = wide line clipped to the polygon interior.
    def cas(outline_w, band_w, band_col, solid_col, tint=None, dash=False):
        layers = []
        if tint is not None:
            f = QgsSimpleFillSymbolLayer(tint)
            f.setStrokeStyle(Qt.NoPen)
            layers.append(f)
        band = line(band_col, band_w)
        band.setDrawInsidePolygon(True)
        band.setPenCapStyle(Qt.FlatCap)
        layers.append(band)
        edge = line(solid_col, outline_w, Qt.DashLine if dash else Qt.SolidLine)
        layers.append(edge)
        return QgsFillSymbol(layers)

    air = layer("airspace")
    air.setRenderer(rule_renderer([
        ("CTR", "\"kind\" = 'CTR'", cas(0.35, 5.0, C["cas_band"], C["cas"], tint=C["ctr_tint"])),
        ("CTA/TMA", "\"kind\" IN ('CTA','TMA')", cas(0.35, 5.0, C["cas_band"], C["cas"])),
        ("ATZ", "\"kind\" = 'ATZ'", cas(0.3, 1.2, C["cas_band"], C["atz"])),
        ("Danger", "\"kind\" = 'Danger' AND \"lower_ft\" <= 5000",
         cas(0.35, 2.0, C["danger_band"], C["danger"])),
    ]))
    labels(air, "CASE WHEN \"kind\"='Danger' THEN regexp_substr(\"name\",'D\\\\d+[A-Z]?') || ' ' || \"label\" "
                "ELSE \"label\" END",
           text_format(6.5, C["cas"], bold=True, family=FONT_C, halo=0.6),
           extra=lambda s: setattr(s, "placement", Qgis.LabelPlacement.Horizontal))

    names = layer("os_names", "names")
    # No setSubsetString: a provider subset on one GPKG layer broke later layers from
    # the same file ("unable to open database file", QGIS 3.44.16 / GDAL 3.12.2).
    # The real build pre-filters layers in chart.gpkg; here the filter is on the labels.
    names.setRenderer(QgsRuleBasedRenderer(QgsMarkerSymbol.createSimple({"size": "0"})))
    labels(names, '"name1"', text_format(8, bold=True, halo=0.7),
           extra=lambda s: (setattr(s, "placement", Qgis.LabelPlacement.OverPoint),
                            s.dataDefinedProperties().setProperty(
                                QgsPalLayerSettings.Property.Show,
                                QgsProperty.fromExpression(
                                    "\"type\" IN ('City','Town','National Park','Capital')"))))

    # Test markers: magenta X at each VRP, located in the PDF by colour (check.py).
    vrp = layer("vrp")
    m = QgsMarkerSymbol.createSimple({"name": "cross2", "size": "3", "color": "255,0,255",
                                      "outline_color": "255,0,255", "outline_width": "0.15"})
    vrp.setRenderer(QgsRuleBasedRenderer(m))
    labels(vrp, '"name"', text_format(5.5, C["ink"], family=FONT_C, halo=0.5),
           extra=lambda s: setattr(s, "placement", Qgis.LabelPlacement.OrderedPositionsAroundPoint))

    # Top first.
    return [vrp, names, air, roads_n, roads_r, rail, water, urban, wood, contour, relief, land]


def add_label(layout, text, x, y, w, h, tf, align=Qt.AlignLeft):
    lab = QgsLayoutItemLabel(layout)
    lab.setText(text)
    lab.setTextFormat(tf)
    lab.setHAlign(align)
    lab.attemptMove(QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters))
    lab.attemptResize(QgsLayoutSize(w, h, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(lab)
    return lab


def add_line(layout, pts, width=0.2):
    poly = QPolygonF([QPointF(x, y) for x, y in pts])
    item = QgsLayoutItemPolyline(poly, layout)
    item.setSymbol(QgsLineSymbol([line(C["ink"], width)]))
    layout.addLayoutItem(item)
    return item


def check_line(layout, x0, y0, horizontal):
    """100 mm check line with end ticks."""
    if horizontal:
        add_line(layout, [(x0, y0), (x0 + 100, y0)])
        add_line(layout, [(x0, y0 - 1.5), (x0, y0 + 1.5)])
        add_line(layout, [(x0 + 100, y0 - 1.5), (x0 + 100, y0 + 1.5)])
    else:
        add_line(layout, [(x0, y0), (x0, y0 + 100)])
        add_line(layout, [(x0 - 1.5, y0), (x0 + 1.5, y0)])
        add_line(layout, [(x0 - 1.5, y0 + 100), (x0 + 1.5, y0 + 100)])


def max_convergence():
    """Max |meridian convergence| over the map frame corners, degrees."""
    from pyproj import Proj
    p = Proj(PROJ)
    best = 0.0
    for x in (-HALF_W_M, HALF_W_M):
        for y in (-HALF_H_M, HALF_H_M):
            lon, lat = p(x, y, inverse=True)
            best = max(best, abs(p.get_factors(lon, lat).meridian_convergence))
    return best


def build_layout(project, crs, map_layers):
    layout = QgsPrintLayout(project)
    layout.initializeDefaults()
    layout.setName("sheet")
    page = layout.pageCollection().page(0)
    page.setPageSize(QgsLayoutSize(PAGE_W_MM, PAGE_H_MM, QgsUnitTypes.LayoutMillimeters))

    mp = QgsLayoutItemMap(layout)
    mp.setId("map")
    mp.attemptMove(QgsLayoutPoint(MAP_X_MM, MAP_Y_MM, QgsUnitTypes.LayoutMillimeters))
    mp.attemptResize(QgsLayoutSize(MAP_W_MM, MAP_H_MM, QgsUnitTypes.LayoutMillimeters))
    mp.setCrs(crs)
    mp.setLayers(map_layers)
    mp.setKeepLayerSet(True)
    mp.setBackgroundColor(C["sea"])
    mp.setFrameEnabled(True)
    mp.setFrameStrokeWidth(QgsLayoutMeasurement(0.3, QgsUnitTypes.LayoutMillimeters))
    mp.setExtent(QgsRectangle(-HALF_W_M, -HALF_H_M, HALF_W_M, HALF_H_M))
    mp.setScale(SCALE)
    layout.addLayoutItem(mp)

    # Graticule: 10' lines in WGS84, labelled at the frame edge.
    g = QgsLayoutItemMapGrid("graticule", mp)
    g.setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
    g.setIntervalX(10 / 60)
    g.setIntervalY(10 / 60)
    g.setStyle(QgsLayoutItemMapGrid.Solid)
    g.setLineSymbol(QgsLineSymbol([line(QColor(40, 40, 40), 0.12)]))
    g.setAnnotationEnabled(True)
    # Custom format: Fira has no prime glyph (U+2032), so use an apostrophe.
    g.setAnnotationFormat(QgsLayoutItemMapGrid.CustomFormat)
    g.setAnnotationExpression(
        "with_variable('tm', round(abs(@grid_number) * 60),"
        " concat(@tm // 60, '°', lpad(to_string(@tm % 60), 2, '0'), '\\'',"
        " CASE WHEN @grid_axis = 'x' THEN (CASE WHEN @grid_number < 0 THEN 'W' ELSE 'E' END)"
        " ELSE 'N' END))")
    g.setAnnotationTextFormat(text_format(6, family=FONT_C, halo=0.5))
    for side in (QgsLayoutItemMapGrid.Left, QgsLayoutItemMapGrid.Right,
                 QgsLayoutItemMapGrid.Top, QgsLayoutItemMapGrid.Bottom):
        g.setAnnotationPosition(QgsLayoutItemMapGrid.InsideMapFrame, side)
        g.setAnnotationDirection(QgsLayoutItemMapGrid.Horizontal, side)
    g.setAnnotationFrameDistance(1.0)
    g.setFrameStyle(QgsLayoutItemMapGrid.InteriorTicks)
    g.setFrameWidth(1.5)
    g.setFramePenSize(0.2)
    mp.grids().addGrid(g)

    # Marginalia strip.
    y0 = MAP_Y_MM + MAP_H_MM + 2
    conv = max_convergence()
    t = text_format(6.5)
    tb = text_format(7.5, bold=True)
    add_label(layout, "airmap — Phase 0 spike — Solent — 1:250,000 — A3",
              MAP_X_MM, y0, 150, 5, tb)
    add_label(layout,
              "PRINT AT ACTUAL SIZE — DO NOT FIT TO PAGE. NOT FOR NAVIGATION. "
              "Test sheet: incomplete, unchecked data.",
              MAP_X_MM, y0 + 4, 160, 4, t)
    add_label(layout,
              f"True north up; magnetic variation not shown. Max meridian convergence "
              f"at sheet edge {conv:.2f}°. Transverse Mercator centred "
              f"{CENTRE_LAT:.2f}°N {abs(CENTRE_LON):.2f}°W.",
              MAP_X_MM, y0 + 7, 160, 4, t)
    add_label(layout,
              "AIRAC 2026-11-26 (AIP), VRP 2026-09-03. Obstacles below 328 ft AGL may not be shown. "
              "Not depicted: obstacles, danger-area prefixes, kite/HIRTA/gas/laser sites, MATZ.",
              MAP_X_MM, y0 + 10, 170, 4, t)
    add_label(layout,
              "Contains OS data © Crown copyright and database right 2026 (OGL v3). "
              "© OpenStreetMap contributors. Aeronautical data: NATS AIS.",
              MAP_X_MM, y0 + 13, 170, 4, t)

    sb = QgsLayoutItemScaleBar(layout)
    sb.setStyle("Single Box")
    sb.setLinkedMap(mp)
    sb.setUnits(Qgis.DistanceUnit.Kilometers)
    sb.setUnitLabel("km")
    sb.setUnitsPerSegment(5)
    sb.setNumberOfSegments(4)
    sb.setNumberOfSegmentsLeft(0)
    sb.setHeight(1.5)
    sb.setTextFormat(text_format(6))
    sb.attemptMove(QgsLayoutPoint(185, y0, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(sb)
    add_label(layout, "Scale 1:250,000", 185, y0 + 9, 40, 4, tb)

    # 100 mm check lines: horizontal in the strip, vertical in a panel at the map's right edge.
    check_line(layout, 290, y0 + 4, horizontal=True)
    add_label(layout, "100 mm check line", 290, y0 + 6, 100, 4, t, Qt.AlignHCenter)
    px = MAP_X_MM + MAP_W_MM - 7
    py = MAP_Y_MM + MAP_H_MM - 110
    panel = QgsLayoutItemShape(layout)
    panel.setShapeType(QgsLayoutItemShape.Rectangle)
    panel.setSymbol(fill(QColor(255, 255, 255), C["ink"], 0.1))
    panel.attemptMove(QgsLayoutPoint(px, py, QgsUnitTypes.LayoutMillimeters))
    panel.attemptResize(QgsLayoutSize(7, 106, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(panel)
    check_line(layout, px + 3.5, py + 3, horizontal=False)
    return layout, conv


def export(layout, path):
    ex = QgsLayoutExporter(layout)
    s = QgsLayoutExporter.PdfExportSettings()
    s.dpi = 300
    s.forceVectorOutput = True
    s.rasterizeWholeImage = False
    s.textRenderFormat = Qgis.TextRenderFormat.AlwaysText
    s.simplifyGeometries = False
    s.appendGeoreference = True
    s.exportMetadata = True
    res = ex.exportToPdf(path, s)
    if res != QgsLayoutExporter.Success:
        raise RuntimeError(f"PDF export failed: {res} {ex.errorMessage()}")


def main():
    QgsApplication.setPrefixPath("/usr", True)
    app = QgsApplication([], False)
    app.initQgis()
    t0 = time.time()

    project = QgsProject.instance()
    crs = QgsCoordinateReferenceSystem.fromProj(PROJ)
    if not crs.isValid():
        raise RuntimeError("sheet CRS from PROJ string is invalid")
    project.setCrs(crs)
    project.setTitle("airmap phase 0 spike")
    map_layers = build_layers()
    root = project.layerTreeRoot()
    for lyr in map_layers:
        root.addLayer(lyr)
    layout, conv = build_layout(project, crs, map_layers)
    project.layoutManager().addLayout(layout)
    t1 = time.time()

    pdf = f"{OUT_DIR}/solent_a3.pdf"
    print("step: export", flush=True)
    export(layout, pdf)
    print("step: write project", flush=True)
    t2 = time.time()
    project.write(f"{OUT_DIR}/spike.qgz")

    # Datum operations QGIS will use (27700 -> sheet CRS) for the record.
    ct = QgsCoordinateTransform(QgsCoordinateReferenceSystem("EPSG:27700"), crs, project)
    print("27700->sheet operation:", ct.coordinateOperation() or "(default)")
    print("sheet CRS:", crs.toProj())
    print(f"max convergence {conv:.3f} deg")
    print(f"setup {t1 - t0:.1f}s, PDF export {t2 - t1:.1f}s, "
          f"peak RSS {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.0f} MB")
    app.exitQgis()


if __name__ == "__main__":
    main()
