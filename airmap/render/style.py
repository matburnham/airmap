"""Basic chart style for the common base-map schema (Phase 1 comparison).

Written in code for now; Phase 3 moves the style to QML files edited in QGIS
Desktop (PLAN 5.1). Rules from Phase 0: colour alpha only, no layer opacity, blend
modes or effects; road casings via symbol levels; no provider subset strings.
"""
from pathlib import Path

from qgis.core import (Qgis, QgsFillSymbol, QgsHashedLineSymbolLayer, QgsLineSymbol,
                       QgsMarkerLineSymbolLayer, QgsMarkerSymbol, QgsRuleBasedLabeling,
                       QgsEllipseSymbolLayer, QgsSimpleMarkerSymbolLayer, QgsSvgMarkerSymbolLayer,
                       QgsSymbolLayer,
                       QgsTextBackgroundSettings,
                       QgsPalLayerSettings, QgsProperty, QgsRuleBasedRenderer,
                       QgsSimpleFillSymbolLayer, QgsSimpleLineSymbolLayer,
                       QgsTextBufferSettings, QgsTextFormat, QgsVectorLayer,
                       QgsVectorLayerSimpleLabeling)
from qgis.PyQt.QtCore import QSizeF, Qt
from qgis.PyQt.QtGui import QColor, QFont

SYMBOLS = Path(__file__).parent / "symbols"
FONT = "Fira Sans"
FONT_C = "Fira Sans Condensed"

C = {
    "sea": QColor(196, 224, 240),
    "land": QColor(255, 255, 255),
    "foreshore": QColor(196, 224, 240),  # sea blue: no grey "coast" in estuaries
    "relief": {200: QColor(255, 251, 222), 400: QColor(254, 244, 196),
               600: QColor(252, 235, 166), 800: QColor(248, 223, 138),
               1000: QColor(242, 208, 112), 1400: QColor(228, 184, 84)},
    "contour": QColor(196, 150, 90),
    "wood": QColor(190, 224, 170),
    "urban": QColor(182, 182, 182),      # CAA: built-up areas grey (yellow is relief)
    "urban_edge": QColor(105, 105, 105),
    "water": QColor(196, 224, 240),      # inland water the same blue as the sea (CAA)
    "river": QColor(90, 160, 215),
    "motorway": QColor(75, 135, 225),
    "primary": QColor(225, 110, 30),
    "a": QColor(240, 150, 60),
    "b": QColor(250, 220, 80),
    "minor": QColor(255, 255, 255),
    "casing": QColor(60, 60, 60),
    "rail": QColor(30, 30, 30),
    "etl": QColor(0x59, 0x50, 0x96),     # power lines #595096 (review 2)
    "aero": QColor(70, 50, 150),         # aeronautical blue-violet (VRPs)
    "station": QColor(215, 30, 30),
    "obstacle": QColor(25, 25, 60),
    "water_name": QColor(35, 95, 165),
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


def ticks(interval=6.0, length=1.3, width=0.3):
    """Railway cross-ticks at a regular interval (CAA legend)."""
    h = QgsHashedLineSymbolLayer(True, interval)
    h.setIntervalUnit(Qgis.RenderUnit.Millimeters)
    h.setOffsetAlongLine(interval / 2)
    h.setHashLength(length)
    h.setHashLengthUnit(Qgis.RenderUnit.Millimeters)
    h.setSubSymbol(QgsLineSymbol([line(C["rail"], width, cap=Qt.FlatCap)]))
    return h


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


def svg(name, size, color, anchor_bottom=True, stroke=0.15):
    m = QgsSvgMarkerSymbolLayer(str(SYMBOLS / name), size)
    m.setFillColor(color)
    m.setStrokeColor(color)
    m.setStrokeWidth(stroke)  # only used by SVGs with param(outline-width)
    if anchor_bottom:
        m.setVerticalAnchorPoint(Qgis.VerticalAnchorPoint.Bottom)
    return m


def boxed(tf, color, pad=(0.6, 0.35)):
    bg = QgsTextBackgroundSettings()
    bg.setEnabled(True)
    bg.setType(QgsTextBackgroundSettings.ShapeRectangle)
    bg.setSizeType(QgsTextBackgroundSettings.SizeBuffer)
    bg.setSize(QSizeF(*pad))
    bg.setSizeUnit(Qgis.RenderUnit.Millimeters)
    bg.setFillColor(QColor(255, 255, 255))
    bg.setStrokeColor(color)
    bg.setStrokeWidth(0.25)
    bg.setStrokeWidthUnit(Qgis.RenderUnit.Millimeters)
    tf.setBackground(bg)
    return tf


def pal(expr, tf, placement, offset=None, quadrant=None, z=0, overlap=False, obstacle=True,
        priority=None, show=None):
    s = QgsPalLayerSettings()
    s.fieldName = expr
    s.isExpression = True
    s.setFormat(tf)
    s.placement = placement
    s.zIndex = z
    if offset:
        s.xOffset, s.yOffset = offset
        s.offsetUnits = Qgis.RenderUnit.Millimeters
    if quadrant is not None:
        s.quadOffset = quadrant
    if overlap:
        s.placementSettings().setOverlapHandling(Qgis.LabelOverlapHandling.AllowOverlapAtNoCost)
    if not obstacle:
        ob = s.obstacleSettings()
        ob.setIsObstacle(False)
        s.setObstacleSettings(ob)
    dd = s.dataDefinedProperties()
    if priority:
        dd.setProperty(QgsPalLayerSettings.Property.Priority, QgsProperty.fromExpression(priority))
    if show:
        dd.setProperty(QgsPalLayerSettings.Property.Show, QgsProperty.fromExpression(show))
    return s


def rule_labels(lyr, settings):
    root = QgsRuleBasedLabeling.Rule(None)
    for s in settings:
        root.appendChild(QgsRuleBasedLabeling.Rule(s))
    lyr.setLabeling(QgsRuleBasedLabeling(root))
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
            ("major", '"rank" = 1', QgsLineSymbol([line(C["river"], 0.55)])),
            ("river", '"rank" = 2', QgsLineSymbol([line(C["river"], 0.35)])),
            ("stream", '"rank" >= 3', QgsLineSymbol([line(C["river"], 0.2)]))]))
    elif name == "etl":
        # #595096, 0.5 mm, with a pylon tick every 8 mm (CAA legend: line with pylons).
        pyl = QgsMarkerLineSymbolLayer(True, 8.0)
        pyl.setIntervalUnit(Qgis.RenderUnit.Millimeters)
        pyl.setOffsetAlongLine(4.0)
        pyl.setSubSymbol(QgsMarkerSymbol([svg("pylon.svg", 1.8, C["etl"], False)]))
        lyr.setRenderer(single(QgsLineSymbol([line(C["etl"], 0.5), pyl])))
    elif name == "rail":
        lyr.setRenderer(rules([
            ("rail", "\"kind\" = 'rail'", QgsLineSymbol([line(C["rail"], 0.5), ticks()])),
            ("narrow", "\"kind\" = 'narrow'", QgsLineSymbol([line(C["rail"], 0.2)])),
            ("tunnel", "\"kind\" = 'tunnel'",
             QgsLineSymbol([line(C["rail"], 0.3, Qt.DashLine, Qt.FlatCap)]))]))
    elif name == "station":
        dot = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle, 1.4)
        dot.setColor(C["station"])
        dot.setStrokeStyle(Qt.NoPen)
        lyr.setRenderer(single(QgsMarkerSymbol([dot])))
    elif name == "road":
        items = []
        for cls, w in [("motorway", 0.85), ("primary", 0.75), ("a", 0.62), ("b", 0.48),
                       ("minor", 0.3)]:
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
               Qgis.LabelPlacement.OrderedPositionsAroundPoint,
               show='"rank" <= 3 OR "rank" = 5', priority='11 - "rank"')
        # Size and weight by rank: city 9 pt bold, town 7.5 pt bold, village 5.5 pt.
        ps = lyr.labeling().settings()
        dd = ps.dataDefinedProperties()
        dd.setProperty(QgsPalLayerSettings.Property.Size, QgsProperty.fromExpression(
            'CASE WHEN "rank" = 1 THEN 8.5 WHEN "rank" = 2 THEN 7 ELSE 5.5 END'))
        dd.setProperty(QgsPalLayerSettings.Property.Bold,
                       QgsProperty.fromExpression('"rank" <= 2'))
        # Water names (rank 5): blue italic, as on the chart.
        dd.setProperty(QgsPalLayerSettings.Property.Italic,
                       QgsProperty.fromExpression('"rank" = 5'))
        wc = C["water_name"]
        dd.setProperty(QgsPalLayerSettings.Property.Color, QgsProperty.fromExpression(
            f'CASE WHEN "rank" = 5 THEN color_rgb({wc.red()},{wc.green()},{wc.blue()}) '
            "ELSE color_rgb(0,0,0) END"))
        lyr.setLabeling(QgsVectorLayerSimpleLabeling(ps))
    elif name == "landmark":
        # OSM masts (below the NATS 300 ft threshold or unlisted): small, unlabelled.
        mast = svg("mast.svg", 1.3, C["aero"])
        dia = QgsMarkerSymbol.createSimple(
            {"name": "diamond", "size": "1.4", "color": "120,40,160",
             "outline_color": "255,255,255", "outline_width": "0.15"})
        lyr.setRenderer(rules([("mast", "\"cls\" = 'mast'", QgsMarkerSymbol([mast])),
                               ("other", "\"cls\" <> 'mast'", dia)]))
        abbrev = ("map_get(map('lighthouse','Lt Ho','windmill','Windmill','racecourse',"
                  "'Racecourse','hill_figure','Hill fig','hill_fort','Fort',"
                  "'power_station','Power Sta','mineshaft','Mine','aerodrome','AD'), \"cls\")")
        labels(lyr, abbrev, text_format(4.5, QColor(120, 40, 160), bold=True, family=FONT_C,
                                        halo=0.4),
               Qgis.LabelPlacement.OrderedPositionsAroundPoint, priority="9",
               show="\"cls\" <> 'mast'")
    elif name == "landmark_line":
        lyr.setRenderer(rules([
            ("runway", "\"cls\" = 'runway'", QgsLineSymbol([line(QColor(120, 40, 160), 0.5)])),
            ("cliff", "\"cls\" = 'cliff'", QgsLineSymbol([line(QColor(120, 70, 40), 0.3)]))]))
    elif name == "vrp":
        # CAA legend: white-filled circle with cross; name boxed; small "VRP" on the box's
        # top edge. Names on one line so the box height (and the tag offset) is constant.
        circ = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle, 2.4)
        circ.setColor(QColor(255, 255, 255))
        circ.setStrokeColor(C["aero"])
        circ.setStrokeWidth(0.3)
        cross = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Cross, 2.4)
        cross.setStrokeColor(C["aero"])
        cross.setStrokeWidth(0.3)
        # Invisible rectangle covering the name box: point symbols are label obstacles,
        # so other names keep clear of the box (QGIS ignores label backgrounds there).
        foot = QgsEllipseSymbolLayer()
        foot.setShape(QgsEllipseSymbolLayer.Shape.Rectangle)
        foot.setFillColor(QColor(255, 255, 255, 0))
        foot.setStrokeStyle(Qt.NoPen)
        w = "(3.0 + 1.0 * length(\"name\"))"
        foot.setDataDefinedProperty(QgsSymbolLayer.Property.Width, QgsProperty.fromExpression(w))
        foot.setSymbolHeight(3.6)
        foot.setDataDefinedProperty(QgsSymbolLayer.Property.Offset,
                                    QgsProperty.fromExpression(f"array({w} / 2 + 1.4, 0)"))
        lyr.setRenderer(single(QgsMarkerSymbol([foot, circ, cross])))
        name = pal('upper("name")', boxed(text_format(5, C["aero"], bold=True, family=FONT_C),
                                          C["aero"]),
                   Qgis.LabelPlacement.OverPoint, offset=(2.2, 0),
                   quadrant=Qgis.LabelQuadrantPosition.Right, z=1, overlap=True)
        ob = name.obstacleSettings()  # the VRP features (with box footprint) repel names
        ob.setFactor(2.0)
        name.setObstacleSettings(ob)
        tag = pal("'VRP'", text_format(3.5, C["aero"], bold=True, family=FONT_C, halo=0.3),
                  Qgis.LabelPlacement.OverPoint, offset=(2.6, -1.35),
                  quadrant=Qgis.LabelQuadrantPosition.Right, z=2, overlap=True, obstacle=False)
        rule_labels(lyr, [name, tag])
    elif name == "obstacle":
        # NATS obstacles (all >= 300 ft AGL): legend-style glyphs, italic AMSL over (AGL).
        col = C["obstacle"]
        items = [("turbine", "\"cls\" = 'turbine'", svg("turbine.svg", 1.9, col))]
        for cls, size in [("single", 1.6), ("multiple", 1.9), ("high", 2.2)]:
            stem = "multi" if cls == "multiple" else cls
            for lit in (0, 1):
                f = f"obstacle_{stem}{'_lit' if lit else ''}.svg"
                items.append((f"{cls}{' lit' if lit else ''}",
                              f"\"cls\" = '{cls}' AND \"lit\" = {lit}", svg(f, size, col)))
        lyr.setRenderer(rules([(a, b, QgsMarkerSymbol([m])) for a, b, m in items]))
        tf = text_format(5, col, bold=True, italic=True, family=FONT_C, halo=0.4)
        s = pal("\"elev_ft\" || '\\n(' || \"agl_ft\" || ')'", tf,
                Qgis.LabelPlacement.OrderedPositionsAroundPoint,
                priority="CASE WHEN \"cls\" = 'high' THEN 9 WHEN \"cls\" = 'turbine' THEN 3 ELSE 7 END")
        s.dist = 0.3
        s.multilineAlign = Qgis.LabelMultiLineAlignment.Center
        lyr.setLabeling(QgsVectorLayerSimpleLabeling(s))
        lyr.setLabelsEnabled(True)
    elif name == "junction":
        # Motorway junction: filled motorway-blue disc with the number in white.
        disc = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle, 2.6)
        disc.setColor(C["motorway"].darker(130))
        disc.setStrokeColor(QColor(255, 255, 255))
        disc.setStrokeWidth(0.15)
        lyr.setRenderer(single(QgsMarkerSymbol([disc])))
        s = pal('"name"', text_format(4.2, QColor(255, 255, 255), bold=True, family=FONT_C),
                Qgis.LabelPlacement.OverPoint, z=3, overlap=True)
        ob = s.obstacleSettings()  # keep road numbers off the disc
        ob.setFactor(2.0)
        s.setObstacleSettings(ob)
        lyr.setLabeling(QgsVectorLayerSimpleLabeling(s))
        lyr.setLabelsEnabled(True)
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
