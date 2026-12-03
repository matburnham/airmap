"""Basic chart style for the common base-map schema (Phase 1 comparison).

Written in code for now; Phase 3 moves the style to QML files edited in QGIS
Desktop (PLAN 5.1). Rules from Phase 0: colour alpha only, no layer opacity, blend
modes or effects; road casings via symbol levels; no provider subset strings.
"""
from qgis.core import (Qgis, QgsFillSymbol, QgsLineSymbol, QgsMarkerSymbol,
                       QgsPalLayerSettings, QgsProperty, QgsRuleBasedRenderer,
                       QgsSimpleFillSymbolLayer, QgsSimpleLineSymbolLayer,
                       QgsTextBufferSettings, QgsTextFormat, QgsVectorLayer,
                       QgsVectorLayerSimpleLabeling)
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor, QFont

FONT = "Fira Sans"
FONT_C = "Fira Sans Condensed"

C = {
    "sea": QColor(196, 224, 240),
    "land": QColor(255, 255, 255),
    "foreshore": QColor(226, 222, 200),
    "relief": {200: QColor(255, 251, 222), 400: QColor(254, 244, 196),
               600: QColor(252, 235, 166), 800: QColor(248, 223, 138),
               1000: QColor(242, 208, 112), 1400: QColor(228, 184, 84)},
    "contour": QColor(196, 150, 90),
    "wood": QColor(190, 224, 170),
    "urban": QColor(250, 220, 110),
    "urban_edge": QColor(110, 90, 50),
    "water": QColor(150, 200, 232),
    "river": QColor(90, 160, 215),
    "motorway": QColor(40, 90, 200),
    "primary": QColor(225, 110, 30),
    "a": QColor(240, 150, 60),
    "b": QColor(250, 220, 80),
    "minor": QColor(255, 255, 255),
    "casing": QColor(60, 60, 60),
    "rail": QColor(30, 30, 30),
    "etl": QColor(120, 120, 120),
    "ink": QColor(0, 0, 0),
    "test": QColor(255, 0, 255),
}


def fill(color, outline=None, width=0.0):
    sl = QgsSimpleFillSymbolLayer(color)
    if outline is None:
        sl.setStrokeStyle(Qt.NoPen)
    else:
        sl.setStrokeColor(outline)
        sl.setStrokeWidth(width)
    return QgsFillSymbol([sl])


def line(color, width, style=Qt.SolidLine, cap=Qt.RoundCap):
    sl = QgsSimpleLineSymbolLayer(color, width)
    sl.setPenStyle(style)
    sl.setPenCapStyle(cap)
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


def rules(items):
    root = QgsRuleBasedRenderer.Rule(None)
    for label, expr, sym in items:
        root.appendChild(QgsRuleBasedRenderer.Rule(sym, filterExp=expr, label=label))
    return QgsRuleBasedRenderer(root)


def single(sym):
    return QgsRuleBasedRenderer(sym)


def labels(lyr, expr, tf, placement, show=None, priority=None, line_repeat_mm=None,
           obstacle=True):
    s = QgsPalLayerSettings()
    s.fieldName = expr
    s.isExpression = True
    s.setFormat(tf)
    s.placement = placement
    if line_repeat_mm:
        ls = s.lineSettings()
        ls.setMergeLines(True)
        s.setLineSettings(ls)
        s.repeatDistance = line_repeat_mm
        s.repeatDistanceUnit = Qgis.RenderUnit.Millimeters
    if not obstacle:
        ob = s.obstacleSettings()
        ob.setIsObstacle(False)
        s.setObstacleSettings(ob)
    if show:
        s.dataDefinedProperties().setProperty(QgsPalLayerSettings.Property.Show,
                                              QgsProperty.fromExpression(show))
    if priority:
        s.dataDefinedProperties().setProperty(QgsPalLayerSettings.Property.Priority,
                                              QgsProperty.fromExpression(priority))
    lyr.setLabeling(QgsVectorLayerSimpleLabeling(s))
    lyr.setLabelsEnabled(True)


def road_symbol(col, w, dual_extra=0.0):
    return QgsLineSymbol([line(C["casing"], w + 0.25 + dual_extra), line(col, w + dual_extra)])


def style(lyr, name):
    """Apply the basic style for a common-schema layer name."""
    if name == "land":
        lyr.setRenderer(single(fill(C["land"])))
    elif name == "foreshore":
        lyr.setRenderer(single(fill(C["foreshore"])))
    elif name == "relief":
        lyr.setRenderer(rules([(f"{lo}+ ft", f'"lo_ft" = {lo}', fill(c))
                               for lo, c in C["relief"].items()]))
    elif name == "contour":
        lyr.setRenderer(rules([
            ("index", '"index" = 1', QgsLineSymbol([line(C["contour"], 0.18)])),
            ("contour", '"index" = 0', QgsLineSymbol([line(C["contour"], 0.1)]))]))
        labels(lyr, '"ft"', text_format(5, C["contour"], family=FONT_C, halo=0.4),
               Qgis.LabelPlacement.Curved, show='"index" = 1')
    elif name == "spot":
        lyr.setRenderer(single(QgsMarkerSymbol.createSimple(
            {"name": "circle", "size": "0.6", "color": "0,0,0", "outline_style": "no"})))
        labels(lyr, '"ft"', text_format(6, bold=True, family=FONT_C, halo=0.5),
               Qgis.LabelPlacement.OrderedPositionsAroundPoint)
    elif name == "wood":
        lyr.setRenderer(single(fill(C["wood"])))
    elif name == "urban":
        lyr.setRenderer(single(fill(C["urban"], C["urban_edge"], 0.12)))
    elif name == "water":
        lyr.setRenderer(single(fill(C["water"], C["river"], 0.1)))
    elif name == "river":
        lyr.setRenderer(rules([
            ("major", '"rank" = 1', QgsLineSymbol([line(C["river"], 0.4)])),
            ("river", '"rank" = 2', QgsLineSymbol([line(C["river"], 0.25)])),
            ("stream", '"rank" >= 3', QgsLineSymbol([line(C["river"], 0.15)]))]))
    elif name == "etl":
        lyr.setRenderer(single(QgsLineSymbol([line(C["etl"], 0.2)])))
    elif name == "rail":
        lyr.setRenderer(rules([
            ("rail", "\"kind\" = 'rail'", QgsLineSymbol([line(C["rail"], 0.35)])),
            ("narrow", "\"kind\" = 'narrow'", QgsLineSymbol([line(C["rail"], 0.2)])),
            ("tunnel", "\"kind\" = 'tunnel'",
             QgsLineSymbol([line(C["rail"], 0.3, Qt.DashLine, Qt.FlatCap)]))]))
    elif name == "station":
        lyr.setRenderer(single(QgsMarkerSymbol.createSimple(
            {"name": "circle", "size": "1.0", "color": "255,255,255",
             "outline_color": "0,0,0", "outline_width": "0.25"})))
    elif name == "road":
        items = []
        for cls, w in [("motorway", 0.75), ("primary", 0.65), ("a", 0.55), ("b", 0.42),
                       ("minor", 0.25)]:
            items.append((f"{cls} dual", f"\"cls\" = '{cls}' AND \"dual\" = 1",
                          road_symbol(C[cls], w, 0.2)))
            items.append((cls, f"\"cls\" = '{cls}' AND (\"dual\" = 0 OR \"dual\" IS NULL)",
                          road_symbol(C[cls], w)))
        r = rules(items)
        # Draw minor roads first; casings of all roads below all fills.
        n = len(items)
        for i, rule in enumerate(reversed(r.rootRule().children())):
            sym = rule.symbol()
            sym.symbolLayer(0).setRenderingPass(i)
            sym.symbolLayer(1).setRenderingPass(n + i)
        r.setUsingSymbolLevels(True)
        lyr.setRenderer(r)
        labels(lyr, '"number"', text_format(5.5, bold=True, family=FONT_C, halo=0.5),
               Qgis.LabelPlacement.Line, show="\"cls\" IN ('motorway','primary','a')",
               priority="2", line_repeat_mm=60, obstacle=False)
    elif name == "place":
        lyr.setRenderer(single(QgsMarkerSymbol.createSimple({"size": "0"})))
        labels(lyr, '"name"', text_format(7, bold=True, halo=0.6),
               Qgis.LabelPlacement.OrderedPositionsAroundPoint, show='"rank" <= 3',
               priority='11 - "rank"')
        # Size and weight by rank: city 9 pt bold, town 7.5 pt bold, village 5.5 pt.
        pal = lyr.labeling().settings()
        dd = pal.dataDefinedProperties()
        dd.setProperty(QgsPalLayerSettings.Property.Size, QgsProperty.fromExpression(
            'CASE WHEN "rank" = 1 THEN 9 WHEN "rank" = 2 THEN 7.5 ELSE 5.5 END'))
        dd.setProperty(QgsPalLayerSettings.Property.Bold,
                       QgsProperty.fromExpression('"rank" <= 2'))
        lyr.setLabeling(QgsVectorLayerSimpleLabeling(pal))
    elif name == "landmark":
        lyr.setRenderer(single(QgsMarkerSymbol.createSimple(
            {"name": "diamond", "size": "1.4", "color": "120,40,160",
             "outline_color": "255,255,255", "outline_width": "0.15"})))
        abbrev = ("coalesce(map_get(map('lighthouse','LH','windmill','Wmill','racecourse',"
                  "'Race','mast','Mast','hill_figure','Fig','hill_fort','Fort',"
                  "'power_station','Pwr','mineshaft','Mine','monument','Mon',"
                  "'aerodrome','AD'), \"cls\"), \"cls\")")
        labels(lyr, abbrev, text_format(4.5, QColor(120, 40, 160), bold=True, family=FONT_C,
                                        halo=0.4),
               Qgis.LabelPlacement.OrderedPositionsAroundPoint, priority="9")
    elif name == "landmark_line":
        lyr.setRenderer(rules([
            ("runway", "\"cls\" = 'runway'", QgsLineSymbol([line(QColor(120, 40, 160), 0.5)])),
            ("cliff", "\"cls\" = 'cliff'", QgsLineSymbol([line(QColor(120, 70, 40), 0.3)]))]))
    elif name == "truth":
        lyr.setRenderer(single(QgsMarkerSymbol.createSimple(
            {"name": "cross2", "size": "2.2", "color": "255,0,255",
             "outline_color": "255,0,255", "outline_width": "0.2"})))
    else:
        raise KeyError(name)


def overlay(lyr, name):
    """Thin magenta outline version, for overlaying on the chart scan."""
    if lyr.geometryType() == Qgis.GeometryType.Polygon:
        sl = QgsSimpleFillSymbolLayer(QColor(0, 0, 0, 0))
        sl.setStrokeColor(C["test"])
        sl.setStrokeWidth(0.12)
        lyr.setRenderer(single(QgsFillSymbol([sl])))
    else:
        lyr.setRenderer(single(QgsLineSymbol([line(C["test"], 0.12)])))
