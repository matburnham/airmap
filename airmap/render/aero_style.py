"""Phase 3 aeronautical chart style (PLAN 6.1), after the CAA 1:250,000 legend (3.1).

Layers come from build/aero/aero.gpkg, including the chart-ready geometry from
airmap/aero/bands.py. PDF rules (PLAN 5.7): colour alpha only; no layer opacity,
blend modes or effects. Symbols are original artwork; conventions follow the legend:

  CAS        translucent class-coloured wide band inside the extremity, narrow band at
             level changes; boundary line solid, dashed for class D; label "NAME [class] limits" along the band
  SFC tint   surface-based CAS and ATZs
  ATZ        magenta dotted outline; dots placed by the build, so they never overlap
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
                       QgsMarkerSymbol, QgsPalLayerSettings, QgsProperty, QgsRuleBasedRenderer,
                       QgsSimpleFillSymbolLayer, QgsSimpleMarkerSymbolLayer,
                       QgsVectorLayerSimpleLabeling)
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor

from airmap.dimensions import CAS_PT, SITE_RING_MM
from airmap.labels import formats as LF
from airmap.render import style as S
from airmap.settings import get, group

FONT_C = S.FONT_C


def rgba(r, g, b, a=255):
    return QColor(r, g, b, a)


def _colour(values):
    return {k: rgba(*v) for k, v in values.items()}


# Every colour, width and size here comes from settings.yaml.
AC = _colour(group("air.colour"))
# Band colour (translucent) and label colour per class, keyed by the class letter.
BAND = {k.upper(): v for k, v in _colour(group("air.band_colour")).items()}
TEXT = {k.upper(): v for k, v in _colour(group("air.label_colour")).items()}

LABEL_PT = {"cas": CAS_PT, "prd": get("air.danger.label_pt"),
            "aerodrome": get("air.aerodrome.label_pt"), "site": get("air.site.label_pt"),
            "matz": get("air.matz.label_pt"),
            "disused": get("air.aerodrome.disused_label_pt")}
HALO = get("air.label.halo_mm")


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


ATZ_DOT_MM = get("air.atz.dots_mm")[0]
MATZ_DOTS = get("air.matz.dots_mm")          # size, spacing
RUNWAY_MM, RUNWAY_EDGE_MM = get("air.runway.width_mm"), get("air.runway.edge_mm")
PRD_LINE_MM, PRD_NOTAM_MM = get("air.danger.edge_mm"), get("air.danger.notam_edge_mm")


def _dashed(color, width, dash, gap):
    """A dashed boundary (NOTAM-activated areas; airspace the build does not know)."""
    line = QgsSimpleLineSymbolLayer(color, width)
    line.setUseCustomDashPattern(True)
    line.setCustomDashVector([dash, gap])
    line.setCustomDashPatternUnit(Qgis.RenderUnit.Millimeters)
    line.setPenCapStyle(Qt.PenCapStyle.FlatCap)
    return line


def _dots(color, size, interval):
    m = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle, size)
    m.setColor(color)
    m.setStrokeStyle(Qt.PenStyle.NoPen)
    ml = QgsMarkerLineSymbolLayer(True, interval)
    ml.setSubSymbol(QgsMarkerSymbol([m]))
    return ml


def _scallops(color, size=get("air.scallop_mm")):
    """Semicircles along the boundary, bulging inwards (forceRHR; checked 2026-12-04:
    unrotated semicircles sit outside)."""
    m = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.SemiCircle, size)
    m.setColor(color)
    m.setStrokeStyle(Qt.PenStyle.NoPen)
    m.setAngle(180)
    ml = QgsMarkerLineSymbolLayer(True, size)
    ml.setSubSymbol(QgsMarkerSymbol([m]))
    return ml


def _hatch(color, spacing=get("air.danger.hatch_spacing_mm"),
           width=get("air.danger.hatch_width_mm"), angle=45):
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


def _letter_circle(letter, color, size=get("air.site.microlight_circle_mm"),
                   letter_size=get("air.site.microlight_letter_mm")):
    c = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle, size)
    c.setColor(QColor(255, 255, 255, 0))
    c.setStrokeColor(color)
    c.setStrokeWidth(get("air.site.microlight_edge_mm"))
    f = QgsFontMarkerSymbolLayer(FONT_C, letter, letter_size, color)
    f.setFontStyle("Bold")
    return [c, f]


def _unknown_letter():
    f = QgsFontMarkerSymbolLayer(FONT_C, "?", get("air.site.glider_letter_mm"), AC["unknown"])
    f.setFontStyle("Bold")
    return f


def _tf(key, color):
    return LF.text_format(key, color)


def _rule_symbols(items, fill=True):
    """items: (label, filter, [symbol layers]) -> rule-based renderer."""
    mk = QgsFillSymbol if fill else QgsMarkerSymbol
    return S.rules([(a, b, mk(layers)) for a, b, layers in items])


def _labels(lyr, settings, blocking=False, draw=True):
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
        S.rule_labels(lyr, [settings, block] if draw else [block])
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
    return ("CASE " + " ".join(f"WHEN \"{attr}\" = '{k}' THEN {S.rgb(c)}"
                              for k, c in table.items())
            + f" ELSE {S.rgb(default)} END")


# Layers drawn by rules: a value that matches no rule would not be drawn at all, so each
# gets an ELSE rule that draws it in the "unknown" colour (SAFETY_FIXES 3).
RULE_LAYERS = {"cas_band", "cas_edge", "airspace", "obstacle", "aerodrome", "site", "site_ring",
               "runway", "field", "wind_farm"}


def _unknown_symbol(lyr):
    col = AC["unknown"]
    kind = lyr.geometryType()
    if kind == Qgis.GeometryType.Point:
        m = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Cross, get("air.unknown.mark_mm"))
        m.setStrokeColor(col)
        m.setStrokeWidth(get("air.unknown.edge_mm"))
        return QgsMarkerSymbol([m])
    if kind == Qgis.GeometryType.Line:
        return QgsLineSymbol([S.line(col, get("air.unknown.edge_mm"))])
    return QgsFillSymbol([_dashed(col, get("air.unknown.edge_mm"), *get("air.unknown.dash_mm"))])


def add_else_rule(lyr):
    root = lyr.renderer().rootRule()
    rule = QgsRuleBasedRenderer.Rule(_unknown_symbol(lyr), label="not understood: unknown")
    rule.setIsElse(True)
    root.appendChild(rule)


def style(lyr, name):
    """Style a chart layer from aero.gpkg by its layer name."""
    _style(lyr, name)
    if name in RULE_LAYERS:
        add_else_rule(lyr)


def _style(lyr, name):
    if name == "sfc_tint":
        lyr.setRenderer(S.single(QgsFillSymbol([_fill(AC["surface_tint"])])))
    elif name == "matz_union":
        sym = QgsFillSymbol([_fill(AC["matz_fill"]), _dots(AC["civil"], *MATZ_DOTS)])
        lyr.setRenderer(S.single(sym))
    elif name == "atz_dot":
        # Placed by the build (bands.atz_dots): a shared edge is dotted once.
        dot = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle, ATZ_DOT_MM)
        dot.setColor(AC["atz"])
        dot.setStrokeStyle(Qt.PenStyle.NoPen)
        lyr.setRenderer(S.single(QgsMarkerSymbol([dot])))
    elif name == "cas_band":
        lyr.setRenderer(_rule_symbols([(c, f"\"cls\" = '{c}'", [_fill(col)])
                                       for c, col in BAND.items()]))
    elif name == "cas_edge":
        # Darker line on the boundary itself (organiser, round 1): class D dashed, class
        # A solid (organiser, after the first print). C is drawn as D; E stays solid.
        def edge(c):
            if c in ("C", "D"):
                return _dashed(TEXT[c], get("air.cas.edge_mm"), *get("air.cas.dash_mm"))
            line = QgsSimpleLineSymbolLayer(TEXT[c], get("air.cas.edge_mm"))
            return line
        lyr.setRenderer(S.rules([(c, f"\"cls\" = '{c}'", QgsLineSymbol([edge(c)]))
                                 for c in BAND]))
    elif name == "cas_label_line":
        lyr.setRenderer(S.single(QgsLineSymbol([S.line(QColor(0, 0, 0, 0), 0.0)])))
        if "airspace" in S.PLACED:
            return          # named where the placer put the names (airmap/labels/draw.py)
        s = S.pal(cas_label_expr(), _tf("cas", TEXT["D"]),
                  Qgis.LabelPlacement.Curved, priority="10")
        ls = s.lineSettings()
        ls.setPlacementFlags(Qgis.LabelLinePlacementFlag.OnLine)
        s.setLineSettings(ls)
        s.repeatDistance = get("air.cas.label_every_mm")
        s.repeatDistanceUnit = Qgis.RenderUnit.Millimeters
        s.maxCurvedCharAngleIn = 25
        s.maxCurvedCharAngleOut = -25
        # The build directs each label line the way it should read (bands.orient).
        s.upsidedownLabels = Qgis.UpsideDownLabelHandling.AlwaysAllowUpsideDown
        _color_by(s, text_color_expr(TEXT))
        _labels(lyr, s)
    elif name in ("cas_label_point", "cas_label_inner"):
        lyr.setRenderer(S.single(QgsMarkerSymbol.createSimple({"size": "0"})))
        if "airspace" in S.PLACED:
            return
        expr = cas_label_expr()
        if name == "cas_label_inner":      # on two lines where the sheet says so
            expr = f"CASE WHEN \"stacked\" THEN replace({expr}, ' <span', '<br><span') " \
                   f"ELSE {expr} END"
        s = S.pal(expr, _tf("cas", TEXT["D"]),
                  Qgis.LabelPlacement.OverPoint,
                  priority="10")
        if name == "cas_label_inner":
            # One place only, chosen by the sheet clear of symbols and VRP boxes:
            # other names give way where they can, but airspace must not go unnamed.
            s.placementSettings().setOverlapHandling(
                Qgis.LabelOverlapHandling.AllowOverlapIfRequired)
            s.zIndex = 1
            s.multilineAlign = Qgis.LabelMultiLineAlignment.Center
        _color_by(s, text_color_expr(TEXT))
        _labels(lyr, s)
    elif name == "prd_band":
        p = AC["danger"]
        lyr.setRenderer(S.single(QgsFillSymbol(
            [_hatch(rgba(p.red(), p.green(), p.blue(), get("air.danger.hatch_alpha")))])))
    elif name == "airspace":
        dash = Qt.PenStyle.DashLine
        lyr.setRenderer(_rule_symbols([
            ("P/R/D NOTAM", "\"layer\" IN ('danger','restricted','prohibited') AND \"notam_only\"",
             [_dashed(AC["danger"], PRD_NOTAM_MM, *get("air.danger.notam_dash_mm"))]),
            ("P/R/D", "\"layer\" IN ('danger','restricted','prohibited') AND NOT \"notam_only\"",
             [_nofill(AC["danger"], PRD_LINE_MM)]),
            ("TMZ", "\"layer\" = 'tmz'", [_scallops(AC["tmz"])]),
            ("RMZ", "\"layer\" = 'rmz'", [_scallops(AC["rmz"])]),
            ("parachute", "\"layer\" = 'parachute'",
             [_nofill(AC["civil"], get("air.parachute_area.edge_mm"))]),
            # A kind of airspace the build does not know (select.py): drawn so that it
            # cannot be missed, with its name and limits.
            ("unclassified", "\"layer\" = 'unclassified'",
             [_dashed(AC["unknown"], get("air.unknown.edge_mm"),
                      *get("air.unknown.dash_mm"))]),
            # Drawn by cas_edge, cas_band and atz_dot; named here so that the ELSE rule
            # (a value the style does not know) does not draw them a second time.
            ("drawn by other layers", "\"layer\" IN ('cas','atz','hang_glider')",
             [_nofill(QColor(0, 0, 0, 0), 0.1)]),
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
                  _tf("prd", AC["danger"]), Qgis.LabelPlacement.Horizontal,
                  priority="10")
        _color_by(s, f"CASE WHEN \"layer\" = 'unclassified' THEN {S.rgb(AC['unknown'])} "
                     f"WHEN \"layer\" = 'tmz' THEN {S.rgb(AC['tmz_label'])} "
                     f"WHEN \"layer\" = 'rmz' THEN {S.rgb(AC['civil'])} "
                     f"ELSE {S.rgb(AC['danger'])} END")
        if "airspace" not in S.PLACED:
            _labels(lyr, s)
    elif name == "matz":
        # Parts are drawn by matz_union; this layer only carries the label on the core.
        lyr.setRenderer(S.single(QgsFillSymbol([_fill(QColor(0, 0, 0, 0))])))
        s = S.pal("'MATZ'", _tf("matz", AC["civil"]),
                  Qgis.LabelPlacement.Horizontal, priority="6", show="\"part\" = 'core'")
        if "airspace" not in S.PLACED:
            _labels(lyr, s)
    elif name == "wind_farm":
        lyr.setRenderer(_rule_symbols([
            ("major", "\"major\"", [_fill(AC["wind_farm"], S.C["obstacle"],
                                        get("air.wind_farm.edge_mm"))]),
            ("minor", "NOT \"major\"", [_fill(QColor(0, 0, 0, 0))])]))
    elif name == "cable":
        lyr.setRenderer(S.single(QgsLineSymbol(
            [S.line(S.C["obstacle"], get("air.cable.width_mm"))])))
    elif name == "obstacle":
        S.style(lyr, "obstacle")
        # Major wind farms are drawn as an area with the highest turbine; in any farm
        # only the highest turbine is labelled.
        root = lyr.renderer().rootRule()
        for rule in root.children():
            rule.setFilterExpression(f"({rule.filterExpression()}) AND "
                                     "NOT (\"farm_major\" AND NOT \"farm_top\")")
        # The other turbines of a major farm are the farm's area and its top turbine
        # (a rule of their own, so that the ELSE rule does not draw them).
        hidden = QgsRuleBasedRenderer.Rule(QgsMarkerSymbol([_invisible()]),
                                           filterExp="\"farm_major\" AND NOT \"farm_top\"",
                                           label="farm turbine drawn by the farm")
        root.appendChild(hidden)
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
        # Further runways: thin, in the aerodrome's colour (organiser, round 10).
        items = [(f"minor {label}", f"\"minor\" AND {expr}",
                  QgsLineSymbol([S.line(col, get("air.runway.minor_width_mm"),
                                        cap=Qt.PenCapStyle.FlatCap)]))
                 for label, expr, col in [
                     ("military", "\"category\" = 'military'", AC["government"]),
                     ("other", "\"category\" <> 'military'", AC["civil"])]]
        items += [(f"on field {label}", f"NOT \"minor\" AND \"on_field\" AND {expr}", edged(col))
                 for label, expr, col in [
                     ("military", "\"category\" = 'military'", AC["government"]),
                     ("other", "\"category\" <> 'military'", AC["civil"])]]
        for label, expr, col in [
                ("civil", "\"category\" IN ('licensed','unlicensed')", AC["civil"]),
                ("government", "\"category\" = 'military'", AC["government"]),
                ("disused", "\"category\" = 'disused'", AC["disused"])]:
            items.append((label, f"NOT \"minor\" AND {expr} AND NOT \"on_field\"",
                          QgsLineSymbol([S.line(col, get("air.runway.off_field_width_mm"),
                                               cap=Qt.PenCapStyle.FlatCap)])))
        renderer = S.rules(items)
        renderer.setUsingSymbolLevels(True)   # no edge across a crossing runway
        lyr.setRenderer(renderer)
    elif name == "field":
        # Field limits (legend: "field limits with hard runway pattern"), OSM outline.
        items = []
        for label, expr, c in [("civil", "\"category\" IN ('licensed','unlicensed')", AC["civil"]),
                               ("government", "\"category\" = 'military'", AC["government"])]:
            tint = QColor(c.red(), c.green(), c.blue(), get("air.field.fill_alpha"))
            items.append((label, expr, [_fill(tint, c, get("air.field.edge_mm"))]))
        lyr.setRenderer(_rule_symbols(items))
    elif name == "aerodrome":
        def disc(col):
            """No runway: a small circle with a transparent shaded centre (round 4)."""
            m = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle,
                                           get("air.aerodrome.circle_mm"))
            m.setColor(QColor(col.red(), col.green(), col.blue(),
                              get("air.aerodrome.circle_fill_alpha")))
            m.setStrokeColor(col)
            m.setStrokeWidth(get("air.aerodrome.circle_edge_mm"))
            return [m]
        heli = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle,
                                          get("air.heliport.circle_mm"))
        heli.setColor(QColor(255, 255, 255))
        heli.setStrokeColor(AC["civil"])
        heli.setStrokeWidth(get("air.heliport.edge_mm"))
        hf = QgsFontMarkerSymbolLayer(FONT_C, "H", get("air.heliport.letter_mm"), AC["civil"])
        hf.setFontStyle("Bold")
        # A military helicopter site: the same H in the government colour.
        mheli = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle,
                                           get("air.heliport.circle_mm"))
        mheli.setColor(QColor(255, 255, 255))
        mheli.setStrokeColor(AC["government"])
        mheli.setStrokeWidth(get("air.heliport.edge_mm"))
        mhf = QgsFontMarkerSymbolLayer(FONT_C, "H", get("air.heliport.letter_mm"),
                                       AC["government"])
        mhf.setFontStyle("Bold")
        dis = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle,
                                         get("air.disused.circle_mm"))
        dis.setColor(QColor(255, 255, 255, 0))
        dis.setStrokeColor(AC["disused"])
        dis.setStrokeWidth(get("air.disused.edge_mm"))
        dis.setStrokeStyle(Qt.PenStyle.DashLine)
        lyr.setRenderer(_rule_symbols([
            ("heliport", "\"category\" = 'heliport'", [heli, hf]),
            ("military heliport", "\"category\" = 'military' AND \"heli\" AND NOT \"has_runways\"",
             [mheli, mhf]),
            # A field with no hard runway keeps the minor-aerodrome circle (Sandown).
            ("minor civil", "\"category\" IN ('licensed','unlicensed') AND NOT \"has_runways\"",
             disc(AC["civil"])),
            ("minor government", "\"category\" = 'military' AND NOT \"heli\" AND NOT \"has_runways\"",
             disc(AC["government"])),
            ("disused", "\"category\" = 'disused' AND NOT \"has_runways\"", [dis]),
            # Drawn by the runway layer; an invisible symbol so the label is placed
            # (QGIS does not label features that no rule renders).
            ("drawn elsewhere", "\"category\" NOT IN ('heliport','disused') AND \"has_runways\"",
             [_invisible()]),
            ("disused with runways", "\"category\" = 'disused' AND \"has_runways\"", [_invisible()]),
        ], fill=False))
        # Aerosite names carry a county ('CROFT FARM, WORCS.'): the chart drops it.
        nm = "regexp_replace(\"name\", ',.*$', '')"
        wrap = get("air.aerodrome.wrap_chars")
        s = S.pal(f"CASE WHEN \"category\" = 'disused' THEN upper({nm}) ELSE wordwrap(upper({nm}), {wrap}) || "
                  "coalesce('\\n' || nullif(\"icao\", ''), '') || "
                  "coalesce('\\n' || \"elevation_ft\", '') END",
                  _tf("aerodrome", AC["civil"]),
                  Qgis.LabelPlacement.OrderedPositionsAroundPoint,
                  priority="CASE WHEN \"category\" = 'disused' THEN 5 ELSE 9 END")
        gap = get("air.aerodrome.label_gap_mm")
        s.dist = gap
        # Every aerodrome shown is named, disused ones too (organiser): where there is
        # no room the name overlaps.
        s.placementSettings().setOverlapHandling(
            Qgis.LabelOverlapHandling.AllowOverlapIfRequired)
        s.multilineAlign = Qgis.LabelMultiLineAlignment.Center
        dd = s.dataDefinedProperties()
        # The gap is measured from the point: beside a circle, the name clears it.
        minor = max(gap, get("air.aerodrome.circle_mm") / 2
                    + get("air.aerodrome.circle_edge_mm"))
        disused = max(gap, get("air.disused.circle_mm") / 2 + get("air.disused.edge_mm"))
        dd.setProperty(QgsPalLayerSettings.Property.LabelDistance, QgsProperty.fromExpression(
            f"CASE WHEN \"has_runways\" THEN {gap} "
            f"WHEN \"category\" = 'disused' THEN {disused} "
            f"WHEN \"category\" = 'heliport' OR \"heli\" THEN {gap} "
            f"ELSE {minor} END"))
        dd.setProperty(QgsPalLayerSettings.Property.Size, QgsProperty.fromExpression(
            f"CASE WHEN \"category\" = 'disused' THEN {LABEL_PT['disused']} "
            f"ELSE {LABEL_PT['aerodrome']} END"))
        # Disused sites are named like a VRP, without the box: bold, upright (organiser,
        # round 12; they were italic).
        _color_by(s, f"CASE WHEN \"category\" = 'military' THEN {S.rgb(AC['government'])} "
                     f"WHEN \"category\" = 'disused' THEN {S.rgb(AC['disused'])} "
                     f"ELSE {S.rgb(AC['civil'])} END")
        _labels(lyr, s, blocking=True, draw="aerodrome" not in S.PLACED)
    elif name == "site_ring":
        # A separate, unlabelled layer: as part of the site symbol the whole circle
        # would repel the village names inside it. A site of a kind the build does not
        # know has its ring in the colour of unknown things.
        lyr.setRenderer(_rule_symbols([
            ("unknown", "\"kind\" = 'unknown'",
             [_nofill(AC["unknown"], get("air.site.ring_width_mm"))]),
            ("known", "\"kind\" <> 'unknown'",
             [_nofill(AC["civil"], get("air.site.ring_width_mm"))])]))
    elif name == "site":
        col = AC["civil"]
        def letter(ch, size):
            f = QgsFontMarkerSymbolLayer(FONT_C, ch, size, col)
            f.setFontStyle("Bold")
            return f
        lyr.setRenderer(_rule_symbols([
            ("glider", "\"kind\" = 'glider' AND NOT \"at_aerodrome\"",
             [letter("G", get("air.site.glider_letter_mm"))]),
            # At an aerodrome (legend b, c) only the circle (site_ring) and the label.
            ("glider at aerodrome", "\"kind\" = 'glider' AND \"at_aerodrome\"", [_invisible()]),
            ("hang glider", "\"kind\" = 'hang_glider'",
             [S.svg("hang_glider.svg", get("air.site.hang_glider_mm"), col, False)]),
            ("microlight", "\"kind\" = 'microlight'", _letter_circle("M", col)),
            ("unknown", "\"kind\" = 'unknown'", [_unknown_letter()]),
            ("parachute", "\"kind\" = 'parachute'",
             [S.svg("parachute.svg", get("air.site.parachute_mm"), col, False)]),
            # Text only (T/U marks): invisible so that it is labelled.
            ("text only", "\"kind\" = 'aerodrome_mark'", [_invisible()]),
        ], fill=False))
        # Labels: winch altitude beside the G circle ('/2.5'); 'G/2.5' or 'G' beside an
        # aerodrome (additional activity, legend b/c); hang-glider elevation and cable
        # altitude; T/U marks at training/unusual-activity aerodromes.
        expr = ("CASE WHEN \"kind\" = 'glider' AND \"at_aerodrome\" THEN 'G' || "
                "coalesce(nullif(\"winch_label\", ''), '') "
                # A site on its own is named, without 'glider site' and the county
                # (organiser, round 10: The Park).
                "WHEN \"kind\" = 'glider' THEN trim(upper(regexp_replace(\"name\", "
                "'( GLIDER SITE|,).*$', ''))) || coalesce('\\n' || nullif(\"winch_label\", ''), '') "
                "WHEN \"kind\" = 'unknown' THEN trim(upper(regexp_replace(\"name\", ',.*$', ''))) "
                "WHEN \"kind\" = 'hang_glider' THEN coalesce(\"elevation_ft\" || '\\n', '') "
                "|| \"winch_label\" "
                "WHEN \"kind\" = 'aerodrome_mark' THEN trim(CASE WHEN \"training\" THEN 'T' "
                "ELSE '' END || ' ' || CASE WHEN \"unusual\" THEN 'U' ELSE '' END) END")
        s = S.pal(expr, _tf("site", col), Qgis.LabelPlacement.OverPoint,
                  priority="9")
        s.placementSettings().setOverlapHandling(Qgis.LabelOverlapHandling.AllowOverlapIfRequired)
        s.quadOffset = Qgis.LabelQuadrantPosition.Over
        s.offsetUnits = Qgis.RenderUnit.Millimeters
        # Ringed sites carry the label on the bottom of the circle; marks sit beside.
        s.dataDefinedProperties().setProperty(
            QgsPalLayerSettings.Property.OffsetXY, QgsProperty.fromExpression(
                f"CASE WHEN \"kind\" IN ('glider','hang_glider','unknown') THEN '0,{SITE_RING_MM / 2:.2f}' "
                "ELSE '3,2' END"))
        _labels(lyr, s, blocking=True, draw=not ({"site"} & S.PLACED))
    else:
        raise KeyError(name)


# Draw order, bottom first. Label-only layers last so their labels win placement ties.
ORDER = ["sfc_tint", "matz_union", "cas_band", "cas_edge", "prd_band", "airspace", "atz_dot",
         "matz",
         "wind_farm", "cable", "field", "runway", "site_ring", "aerodrome", "site", "obstacle",
         "cas_label_line", "cas_label_point"]
