"""Phase 3 aeronautical chart style (PLAN 6.1), after the CAA 1:250,000 legend (3.1).

Layers come from build/aero/aero.gpkg, including the chart-ready geometry from
airmap/aero/bands.py. PDF rules (PLAN 5.7): colour alpha only; no layer opacity,
blend modes or effects. Symbols are original artwork; conventions follow the legend:

  CAS        translucent class-coloured wide band inside the extremity, narrow band at
             level changes; label "NAME [class] limits" along the band
  SFC tint   surface-based CAS and ATZs
  ATZ        magenta dotted circle; overlapping zones share one outline
  MATZ       blue-violet dotted outline of the amalgamated zones, faint fill
  TMZ/RMZ    scalloped boundary (TMZ magenta, RMZ blue-violet), scallops inside
  P/R/D      crimson boundary (broken when activated by NOTAM) with a hatched inside
             band; label "ident/upper"
  Sites      G and M circles, parachute and hang-glider glyphs, T/U marks
  Aerodromes runway patterns (civil blue-violet, government magenta), minor
             aerodrome circle, heliport H, disused dashed circle
"""
from qgis.core import (Qgis, QgsFillSymbol, QgsFontMarkerSymbolLayer, QgsSimpleLineSymbolLayer,
                       QgsLinePatternFillSymbolLayer, QgsLineSymbol, QgsMarkerLineSymbolLayer,
                       QgsMarkerSymbol, QgsPalLayerSettings, QgsProperty,
                       QgsSimpleFillSymbolLayer, QgsSimpleMarkerSymbolLayer,
                       QgsVectorLayerSimpleLabeling)
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor

from airmap.dimensions import CAS_PT
from airmap.render import style as S

FONT_C = S.FONT_C


def rgba(r, g, b, a=255):
    return QColor(r, g, b, a)


AC = {
    "civil": rgba(70, 62, 160),        # blue-violet: civil aerodromes, sites, class D/E
    "gov": rgba(170, 25, 105),         # magenta: government aerodromes, class A, ATZ
    "prd": rgba(0x91, 0x29, 0x58),     # #912958 (organiser, round 1): P/R/D boundaries
    "tmz": rgba(190, 40, 140, 170),
    "rmz": rgba(90, 80, 185, 170),
    "atz": rgba(0x91, 0x29, 0x58),     # #912958 (organiser, round 1)
    "sfc": rgba(150, 110, 170, 58),    # surface tint: CAS to the ground and ATZs
    "matz_fill": rgba(110, 100, 190, 42),
    "farm": rgba(110, 100, 190, 60),
    "disused": rgba(120, 112, 175),
    "unknown": rgba(230, 0, 230),      # airspace of a kind the build does not know
}
# Band colour (translucent) and label colour per class. C has no legend entry; it is
# drawn like D until the organiser decides otherwise.
# Round 4: darker shade, slightly more transparent.
BAND = {"A": rgba(135, 10, 80, 130), "C": rgba(48, 40, 122, 130),
        "D": rgba(48, 40, 122, 130), "E": rgba(92, 82, 165, 105)}
TEXT = {"A": rgba(150, 20, 90), "C": rgba(60, 52, 150), "D": rgba(60, 52, 150),
        "E": rgba(95, 85, 180)}

# Organiser, round 2: airspace labels and aerodrome names twice the round 1 size;
# round 3: airspace labels back to two thirds of that; round 4: aerodrome names two
# thirds too.
LABEL_PT = {"cas": CAS_PT, "prd": 8.67, "aerodrome": 7.9, "site": 8.0, "small": 5.0,
            "disused": 6.0, "rmz": 8.0}
HALO = 0.45


def hexc(c):
    return c.name()  # '#rrggbb'


def _case(attr, table, default):
    return ("CASE " + " ".join(f"WHEN \"{attr}\" = '{k}' THEN '{v}'" for k, v in table.items())
            + f" ELSE '{default}' END")


def _fill(color, outline=None, width=0.0, style=Qt.PenStyle.SolidLine):
    sl = QgsSimpleFillSymbolLayer(color)
    if outline is None:
        sl.setStrokeStyle(Qt.PenStyle.NoPen)
    else:
        sl.setStrokeColor(outline)
        sl.setStrokeWidth(width)
        sl.setStrokeStyle(style)
    return sl


def _nofill(outline, width, style=Qt.PenStyle.SolidLine):
    return _fill(QColor(0, 0, 0, 0), outline, width, style)


# Dot size and spacing, mm (organiser, round 1: fewer, larger dots).
# Round 4: 10% smaller, with a gap about equal to the dot.
DOTS = {"atz": (1.44, 2.9), "matz": (1.35, 2.7)}
RUNWAY_MM, RUNWAY_EDGE_MM = 0.45, 0.15
PRD_LINE_MM, PRD_NOTAM_MM = 0.6, 0.75   # round 4: half as thick again


def _dashed(color, width, dash=3.0, gap=1.5):
    """Danger-area NOTAM boundary: thicker, longer dashes (organiser, round 1)."""
    line = QgsSimpleLineSymbolLayer(color, width)
    line.setUseCustomDashPattern(True)
    line.setCustomDashVector([dash, gap])
    line.setCustomDashPatternUnit(Qgis.RenderUnit.Millimeters)
    line.setPenCapStyle(Qt.PenCapStyle.FlatCap)
    return line


def _dots(color, size=0.55, interval=1.1):
    m = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle, size)
    m.setColor(color)
    m.setStrokeStyle(Qt.PenStyle.NoPen)
    ml = QgsMarkerLineSymbolLayer(True, interval)
    ml.setSubSymbol(QgsMarkerSymbol([m]))
    return ml


def _scallops(color, size=2.2):
    """Semicircles along the boundary, bulging inwards (forceRHR; checked 2026-12-04:
    unrotated semicircles sit outside)."""
    m = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.SemiCircle, size)
    m.setColor(color)
    m.setStrokeStyle(Qt.PenStyle.NoPen)
    m.setAngle(180)
    ml = QgsMarkerLineSymbolLayer(True, size)
    ml.setSubSymbol(QgsMarkerSymbol([m]))
    return ml


def _hatch(color, spacing=1.0, width=0.28, angle=45):
    h = QgsLinePatternFillSymbolLayer()
    h.setLineAngle(angle)
    h.setDistance(spacing)
    h.setDistanceUnit(Qgis.RenderUnit.Millimeters)
    h.setSubSymbol(QgsLineSymbol([S.line(color, width, cap=Qt.PenCapStyle.FlatCap)]))
    return h


def _invisible():
    m = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle, 0.1)
    m.setColor(QColor(0, 0, 0, 0))
    m.setStrokeStyle(Qt.PenStyle.NoPen)
    return m


# Circle round glider and hang/para gliding winch sites: 1 NM radius, 14.8 mm at
# 1:250,000. Measured on the chart scan (Limerstone Down and Upavon: 14.6 mm, 2026-12-04).
# Pilots avoid the circle, so its size matters. No fill.
SITE_RING_MM = 1852 * 2 / 250


def _ring(color):
    c = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle, SITE_RING_MM)
    c.setColor(QColor(0, 0, 0, 0))
    c.setStrokeColor(color)
    c.setStrokeWidth(0.4)
    return c


def _letter_circle(letter, color, size=4.4, letter_size=3.4):
    c = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle, size)
    c.setColor(QColor(255, 255, 255, 0))
    c.setStrokeColor(color)
    c.setStrokeWidth(0.35)
    f = QgsFontMarkerSymbolLayer(FONT_C, letter, letter_size, color)
    f.setFontStyle("Bold")
    return [c, f]


def _tf(size, color, bold=True, italic=False, html=False):
    tf = S.text_format(size, color, bold=bold, italic=italic, family=FONT_C, halo=HALO)
    tf.setAllowHtmlFormatting(html)
    return tf


def _rule_symbols(items, fill=True):
    """items: (label, filter, [symbol layers]) -> rule-based renderer."""
    mk = QgsFillSymbol if fill else QgsMarkerSymbol
    return S.rules([(a, b, mk(layers)) for a, b, layers in items])


def _labels(lyr, settings, blocking=False):
    """Simple labelling; with blocking=True every feature (also those whose label is
    empty) is also an obstacle that other labels keep off: QGIS registers no obstacle
    for a feature whose label text is NULL, so labels would cover the glyph."""
    if not blocking:
        lyr.setLabeling(QgsVectorLayerSimpleLabeling(settings))
    else:
        block = QgsPalLayerSettings(settings)
        block.drawLabels = False
        block.fieldName = "'x'"
        block.isExpression = True
        block.dataDefinedProperties().setProperty(QgsPalLayerSettings.Property.Show,
                                                  QgsProperty.fromValue(True))
        S.rule_labels(lyr, [settings, block])
    lyr.setLabelsEnabled(True)


def _color_by(settings, expr):
    settings.dataDefinedProperties().setProperty(QgsPalLayerSettings.Property.Color,
                                                 QgsProperty.fromExpression(expr))


def cas_label_expr():
    """'SOLENT CTA [D] 2000'+' with the class letter reversed out of a box (HTML)."""
    bg = _case("cls", {k: hexc(v) for k, v in TEXT.items()}, hexc(TEXT["D"]))
    return ("\"name\" || ' <span style=\"background-color:' || " + bg +
            " || ';color:#ffffff\">&nbsp;' || \"cls\" || '&nbsp;</span> ' || \"limits\"")


def text_color_expr(table, attr="cls", default=None):
    default = default or next(iter(table.values()))
    return ("CASE " + " ".join(
        f"WHEN \"{attr}\" = '{k}' THEN color_rgb({c.red()},{c.green()},{c.blue()})"
        for k, c in table.items())
        + f" ELSE color_rgb({default.red()},{default.green()},{default.blue()}) END")


def style(lyr, name):
    """Style a chart layer from aero.gpkg by its layer name."""
    if name == "sfc_tint":
        lyr.setRenderer(S.single(QgsFillSymbol([_fill(AC["sfc"])])))
    elif name == "matz_union":
        sym = QgsFillSymbol([_fill(AC["matz_fill"]), _dots(AC["civil"], *DOTS["matz"])])
        lyr.setRenderer(S.single(sym))
    elif name == "atz_union":
        # Overlapping and touching ATZs share one outline (bands.merged_outline).
        sym = QgsFillSymbol([_dots(AC["atz"], *DOTS["atz"])])
        sym.setForceRHR(True)
        lyr.setRenderer(S.single(sym))
    elif name == "cas_band":
        lyr.setRenderer(_rule_symbols([(c, f"\"cls\" = '{c}'", [_fill(col)])
                                       for c, col in BAND.items()]))
    elif name == "cas_region":
        lyr.setRenderer(_rule_symbols([
            # Darker line on the boundary itself (organiser, round 1).
            (c, f"\"cls\" = '{c}'", [_nofill(TEXT[c], 0.3)]) for c in BAND]))
    elif name == "cas_label_line":
        lyr.setRenderer(S.single(QgsLineSymbol([S.line(QColor(0, 0, 0, 0), 0.0)])))
        s = S.pal(cas_label_expr(), _tf(LABEL_PT["cas"], TEXT["D"], html=True),
                  Qgis.LabelPlacement.Curved, priority="10")
        ls = s.lineSettings()
        ls.setPlacementFlags(Qgis.LabelLinePlacementFlag.OnLine)
        s.setLineSettings(ls)
        s.repeatDistance = 110
        s.repeatDistanceUnit = Qgis.RenderUnit.Millimeters
        s.maxCurvedCharAngleIn = 25
        s.maxCurvedCharAngleOut = -25
        # The build directs each label line the way it should read (bands.orient).
        s.upsidedownLabels = Qgis.UpsideDownLabelHandling.AlwaysAllowUpsideDown
        _color_by(s, text_color_expr(TEXT))
        _labels(lyr, s)
    elif name == "cas_label_point":
        lyr.setRenderer(S.single(QgsMarkerSymbol.createSimple({"size": "0"})))
        s = S.pal(cas_label_expr(), _tf(LABEL_PT["cas"], TEXT["D"], html=True),
                  Qgis.LabelPlacement.OverPoint, priority="10")
        _color_by(s, text_color_expr(TEXT))
        _labels(lyr, s)
    elif name == "prd_band":
        p = AC["prd"]
        lyr.setRenderer(S.single(QgsFillSymbol([_hatch(rgba(p.red(), p.green(), p.blue(), 170))])))
    elif name == "airspace":
        dash = Qt.PenStyle.DashLine
        lyr.setRenderer(_rule_symbols([
            ("P/R/D NOTAM", "\"layer\" IN ('danger','restricted','prohibited') AND \"notam_only\"",
             [_dashed(AC["prd"], PRD_NOTAM_MM)]),
            ("P/R/D", "\"layer\" IN ('danger','restricted','prohibited') AND NOT \"notam_only\"",
             [_nofill(AC["prd"], PRD_LINE_MM)]),
            ("TMZ", "\"layer\" = 'tmz'", [_scallops(AC["tmz"])]),
            ("RMZ", "\"layer\" = 'rmz'", [_scallops(AC["rmz"])]),
            ("parachute", "\"layer\" = 'parachute'", [_nofill(AC["civil"], 0.3)]),
            # A kind of airspace the build does not know (select.py): drawn so that it
            # cannot be missed, with its name and limits.
            ("unclassified", "\"layer\" = 'unclassified'", [_dashed(AC["unknown"], 0.9, 4.0, 1.5)]),
            # Hang-glider sites: the AIXM 2 NM circle is not drawn; the chart shows a
            # fixed-size site symbol (site layer, HG_SYMBOL_MM). Organiser, 2026-12-04.
        ]))
        for rule in lyr.renderer().rootRule().children():
            rule.symbol().setForceRHR(True)
        expr = ("\"ident\" || '/' || "
                "CASE WHEN \"ocnl\" THEN format_number(to_int(\"upper_normal\") / 1000.0, 1) "
                "|| ' OCNL/' ELSE '' END || "
                "CASE WHEN \"upper\" LIKE 'FL%' OR \"upper\" IN ('UNL', '?') THEN \"upper\" "
                "ELSE format_number(\"upper_ft\" / 1000.0, 1) || "
                "CASE WHEN \"upper\" LIKE '%AGL' THEN ' AGL' ELSE '' END END")
        s = S.pal(f"CASE WHEN \"layer\" IN ('danger','restricted','prohibited') THEN {expr} "
                  "WHEN \"layer\" IN ('tmz','rmz') THEN upper(\"layer\") "
                  "WHEN \"layer\" = 'unclassified' THEN \"label\" END",
                  _tf(LABEL_PT["prd"], AC["prd"]), Qgis.LabelPlacement.Horizontal,
                  priority="10")
        _color_by(s, "CASE WHEN \"layer\" = 'unclassified' THEN color_rgb(230,0,230) "
                     "WHEN \"layer\" = 'tmz' THEN color_rgb(170,25,120) "
                     "WHEN \"layer\" = 'rmz' THEN color_rgb(70,62,160) "
                     "ELSE color_rgb(145,41,88) END")
        _labels(lyr, s)
    elif name == "matz":
        # Parts are drawn by matz_union; this layer only carries the label on the core.
        lyr.setRenderer(S.single(QgsFillSymbol([_fill(QColor(0, 0, 0, 0))])))
        s = S.pal("'MATZ'", _tf(LABEL_PT["small"] + 0.5, AC["civil"]),
                  Qgis.LabelPlacement.Horizontal, priority="6", show="\"part\" = 'core'")
        _labels(lyr, s)
    elif name == "wind_farm":
        lyr.setRenderer(_rule_symbols([
            ("major", "\"major\"", [_fill(AC["farm"], S.C["obstacle"], 0.15)]),
            ("minor", "NOT \"major\"", [_fill(QColor(0, 0, 0, 0))])]))
    elif name == "cable":
        lyr.setRenderer(S.single(QgsLineSymbol([S.line(S.C["obstacle"], 0.3)])))
    elif name == "obstacle":
        S.style(lyr, "obstacle")
        # Major wind farms are drawn as an area with the highest turbine; in any farm
        # only the highest turbine is labelled.
        root = lyr.renderer().rootRule()
        for rule in root.children():
            rule.setFilterExpression(f"({rule.filterExpression()}) AND "
                                     "NOT (\"farm_major\" AND NOT \"farm_top\")")
        s = lyr.labeling().settings()
        # Obstacle heights are always printed: overlap other text when there is no room.
        s.placementSettings().setOverlapHandling(Qgis.LabelOverlapHandling.AllowOverlapIfRequired)
        s.priority = 10
        s.dataDefinedProperties().setProperty(
            QgsPalLayerSettings.Property.Show,
            QgsProperty.fromExpression("\"farm\" = 0 OR \"farm_top\""))
        _labels(lyr, s)
    elif name == "runway":
        # On a filled field the runway is white (round 4), thin, edged in the colour
        # of the aerodrome (round 6).
        def edged(col):
            sym = QgsLineSymbol([S.line(col, RUNWAY_MM + 2 * RUNWAY_EDGE_MM, cap=Qt.PenCapStyle.FlatCap),
                                 S.line(QColor(255, 255, 255), RUNWAY_MM, cap=Qt.PenCapStyle.FlatCap)])
            sym.symbolLayer(0).setRenderingPass(0)
            sym.symbolLayer(1).setRenderingPass(1)
            return sym
        items = [(f"on field {label}", f"\"on_field\" AND {expr}", edged(col))
                 for label, expr, col in [
                     ("military", "\"category\" = 'military'", AC["gov"]),
                     ("other", "\"category\" <> 'military'", AC["civil"])]]
        for label, expr, col in [
                ("civil", "\"category\" IN ('licensed','unlicensed')", AC["civil"]),
                ("government", "\"category\" = 'military'", AC["gov"]),
                ("disused", "\"category\" = 'disused'", AC["disused"])]:
            items.append((label, f"{expr} AND NOT \"on_field\"",
                          QgsLineSymbol([S.line(col, 1.0, cap=Qt.PenCapStyle.FlatCap)])))
        renderer = S.rules(items)
        renderer.setUsingSymbolLevels(True)   # no edge across a crossing runway
        lyr.setRenderer(renderer)
    elif name == "field":
        # Field limits (legend: "field limits with hard runway pattern"), OSM outline.
        items = []
        for label, expr, c in [("civil", "\"category\" IN ('licensed','unlicensed')", AC["civil"]),
                               ("government", "\"category\" = 'military'", AC["gov"])]:
            items.append((label, expr, [_fill(QColor(c.red(), c.green(), c.blue(), 85), c, 0.3)]))
        lyr.setRenderer(_rule_symbols(items))
    elif name == "aerodrome":
        def disc(col):
            """No runway: a small circle with a transparent shaded centre (round 4)."""
            m = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle, 2.6)
            m.setColor(QColor(col.red(), col.green(), col.blue(), 70))
            m.setStrokeColor(col)
            m.setStrokeWidth(0.35)
            return [m]
        heli = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle, 3.4)
        heli.setColor(QColor(255, 255, 255))
        heli.setStrokeColor(AC["civil"])
        heli.setStrokeWidth(0.3)
        hf = QgsFontMarkerSymbolLayer(FONT_C, "H", 2.6, AC["civil"])
        hf.setFontStyle("Bold")
        dis = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle, 3.0)
        dis.setColor(QColor(255, 255, 255, 0))
        dis.setStrokeColor(AC["disused"])
        dis.setStrokeWidth(0.3)
        dis.setStrokeStyle(Qt.PenStyle.DashLine)
        lyr.setRenderer(_rule_symbols([
            ("heliport", "\"category\" = 'heliport'", [heli, hf]),
            ("minor civil", "\"category\" IN ('licensed','unlicensed') AND NOT \"has_runways\" AND NOT \"has_field\"",
             disc(AC["civil"])),
            ("minor government", "\"category\" = 'military' AND NOT \"has_runways\" AND NOT \"has_field\"",
             disc(AC["gov"])),
            ("disused", "\"category\" = 'disused' AND NOT \"has_runways\"", [dis]),
            # Drawn by the runway layer; an invisible symbol so the label is placed
            # (QGIS does not label features that no rule renders).
            ("drawn elsewhere", "\"category\" NOT IN ('heliport','disused') AND (\"has_runways\" OR \"has_field\")",
             [_invisible()]),
            ("disused with runways", "\"category\" = 'disused' AND \"has_runways\"", [_invisible()]),
        ], fill=False))
        # Aerosite names carry a county ('CROFT FARM, WORCS.'): the chart drops it.
        nm = "regexp_replace(\"name\", ',.*$', '')"
        s = S.pal(f"CASE WHEN \"category\" = 'disused' THEN {nm} ELSE wordwrap(upper({nm}), 9) || "
                  "coalesce('\\n' || \"elevation_ft\", '') END",
                  _tf(LABEL_PT["aerodrome"], AC["civil"]),
                  Qgis.LabelPlacement.OrderedPositionsAroundPoint,
                  priority="CASE WHEN \"category\" = 'disused' THEN 5 ELSE 9 END")
        s.dist = 1.2
        s.multilineAlign = Qgis.LabelMultiLineAlignment.Center
        dd = s.dataDefinedProperties()
        dd.setProperty(QgsPalLayerSettings.Property.Size, QgsProperty.fromExpression(
            f"CASE WHEN \"category\" = 'disused' THEN {LABEL_PT['disused']} "
            f"ELSE {LABEL_PT['aerodrome']} END"))
        dd.setProperty(QgsPalLayerSettings.Property.Bold,
                       QgsProperty.fromExpression("\"category\" <> 'disused'"))
        dd.setProperty(QgsPalLayerSettings.Property.Italic,
                       QgsProperty.fromExpression("\"category\" = 'disused'"))
        _color_by(s, "CASE WHEN \"category\" = 'military' THEN color_rgb(170,25,105) "
                     "WHEN \"category\" = 'disused' THEN color_rgb(120,112,175) "
                     "ELSE color_rgb(70,62,160) END")
        _labels(lyr, s, blocking=True)
    elif name == "site_ring":
        # A separate, unlabelled layer: as part of the site symbol the whole circle
        # would repel the village names inside it.
        lyr.setRenderer(_rule_symbols([
            ("gliding", "\"kind\" IN ('glider','hang_glider')", [_ring(AC["civil"])])],
            fill=False))
    elif name == "site":
        col = AC["civil"]
        def letter(ch, size):
            f = QgsFontMarkerSymbolLayer(FONT_C, ch, size, col)
            f.setFontStyle("Bold")
            return f
        lyr.setRenderer(_rule_symbols([
            ("glider", "\"kind\" = 'glider' AND NOT \"at_aerodrome\"", [letter("G", 5.5)]),
            # At an aerodrome (legend b, c) only the circle (site_ring) and the label.
            ("glider at aerodrome", "\"kind\" = 'glider' AND \"at_aerodrome\"", [_invisible()]),
            ("hang glider", "\"kind\" = 'hang_glider'",
             [S.svg("hang_glider.svg", 6.0, col, False)]),
            ("microlight", "\"kind\" = 'microlight'", _letter_circle("M", col)),
            ("parachute", "\"kind\" = 'parachute'", [S.svg("parachute.svg", 6.5, col, False)]),
            # Text only (T/U marks): invisible so that it is labelled.
            ("text only", "\"kind\" = 'aerodrome_mark'", [_invisible()]),
        ], fill=False))
        # Labels: winch altitude beside the G circle ('/2.5'); 'G/2.5' or 'G' beside an
        # aerodrome (additional activity, legend b/c); hang-glider elevation and cable
        # altitude; T/U marks at training/unusual-activity aerodromes.
        expr = ("CASE WHEN \"kind\" = 'glider' AND \"at_aerodrome\" THEN 'G' || "
                "coalesce(nullif(\"winch_label\", ''), '') "
                "WHEN \"kind\" = 'glider' THEN nullif(\"winch_label\", '') "
                "WHEN \"kind\" = 'hang_glider' THEN coalesce(\"elevation_ft\" || '\\n', '') "
                "|| \"winch_label\" "
                "WHEN \"kind\" = 'aerodrome_mark' THEN trim(CASE WHEN \"training\" THEN 'T' "
                "ELSE '' END || ' ' || CASE WHEN \"unusual\" THEN 'U' ELSE '' END) END")
        s = S.pal(expr, _tf(LABEL_PT["site"], col), Qgis.LabelPlacement.OverPoint,
                  priority="9")
        s.placementSettings().setOverlapHandling(Qgis.LabelOverlapHandling.AllowOverlapIfRequired)
        s.quadOffset = Qgis.LabelQuadrantPosition.Over
        s.offsetUnits = Qgis.RenderUnit.Millimeters
        # Ringed sites carry the label on the bottom of the circle; marks sit beside.
        s.dataDefinedProperties().setProperty(
            QgsPalLayerSettings.Property.OffsetXY, QgsProperty.fromExpression(
                f"CASE WHEN \"kind\" IN ('glider','hang_glider') THEN '0,{SITE_RING_MM / 2:.2f}' "
                "ELSE '3,2' END"))
        _labels(lyr, s, blocking=True)
    else:
        raise KeyError(name)


# Draw order, bottom first. Label-only layers last so their labels win placement ties.
ORDER = ["sfc_tint", "matz_union", "cas_band", "cas_region", "prd_band", "airspace", "atz_union",
         "matz",
         "wind_farm", "cable", "field", "runway", "site_ring", "aerodrome", "site", "obstacle",
         "cas_label_line", "cas_label_point"]
