"""Styles for the layers the placer writes (docs/LABELS.md 5.2). QGIS draws text at the exact
point, alignment and colour it is given and decides nothing."""
from qgis.core import (Qgis, QgsLineSymbol, QgsPalLayerSettings, QgsProperty,
                       QgsVectorLayerSimpleLabeling, QgsMarkerSymbol)
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor

from airmap.labels import formats
from airmap.render import style as S
from airmap.settings import get

# Keys whose text sits on several lines, centred
CENTRED = {"cas", "landmark", "vrp", "water", "aerodrome", "disused", "obstacle", "site"}


def _pinned(key, expr_filter):
    expr = '"text"'
    if key == "cas":          # the class letter reversed out of a box; on two lines where stacked
        from airmap.render import aero_style as A
        one = A.cas_label_expr()
        expr = f"CASE WHEN \"stacked\" THEN replace({one}, ' <span', '<br><span') ELSE {one} END"
    s = S.pal(expr, formats.text_format(key), Qgis.LabelPlacement.OverPoint, overlap=True)
    dd = s.dataDefinedProperties()
    P = QgsPalLayerSettings.Property
    dd.setProperty(P.PositionX, QgsProperty.fromExpression("$x"))
    dd.setProperty(P.PositionY, QgsProperty.fromExpression("$y"))
    dd.setProperty(P.Hali, QgsProperty.fromValue("Left"))
    dd.setProperty(P.Vali, QgsProperty.fromValue("Bottom"))
    if key == "cas":
        from airmap.render import aero_style as A
        dd.setProperty(P.Color, QgsProperty.fromExpression(A.text_color_expr(A.TEXT)))
    else:
        dd.setProperty(P.Color, QgsProperty.fromField("color"))
    if key == "landmark":      # Power Station is not bold
        dd.setProperty(P.Bold, QgsProperty.fromExpression("\"feature\" <> 'power_station'"))
    s.multilineAlign = (Qgis.LabelMultiLineAlignment.Center if key in CENTRED
                        else Qgis.LabelMultiLineAlignment.Left)
    s.dataDefinedProperties().setProperty(P.LabelRotation, QgsProperty.fromField("angle"))
    return s


def _else_rule(expr="\"text\""):
    """The labelling rule for a value no other rule knows (a style key the code has not seen):
    its text in the "unknown" colour, so that it is drawn and not dropped (SAFETY_FIXES 3)."""
    from qgis.core import QgsRuleBasedLabeling
    from airmap.render import aero_style as A
    s = S.pal(expr, formats.text_format("village"), Qgis.LabelPlacement.OverPoint, overlap=True)
    P = QgsPalLayerSettings.Property
    dd = s.dataDefinedProperties()
    dd.setProperty(P.PositionX, QgsProperty.fromExpression("$x"))
    dd.setProperty(P.PositionY, QgsProperty.fromExpression("$y"))
    dd.setProperty(P.Hali, QgsProperty.fromValue("Left"))
    dd.setProperty(P.Vali, QgsProperty.fromValue("Bottom"))
    dd.setProperty(P.Color, QgsProperty.fromExpression(S.rgb(A.AC["unknown"])))
    r = QgsRuleBasedLabeling.Rule(s)
    r.setFilterExpression("ELSE")
    r.setDescription("unknown")
    return r


def style_points(lyr, keys=tuple(k for k in formats.KEYS if k not in ('vrp', 'vrp_tag'))):
    """One labelling rule for each style key in the layer's `style` field."""
    from qgis.core import QgsRuleBasedLabeling
    root = QgsRuleBasedLabeling.Rule(None)
    for k in keys:
        r = QgsRuleBasedLabeling.Rule(_pinned(k, None))
        r.setFilterExpression(f"\"style\" = '{k}'")
        r.setDescription(k)
        root.appendChild(r)
    root.appendChild(_else_rule())
    lyr.setRenderer(S.single(QgsMarkerSymbol.createSimple({"size": "0"})))
    lyr.setLabeling(QgsRuleBasedLabeling(root))
    lyr.setLabelsEnabled(True)


def style_leaders(lyr):
    """A thin line; with an arrowhead at its end, in the airspace's colour, for an airspace name
    set beside a zone too small for it (`arrow` = 1)."""
    from qgis.core import (Qgis, QgsMarkerLineSymbolLayer, QgsMarkerSymbol, QgsProperty,
                           QgsRuleBasedRenderer, QgsSimpleMarkerSymbolLayer, QgsSymbolLayer)
    from airmap.render import aero_style as A
    colour = QgsProperty.fromExpression(A.text_color_expr(A.TEXT))
    plain = QgsLineSymbol([S.line(S.C["aero"], S.VRP["stroke"])])
    line = S.line(S.C["aero"], get("labels.arrow_line_mm"))
    line.setDataDefinedProperty(QgsSymbolLayer.Property.PropertyStrokeColor, colour)
    head = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.ArrowHeadFilled, get("labels.arrow_mm"))
    head.setStrokeStyle(Qt.PenStyle.NoPen)
    head.setDataDefinedProperty(QgsSymbolLayer.Property.PropertyFillColor, colour)
    mark = QgsMarkerLineSymbolLayer()
    mark.setPlacement(Qgis.MarkerLinePlacement.LastVertex)
    mark.setSubSymbol(QgsMarkerSymbol([head]))
    arrow = QgsLineSymbol([line, mark])
    root = QgsRuleBasedRenderer.Rule(None)
    for sym, expr, name in ((arrow, '"arrow" = 1', "arrow"), (plain, 'ELSE', "plain")):
        r = QgsRuleBasedRenderer.Rule(sym)
        if expr == 'ELSE':
            r.setIsElse(True)
        else:
            r.setFilterExpression(expr)
        r.setLabel(name)
        root.appendChild(r)
    lyr.setRenderer(QgsRuleBasedRenderer(root))


def style_boxes(lyr, visible=False):
    from qgis.core import QgsFillSymbol
    if visible:
        lyr.setRenderer(S.single(QgsFillSymbol.createSimple(
            {"color": "255,0,0,30", "outline_color": "255,0,0", "outline_width": "0.1"})))
    else:
        lyr.setRenderer(S.single(QgsFillSymbol.createSimple(
            {"color": "0,0,0,0", "outline_style": "no"})))


def style_lines(lyr):
    """Text along a line, on exactly the stretch the placer chose: airspace names along an edge
    and the names of large waters (letter spacing from the data)."""
    from qgis.core import QgsRuleBasedLabeling
    from airmap.render import aero_style as A
    lyr.setRenderer(S.single(QgsLineSymbol([S.line(QColor(0, 0, 0, 0), 0.0)])))
    P = QgsPalLayerSettings.Property

    def curved(expr, key, colour):
        s = S.pal(expr, formats.text_format(key), Qgis.LabelPlacement.Curved, overlap=True)
        ls = s.lineSettings()
        ls.setPlacementFlags(Qgis.LabelLinePlacementFlag.OnLine)
        s.setLineSettings(ls)
        s.maxCurvedCharAngleIn = 25
        s.maxCurvedCharAngleOut = -25
        s.upsidedownLabels = Qgis.UpsideDownLabelHandling.AlwaysAllowUpsideDown
        s.dataDefinedProperties().setProperty(P.Color, QgsProperty.fromExpression(colour))
        return s

    cas = curved(A.cas_label_expr(), "cas", A.text_color_expr(A.TEXT))
    sea = curved('upper("name")', "sea", S.rgb(S.C["water_name"]))
    dd = sea.dataDefinedProperties()
    dd.setProperty(P.FontLetterSpacing, QgsProperty.fromExpression('"spacing"'))
    dd.setProperty(P.FontWordSpacing, QgsProperty.fromExpression('"spacing" * 2'))
    root = QgsRuleBasedLabeling.Rule(None)
    for st, kind in ((cas, "cas_edge"), (sea, "sea")):
        r = QgsRuleBasedLabeling.Rule(st)
        r.setFilterExpression(f"\"kind\" = '{kind}'")
        root.appendChild(r)
    root.appendChild(_else_rule("coalesce(\"name\", '')"))
    lyr.setLabeling(QgsRuleBasedLabeling(root))
    lyr.setLabelsEnabled(True)


def style_dropped(lyr):
    """What the placer could not fit: the name in red at the feature (switched off by default)."""
    from qgis.core import QgsRuleBasedLabeling
    s = S.pal('"text" || \' (\' || "kind" || \', \' || "reason" || \')\'',
              formats.text_format("village"), Qgis.LabelPlacement.OverPoint, overlap=True)
    f = s.format()
    f.setColor(QColor(220, 0, 0))
    s.setFormat(f)
    lyr.setRenderer(S.single(QgsMarkerSymbol.createSimple(
        {"size": "1.2", "color": "220,0,0", "outline_style": "no"})))
    lyr.setLabeling(QgsVectorLayerSimpleLabeling(s))
    lyr.setLabelsEnabled(True)


GROUP = "Labels (placed by the build)"
OFF = ("label_box", "label_dropped")


def group_layers(project):
    """In the saved project, put the placer's layers in one group, at the top; the footprints
    and the dropped names are switched off."""
    root = project.layerTreeRoot()
    ours = [n for n in root.findLayers() if n.layer().name().replace(" ", "_") in
            ("label_point", "label_line", "label_leader", "label_box", "label_dropped")]
    if not ours:
        return
    grp = root.insertGroup(0, GROUP)
    for n in ours:
        lyr = n.layer()
        grp.addLayer(lyr)
        grp.children()[-1].setItemVisibilityChecked(lyr.name().replace(" ", "_") not in OFF)
        root.removeChildNode(n)
