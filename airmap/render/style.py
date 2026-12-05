"""Basic chart style for the common base-map schema (Phase 1 comparison).

Written in code for now; Phase 3 moves the style to QML files edited in QGIS
Desktop (PLAN 5.1). Rules from Phase 0: colour alpha only, no layer opacity, blend
modes or effects; road casings via symbol levels; no provider subset strings.
"""
from pathlib import Path

from qgis.core import (Qgis, QgsFillSymbol, QgsHashedLineSymbolLayer, QgsLineSymbol,
                       QgsMarkerLineSymbolLayer, QgsMarkerSymbol, QgsRuleBasedLabeling,
                       QgsEllipseSymbolLayer, QgsSimpleMarkerSymbolLayer, QgsSvgMarkerSymbolLayer,
                       QgsFontMarkerSymbolLayer,
                       QgsSymbolLayer,
                       QgsTextBackgroundSettings,
                       QgsPalLayerSettings, QgsProperty, QgsRuleBasedRenderer,
                       QgsSimpleFillSymbolLayer, QgsSimpleLineSymbolLayer,
                       QgsTextBufferSettings, QgsTextFormat, QgsVectorLayer,
                       QgsVectorLayerSimpleLabeling)
from qgis.PyQt.QtCore import QSizeF, Qt
from qgis.PyQt.QtGui import QColor, QFont

from airmap.dimensions import (FIGURES_GAP_MM, LANDMARK_MM, OBSTACLE_MM, OBSTACLE_PT,
                               SEA_MAX_SPACING_PT, SEA_PT, VRP_MARKER_MM, VRP_PAD_MM, VRP_PT,
                               VRP_TAG_MM as TAG_MM, WATER_NAME_PT)

SYMBOLS = Path(__file__).parent / "symbols"
FONT = "Fira Sans"
FONT_C = "Fira Sans Condensed"

C = {
    "sea": QColor(196, 224, 240),
    "land": QColor(255, 255, 255),
    "foreshore": QColor(172, 205, 222),  # darker than the sea, to low water (legend)
    # Relief tints as measured on the CAA chart scan over our own bands (round 6; five
    # squares agree within 2 levels), lifted so that the scan's white is white. The
    # 1400 ft tint is not on any square with a clean sample: extrapolated.
    "relief": {200: QColor(255, 255, 242), 400: QColor(255, 251, 221),
               600: QColor(251, 250, 167), 800: QColor(248, 234, 115),
               1000: QColor(246, 219, 93), 1400: QColor(238, 198, 70)},
    "contour": QColor(196, 150, 90),
    "wood": QColor(190, 224, 170),
    "urban": QColor(182, 182, 182),      # CAA: built-up areas grey (yellow is relief)
    "urban_edge": QColor(105, 105, 105),
    "water": QColor(196, 224, 240),      # inland water the same blue as the sea (CAA)
    "river": QColor(90, 160, 215),
    "coast": QColor(45, 45, 45),         # black coastline (organiser, round 3)
    "motorway": QColor(75, 135, 225),
    "primary": QColor(225, 110, 30),
    "a": QColor(240, 150, 60),
    "b": QColor(250, 220, 80),
    "minor": QColor(255, 255, 255),
    "casing": QColor(60, 60, 60),
    "rail": QColor(30, 30, 30),
    "etl": QColor(0x59, 0x50, 0x96),     # power lines #595096 (review 2)
    "aero": QColor(70, 62, 160),         # aeronautical blue-violet, as class D (VRPs)
    "station": QColor(0xdb, 0x8b, 0x4a),  # organiser, round 4
    "obstacle": QColor(70, 62, 160),     # obstacles the same purple (organiser, round 3)
    "water_name": QColor(35, 95, 165),
    "ink": QColor(0, 0, 0),
    "test": QColor(255, 0, 255),
}


COAST_MM = 0.12        # high water line (organiser, round 4: 0.22 was too thick)


# VRP symbol and name box. The box position and size per VRP come from the aero build
# (airmap/aero/vrp_place.py). debug_alpha > 0 shows the obstacle footprint.
VRP = {"marker": VRP_MARKER_MM, "stroke": 0.25, "size": VRP_PT, "pad": VRP_PAD_MM,
       "debug_alpha": 0}


def fill(color, outline=None, width=0.0):
    sl = QgsSimpleFillSymbolLayer(color)
    if outline is None:
        sl.setStrokeStyle(Qt.PenStyle.NoPen)
    else:
        sl.setStrokeColor(outline)
        sl.setStrokeWidth(width)
    return QgsFillSymbol([sl])


def line(color, width, style=Qt.PenStyle.SolidLine, cap=Qt.PenCapStyle.RoundCap):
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


def dashes(color, width, dash, gap):
    sl = QgsSimpleLineSymbolLayer(color, width)
    sl.setUseCustomDashPattern(True)
    sl.setCustomDashVector([dash, gap])
    sl.setCustomDashPatternUnit(Qgis.RenderUnit.Millimeters)
    sl.setPenCapStyle(Qt.PenCapStyle.FlatCap)
    return sl


def ticks(interval=6.0, length=1.3, width=0.3):
    """Railway cross-ticks at a regular interval (CAA legend)."""
    h = QgsHashedLineSymbolLayer(True, interval)
    h.setIntervalUnit(Qgis.RenderUnit.Millimeters)
    h.setOffsetAlongLine(interval / 2)
    h.setHashLength(length)
    h.setHashLengthUnit(Qgis.RenderUnit.Millimeters)
    h.setSubSymbol(QgsLineSymbol([line(C["rail"], width, cap=Qt.PenCapStyle.FlatCap)]))
    return h


def single(sym):
    return QgsRuleBasedRenderer(sym)


def labels(lyr, expr, tf, placement, show=None, priority=None, line_repeat_mm=None,
           obstacle=True, vary=None):
    """vary: {label property: expression} for settings that differ by feature."""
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
    for prop, e in (vary or {}).items():
        s.dataDefinedProperties().setProperty(prop, QgsProperty.fromExpression(e))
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
    elif name == "coastline":
        # The land layer again, outline only, above foreshore and water: the high-water
        # line, including round inlets.
        lyr.setRenderer(single(fill(QColor(0, 0, 0, 0), C["coast"], COAST_MM)))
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
            # Dismantled railway: dashed black, a key feature for pilots (round 3).
            ("disused", "\"kind\" = 'disused'", QgsLineSymbol([dashes(C["rail"], 0.45, 2.2, 1.2)])),
            ("tunnel", "\"kind\" = 'tunnel'",
             QgsLineSymbol([line(C["rail"], 0.3, Qt.PenStyle.DashLine, Qt.PenCapStyle.FlatCap)]))]))
    elif name == "station":
        dot = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle, 1.5)
        dot.setColor(C["station"])
        dot.setStrokeColor(C["ink"])
        dot.setStrokeWidth(0.12)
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
               priority="1", line_repeat_mm=90, obstacle=False)
        # Organiser, Phase 3 round 1: numbers in the road's colour (darkened slightly to
        # read on the white halo); fewer where cluttered: longer repeat, lowest
        # priority, and no label on roads shorter than 25 mm on the sheet.
        ps = lyr.labeling().settings()
        ps.minFeatureSize = 25
        cols = {k: C[k].darker(115) for k in ("motorway", "primary", "a")}
        ps.dataDefinedProperties().setProperty(
            QgsPalLayerSettings.Property.Color, QgsProperty.fromExpression(
                "CASE " + " ".join(f"WHEN \"cls\" = '{k}' THEN color_rgb({c.red()},{c.green()},{c.blue()})"
                                   for k, c in cols.items()) + " ELSE color_rgb(0,0,0) END"))
        lyr.setLabeling(QgsVectorLayerSimpleLabeling(ps))
    elif name == "roundabout":
        # A ring in the colour of its road, larger than life so it reads from the chart
        # (organiser, rounds 1 and 2).
        items = []
        for cls in ("motorway", "primary", "a", "b"):
            outer = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle, 1.8)
            outer.setColor(C[cls])
            outer.setStrokeColor(C["casing"])
            outer.setStrokeWidth(0.15)
            hole = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle, 0.7)
            hole.setColor(QColor(255, 255, 255))
            hole.setStrokeColor(C["casing"])
            hole.setStrokeWidth(0.12)
            items.append((cls, f"\"cls\" = '{cls}'", QgsMarkerSymbol([outer, hole])))
        lyr.setRenderer(rules(items))
    elif name == "cliff":
        # Teeth along the cliff top, pointing down the face (to the right of the line).
        tooth = QgsMarkerSymbol.createSimple(
            {"name": "triangle", "size": "0.7", "color": "0,0,0", "outline_style": "no",
             "angle": "180"})
        teeth = QgsMarkerLineSymbolLayer(True, 1.6)
        teeth.setSubSymbol(tooth)
        lyr.setRenderer(single(QgsLineSymbol([teeth])))
    elif name == "water_name":
        # Bays, seas and lakes: blue italic, centred where the build put them; shown
        # only where there is room.
        lyr.setRenderer(single(QgsMarkerSymbol.createSimple({"size": "0"})))
        s = pal('"name"', text_format(WATER_NAME_PT, C["water_name"], italic=True, halo=0.3),
                Qgis.LabelPlacement.OverPoint, priority="3")
        s.multilineAlign = Qgis.LabelMultiLineAlignment.Center
        lyr.setLabeling(QgsVectorLayerSimpleLabeling(s))
        lyr.setLabelsEnabled(True)
    elif name == "sea_name":
        # Large waters (THE SOLENT): blue capitals spread along the water (round 3).
        lyr.setRenderer(single(QgsLineSymbol([line(QColor(0, 0, 0, 0), 0.0)])))
        tf = text_format(SEA_PT, C["water_name"], italic=False, halo=0.3)
        f = tf.font()
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, SEA_MAX_SPACING_PT)
        tf.setFont(f)
        s = pal('upper("name")', tf, Qgis.LabelPlacement.Curved, priority="8")
        # The build chooses the spacing from the length of water available.
        dd = s.dataDefinedProperties()
        dd.setProperty(QgsPalLayerSettings.Property.FontLetterSpacing,
                       QgsProperty.fromExpression('"spacing"'))
        dd.setProperty(QgsPalLayerSettings.Property.FontWordSpacing,
                       QgsProperty.fromExpression('"spacing" * 2'))
        ls = s.lineSettings()
        ls.setPlacementFlags(Qgis.LabelLinePlacementFlag.OnLine)
        s.setLineSettings(ls)
        lyr.setLabeling(QgsVectorLayerSimpleLabeling(s))
        lyr.setLabelsEnabled(True)
    elif name == "river_name":
        lyr.setRenderer(single(QgsLineSymbol([line(QColor(0, 0, 0, 0), 0.0)])))
        labels(lyr, '"name"', text_format(5.5, C["water_name"], italic=True, halo=0.3),
               Qgis.LabelPlacement.Curved, priority="1", line_repeat_mm=120, obstacle=False)
    elif name == "place":
        lyr.setRenderer(single(QgsMarkerSymbol.createSimple({"size": "0"})))
        labels(lyr, '"name"', text_format(6, bold=True, halo=0.4),
               Qgis.LabelPlacement.OrderedPositionsAroundPoint,
               show='"rank" <= 3 OR "rank" = 5', priority='11 - "rank"')
        # Kept quieter than the aeronautical layer (review 3): city 7.5 pt bold,
        # town 6.5 pt bold, village 5 pt regular dark grey, water 5 pt blue italic.
        ps = lyr.labeling().settings()
        dd = ps.dataDefinedProperties()
        dd.setProperty(QgsPalLayerSettings.Property.Size, QgsProperty.fromExpression(
            'CASE WHEN "rank" = 1 THEN 7.5 WHEN "rank" = 2 THEN 6.5 ELSE 5 END'))
        dd.setProperty(QgsPalLayerSettings.Property.Bold,
                       QgsProperty.fromExpression('"rank" <= 2'))
        # Water names (rank 5): blue italic, as on the chart.
        dd.setProperty(QgsPalLayerSettings.Property.Italic,
                       QgsProperty.fromExpression('"rank" = 5'))
        wc = C["water_name"]
        dd.setProperty(QgsPalLayerSettings.Property.Color, QgsProperty.fromExpression(
            f'CASE WHEN "rank" = 5 THEN color_rgb({wc.red()},{wc.green()},{wc.blue()}) '
            "WHEN \"rank\" <= 2 THEN color_rgb(0,0,0) ELSE color_rgb(55,55,55) END"))
        lyr.setLabeling(QgsVectorLayerSimpleLabeling(ps))
    elif name == "landmark":
        dia = QgsMarkerSymbol.createSimple(
            {"name": "diamond", "size": "1.4", "color": "120,40,160",
             "outline_color": "255,255,255", "outline_width": "0.15"})
        # Motorway services: blue diamond with a white S (organiser, round 1).
        sd = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Diamond, 3.6)
        sd.setColor(C["motorway"].darker(130))
        sd.setStrokeColor(QColor(255, 255, 255))
        sd.setStrokeWidth(0.15)
        letter = QgsFontMarkerSymbolLayer(FONT_C, "S", 2.2, QColor(255, 255, 255))
        letter.setFontStyle("Bold")
        # Lighthouses and windmills: symbols after the legend, no text (organiser, round 4).
        drawn = [(k, f"\"cls\" = '{k}'",
                  QgsMarkerSymbol([svg(f"{k}.svg", LANDMARK_MM, C["ink"], False)]))
                 for k in ("lighthouse", "windmill")]
        # Power stations: a small black square and the words, as on the chart.
        square = QgsMarkerSymbol.createSimple(
            {"name": "square", "size": "1.2", "color": "0,0,0", "outline_style": "no"})
        lyr.setRenderer(rules([("services", "\"cls\" = 'services'", QgsMarkerSymbol([sd, letter])),
                               *drawn,
                               ("power", "\"cls\" = 'power_station'", square),
                               ("other", "\"cls\" NOT IN ('services','lighthouse','windmill',"
                                "'power_station')", dia)]))
        abbrev = ("map_get(map('racecourse',"
                  "'Racecourse','hill_figure','Hill fig','hill_fort','Fort',"
                  "'power_station','Power\\nStation','mineshaft','Mine','aerodrome','AD'), \"cls\")")
        words = text_format(4.5, QColor(120, 40, 160), bold=True, family=FONT_C, halo=0.4)
        labels(lyr, abbrev, words,
               Qgis.LabelPlacement.OrderedPositionsAroundPoint, priority="9",
               vary={QgsPalLayerSettings.Property.Color:
                     "if(\"cls\" = 'power_station', '0,0,0', '120,40,160')",
                     QgsPalLayerSettings.Property.Bold: "\"cls\" <> 'power_station'"})
    elif name == "landmark_line":
        lyr.setRenderer(rules([
            ("runway", "\"cls\" = 'runway'", QgsLineSymbol([line(QColor(120, 40, 160), 0.5)]))]))
    elif name == "vrp_leader":
        lyr.setRenderer(single(QgsLineSymbol([line(C["aero"], 0.25, cap=Qt.PenCapStyle.FlatCap)])))
    elif name == "vrp":
        # CAA legend: white-filled circle with cross; name boxed, centred and wrapped;
        # "VRP" on the box's top edge. The build places each box (dx, top, w, h in mm,
        # y down) clear of airspace lines.
        circ = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle, VRP["marker"])
        circ.setColor(QColor(255, 255, 255))
        circ.setStrokeColor(C["aero"])
        circ.setStrokeWidth(VRP["stroke"])
        cross = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Cross, VRP["marker"])
        cross.setStrokeColor(C["aero"])
        cross.setStrokeWidth(VRP["stroke"])
        # Invisible rectangle covering box and tag: point symbols are label obstacles,
        # so other names keep clear of the box (QGIS ignores label backgrounds there).
        foot = QgsEllipseSymbolLayer()
        foot.setShape(QgsEllipseSymbolLayer.Shape.Rectangle)
        foot.setFillColor(QColor(255, 0, 0, VRP["debug_alpha"]))
        foot.setStrokeStyle(Qt.PenStyle.NoPen)
        for prop, expr in [(QgsSymbolLayer.Property.Width, '"w"'),
                           (QgsSymbolLayer.Property.Height, f'"h" + {TAG_MM}'),
                           (QgsSymbolLayer.Property.Offset,
                            f'array("dx", "top" + ("h" - {TAG_MM}) / 2)')]:
            foot.setDataDefinedProperty(prop, QgsProperty.fromExpression(expr))
        lyr.setRenderer(single(QgsMarkerSymbol([foot, circ, cross])))
        def at(settings, y):
            settings.offsetUnits = Qgis.RenderUnit.Millimeters
            settings.dataDefinedProperties().setProperty(
                QgsPalLayerSettings.Property.OffsetXY,
                QgsProperty.fromExpression(f"to_string(\"dx\") || ',' || to_string({y})"))
            return settings
        tf = text_format(VRP["size"], C["aero"], bold=True, family=FONT_C)
        tf.setLineHeight(0.85)
        name = at(pal('"label"', boxed(tf, C["aero"], VRP["pad"]), Qgis.LabelPlacement.OverPoint,
                      quadrant=Qgis.LabelQuadrantPosition.Below, z=1, overlap=True),
                  f'"top" + {VRP["pad"][1]}')
        name.multilineAlign = Qgis.LabelMultiLineAlignment.Center
        ob = name.obstacleSettings()  # the VRP features (with box footprint) repel names
        ob.setFactor(2.0)
        name.setObstacleSettings(ob)
        tag = at(pal("'VRP'", text_format(VRP["size"], C["aero"], bold=True, family=FONT_C,
                                          halo=0.35),
                     Qgis.LabelPlacement.OverPoint, quadrant=Qgis.LabelQuadrantPosition.Over,
                     z=2, overlap=True, obstacle=False), '"top"')
        rule_labels(lyr, [name, tag])
    elif name == "obstacle":
        # NATS obstacles (all >= 300 ft AGL): legend-style glyphs, italic AMSL over (AGL).
        col = C["obstacle"]
        items = [("turbine", "\"cls\" = 'turbine'",
                  svg("turbine.svg", OBSTACLE_MM["turbine"], col))]
        # Mast symbols twice the Phase 1 size (organiser, round 3).
        for cls in ("single", "multiple", "high"):
            size = OBSTACLE_MM[cls]
            stem = "multi" if cls == "multiple" else cls
            for lit in (0, 1):
                f = f"obstacle_{stem}{'_lit' if lit else ''}.svg"
                items.append((f"{cls}{' lit' if lit else ''}",
                              f"\"cls\" = '{cls}' AND \"lit\" = {lit}", svg(f, size, col)))
        lyr.setRenderer(rules([(a, b, QgsMarkerSymbol([m])) for a, b, m in items]))
        tf = text_format(OBSTACLE_PT, col, bold=True, italic=True, family=FONT_C, halo=0.4)
        s = pal("\"elev_ft\" || '\\n(' || \"agl_ft\" || ')'", tf,
                Qgis.LabelPlacement.OrderedPositionsAroundPoint,
                priority="CASE WHEN \"cls\" = 'high' THEN 9 WHEN \"cls\" = 'turbine' THEN 3 ELSE 7 END")
        # North of the symbol (organiser, round 4); elsewhere only if that is taken.
        # Distances are from the symbol bounds, which QGIS takes as centred on the
        # obstacle although the symbol stands on it (checked in 3.44): half the symbol's
        # height (= its width) is added so that the figures clear its top.
        s.dataDefinedProperties().setProperty(
            QgsPalLayerSettings.Property.LabelDistance, QgsProperty.fromExpression(
                "CASE " + " ".join(f"WHEN \"cls\" = '{k}' THEN {w + FIGURES_GAP_MM:.2f}"
                                   for k, w in OBSTACLE_MM.items()) + " END"))
        s.distUnits = Qgis.RenderUnit.Millimeters
        s.offsetType = Qgis.LabelOffsetType.FromSymbolBounds
        P = Qgis.LabelPredefinedPointPosition
        s.pointSettings().setPredefinedPositionOrder(
            [P.TopMiddle, P.TopSlightlyRight, P.TopSlightlyLeft, P.TopRight, P.TopLeft,
             P.MiddleRight, P.MiddleLeft, P.BottomMiddle])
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


# --- Phase 2 review styles for the aeronautical layers (build/aero/aero.gpkg) ---------
# Minimal and provisional: enough to check positions, limits and selection against the
# chart. Phase 3 replaces these with the CAA-style symbology.
AERO = {"cas": QColor(30, 70, 170), "atz": QColor(30, 70, 170), "danger": QColor(200, 20, 40),
        "matz": QColor(110, 60, 160), "tmz": QColor(90, 90, 90), "site": QColor(20, 110, 60),
        "aerodrome": QColor(30, 70, 170), "cable": QColor(200, 20, 40)}


def aero_style(lyr, name, overlay=False):
    """Style an aero.gpkg layer. overlay=True: magenta outlines for use over the scan."""
    mag = C["test"]
    def outline(col, w, dash=False):
        sl = QgsSimpleFillSymbolLayer(QColor(0, 0, 0, 0))
        sl.setStrokeColor(mag if overlay else col)
        sl.setStrokeWidth(w)
        if dash:
            sl.setStrokeStyle(Qt.PenStyle.DashLine)
        return QgsFillSymbol([sl])
    if name == "airspace":
        lyr.setRenderer(rules([
            ("cas", "\"layer\" = 'cas'", outline(AERO["cas"], 0.45)),
            ("atz", "\"layer\" = 'atz' AND NOT \"atz_hidden\"", outline(AERO["atz"], 0.3)),
            ("pr/d notam", "\"layer\" IN ('danger','restricted','prohibited') AND \"notam_only\"",
             outline(AERO["danger"], 0.35, dash=True)),
            ("pr/d", "\"layer\" IN ('danger','restricted','prohibited') AND NOT \"notam_only\"",
             outline(AERO["danger"], 0.35)),
            ("tmz/rmz", "\"layer\" IN ('tmz','rmz')", outline(AERO["tmz"], 0.3, dash=True)),
            ("para/hg", "\"layer\" IN ('parachute','hang_glider')", outline(AERO["site"], 0.3)),
        ]))
        if overlay:
            return
        expr = ("CASE WHEN \"layer\" = 'cas' THEN \"label\" "
                "WHEN \"layer\" IN ('danger','restricted','prohibited') THEN \"ident\" || '/' || "
                "CASE WHEN \"ocnl\" THEN format_number(to_int(\"upper_normal\") / 1000.0, 1) "
                "|| ' OCNL/' ELSE '' END || "
                "CASE WHEN \"upper\" LIKE 'FL%' OR \"upper\" = 'UNL' THEN \"upper\" ELSE "
                "format_number(\"upper_ft\" / 1000.0, 1) END "
                "WHEN \"layer\" IN ('tmz','rmz') THEN upper(\"layer\") END")
        labels(lyr, expr, text_format(5, AERO["cas"], bold=True, family=FONT_C, halo=0.4),
               Qgis.LabelPlacement.Horizontal, priority="8",
               show="\"layer\" NOT IN ('atz','parachute','hang_glider') OR \"layer\" IS NULL")
    elif name == "matz":
        lyr.setRenderer(single(outline(AERO["matz"], 0.3, dash=True)))
    elif name == "site":
        dot = QgsMarkerSymbol.createSimple({"name": "circle", "size": "2.2",
                                            "color": "255,255,255,0",
                                            "outline_color": "255,0,255" if overlay else "20,110,60",
                                            "outline_width": "0.3"})
        lyr.setRenderer(single(dot))
        if overlay:
            return
        expr = ("CASE WHEN \"kind\" = 'glider' THEN 'G' || coalesce(' ' || \"winch_label\", '') "
                "WHEN \"kind\" = 'microlight' THEN 'M' WHEN \"kind\" = 'parachute' THEN 'P' "
                "WHEN \"kind\" = 'hang_glider' THEN coalesce(\"elevation_ft\" || ' ', '') || "
                "\"winch_label\" WHEN \"training\" AND \"unusual\" THEN 'T U' "
                "WHEN \"training\" THEN 'T' WHEN \"unusual\" THEN 'U' END")
        labels(lyr, expr, text_format(5, AERO["site"], bold=True, family=FONT_C, halo=0.4),
               Qgis.LabelPlacement.OrderedPositionsAroundPoint, priority="8")
    elif name == "aerodrome":
        cols = {"licensed": "30,70,170", "military": "200,20,40", "unlicensed": "120,120,120",
                "heliport": "30,70,170", "disused": "160,160,160"}
        lyr.setRenderer(rules([
            (k, f"\"category\" = '{k}'", QgsMarkerSymbol.createSimple(
                {"name": "square" if k == "heliport" else "circle", "size": "2.0",
                 "color": "255,255,255", "outline_color": "255,0,255" if overlay else v,
                 "outline_width": "0.35"})) for k, v in cols.items()]))
        if not overlay:
            labels(lyr, "\"name\"", text_format(4.5, AERO["aerodrome"], family=FONT_C, halo=0.4),
                   Qgis.LabelPlacement.OrderedPositionsAroundPoint, priority="5",
                   show="\"category\" <> 'disused'")
    elif name == "runway":
        lyr.setRenderer(single(QgsLineSymbol([line(mag if overlay else AERO["aerodrome"], 0.5)])))
    elif name == "wind_farm":
        lyr.setRenderer(single(outline(C["obstacle"], 0.2, dash=True)))
    elif name == "cable":
        lyr.setRenderer(single(QgsLineSymbol([line(mag if overlay else AERO["cable"], 0.3,
                                                   Qt.PenStyle.DashLine)])))
    else:
        raise KeyError(name)
