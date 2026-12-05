"""A full sheet at 1:250,000: the chart with graticule and marginalia (PLAN 2.1).

Page: the map, with the upright 100 mm check line just inside its right edge, and a
strip below with the title, the level check line that is also the km and NM scale,
and the notices and data dates across the full width.
Used by `airmap sheet`, after the ground map for the area is built.
"""
import json
import re
from datetime import date

from pyproj import Proj
from qgis.core import (Qgis, QgsApplication, QgsCoordinateReferenceSystem,
                       QgsLayoutItemLabel, QgsLayoutItemMap, QgsLayoutItemMapGrid,
                       QgsLayoutItemPolyline, QgsLayoutMeasurement,
                       QgsLayoutPoint, QgsLayoutSize, QgsLineSymbol, QgsPrintLayout,
                       QgsProject, QgsRectangle, QgsUnitTypes)
from qgis.PyQt.QtCore import QPointF, Qt
from qgis.PyQt.QtGui import QColor, QPolygonF

from airmap import airac
from airmap.build.area import MARGIN_MM, SCALE, map_mm, page_mm
from airmap.paths import BUILD, MANIFEST, SRC
from airmap.render import chart_sheet as CH
from airmap.render import compare_sheet as CS
from airmap.render import style as S
from airmap.settings import get

OUT = BUILD / "sheet"
CHECK_MM = 100.0
KM_MM, NM_MM = 1000.0 / (SCALE / 1000), 1852.0 / (SCALE / 1000)   # on paper
SCALE_ROW_MM = 8.5        # height of the title and scale row of the strip
SCALE_END_MM = 4.0        # room right of the scale for its last figure
NOTE_PT = get("sheet.note_pt")
CHECK_INSET_MM = get("sheet.check_inset_mm")  # upright check line, inside the map
GRATICULE_DEG = get("sheet.graticule.interval_minutes") / 60

# Hazards and aids a pilot might expect and will not find (PLAN 6.2).
NOT_DEPICTED = ("NOT SHOWN: NOTAMs and temporary airspace; danger area prefixes and frequencies; "
                "kite, model, rocket, HIRTA, gas venting and laser sites; AIAAs; bird sanctuaries; "
                "navaids and instrument approaches; LARS, MATZ and aerodrome frequencies; "
                "low-level corridors; reporting points; maximum elevation figures.")


def data_dates():
    """(AIRAC effective date, sentence naming the dates of the data)."""
    src = json.loads(MANIFEST.read_text())["sources"]
    aip = date.fromisoformat(src["nats_aip"]["effective"])
    osm = sorted((SRC / "osm").glob("landmarks-*.osm.pbf"))[-1].name
    m = re.search(r"-(\d\d)(\d\d)(\d\d)\.", osm)
    got = max(v["recorded"] for k, v in src.items() if k.startswith("os_"))[:10]
    return aip, (f"Data: NATS AIP {aip}, obstacles {src['nats_obstacles']['effective']}, "
                 f"VRPs {src['nats_vrp']['effective']}, aerodrome list "
                 f"{src['nats_aerosites']['dated']}; OpenStreetMap "
                 f"20{m[1]}-{m[2]}-{m[3]}; OS OpenData downloaded {got}.")


def out_of_date(aip, today):
    """A warning if the AIRAC cycle of the data has been replaced, else ""."""
    current = airac.effective(today)
    if aip >= current:
        return ""
    return f"OUT OF DATE: aeronautical data of {aip}; the cycle of {current} is in force."


def max_convergence(area):
    """Largest meridian convergence at the corners of the map, degrees."""
    p = Proj(area.proj)
    out = []
    for x in (-area.half_w, area.half_w):
        for y in (-area.half_h, area.half_h):
            lon, lat = p(x, y, inverse=True)
            out.append(abs(p.get_factors(lon, lat).meridian_convergence))
    return max(out)


def label(layout, text, x, y, w, h, size, bold=False, color=None, align=None, family=S.FONT,
          halo=0.0):
    item = QgsLayoutItemLabel(layout)
    item.setText(text)
    item.setTextFormat(S.text_format(size, color, bold=bold, family=family, halo=halo))
    if align is not None:
        item.setHAlign(align)
    item.attemptMove(QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters))
    item.attemptResize(QgsLayoutSize(w, h, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(item)
    return item


def rule(layout, pts, width=get("sheet.rule_mm"), color=None):
    item = QgsLayoutItemPolyline(QPolygonF([QPointF(x, y) for x, y in pts]), layout)
    item.setSymbol(QgsLineSymbol([S.line(color or S.C["ink"], width,
                                         cap=Qt.PenCapStyle.FlatCap)]))
    layout.addLayoutItem(item)


def upright_check(layout, x, y):
    """The upright 100 mm check line, from (x, y) downwards, drawn over the map: a
    thin line on a white edge, so that it hides next to nothing."""
    ends = [[(x, y), (x, y + CHECK_MM)]] + [[(x - 1.4, py), (x + 1.4, py)]
                                            for py in (y, y + CHECK_MM)]
    line_mm = get("sheet.rule_mm")
    for width, color in ((4 * line_mm, QColor(255, 255, 255)), (line_mm, None)):
        for pts in ends:
            rule(layout, pts, width, color)
    # A short caption: a longer one hides names beside the line.
    text = label(layout, "100 mm", x - 2.6 - 6, y + CHECK_MM / 2 - 1.5, 12, 3,
                 NOTE_PT, bold=True, align=Qt.AlignmentFlag.AlignHCenter, halo=0.6)
    text.setItemRotation(-90, True)


def scale_check(layout, x, y):
    """The level 100 mm check line from x rightwards, which is also the scale: km
    above it and nautical miles below, in a row SCALE_ROW_MM high from y."""
    base = y + 4.2
    rule(layout, [(x, base), (x + CHECK_MM, base)])
    for px in (x, x + CHECK_MM):
        rule(layout, [(px, base - 1.7), (px, base + 1.7)])

    def figure(text, px, py, w=12.0):
        label(layout, text, px - w / 2, py, w, 2.5, NOTE_PT,
              align=Qt.AlignmentFlag.AlignHCenter)
    for km in range(int(CHECK_MM / KM_MM) + 1):
        px = x + km * KM_MM
        rule(layout, [(px, base - (1.4 if km % 5 == 0 else 0.7)), (px, base)])
        if km % 5 == 0:
            figure(f"{km} km" if km * KM_MM == CHECK_MM else str(km), px, y)
    for nm in range(int(CHECK_MM / NM_MM) + 1):
        px = x + nm * NM_MM
        rule(layout, [(px, base), (px, base + (1.4 if nm % 5 == 0 else 0.7))])
        if nm % 5 == 0:
            figure(f"{nm} NM" if nm == 10 else str(nm), px, base + 1.6)
    label(layout, "100 mm check line", x + CHECK_MM - 24, base + 1.6, 24, 2.5, NOTE_PT,
          bold=True, align=Qt.AlignmentFlag.AlignRight)


def graticule(mp):
    """10 minute lines of latitude and longitude, numbered inside the frame."""
    g = QgsLayoutItemMapGrid("graticule", mp)
    g.setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
    g.setIntervalX(GRATICULE_DEG)
    g.setIntervalY(GRATICULE_DEG)
    g.setStyle(QgsLayoutItemMapGrid.GridStyle.Solid)
    g.setLineSymbol(QgsLineSymbol([S.line(QColor(*get("sheet.graticule.colour")),
                                          get("sheet.graticule.width_mm"))]))
    g.setAnnotationEnabled(True)
    # Fira has no prime glyph, so minutes take an apostrophe.
    g.setAnnotationFormat(QgsLayoutItemMapGrid.AnnotationFormat.CustomFormat)
    g.setAnnotationExpression(
        "with_variable('tm', round(abs(@grid_number) * 60),"
        " concat(to_string(floor(@tm / 60)), '°', lpad(to_string(@tm % 60), 2, '0'), '\\'',"
        " CASE WHEN @grid_axis = 'x' THEN (CASE WHEN @grid_number < 0 THEN 'W' ELSE 'E' END)"
        " ELSE 'N' END))")
    g.setAnnotationTextFormat(S.text_format(get("sheet.graticule.figure_pt"),
                                            family=S.FONT_C, halo=0.5))
    side = QgsLayoutItemMapGrid.BorderSide
    # Latitudes on the left only: the upright check line runs down the right.
    g.setAnnotationDisplay(QgsLayoutItemMapGrid.DisplayMode.HideAll, side.Right)
    for s in (side.Left, side.Top, side.Bottom):
        g.setAnnotationPosition(QgsLayoutItemMapGrid.AnnotationPosition.InsideMapFrame, s)
        g.setAnnotationDirection(QgsLayoutItemMapGrid.AnnotationDirection.Horizontal, s)
    g.setAnnotationFrameDistance(1.0)
    mp.grids().addGrid(g)


def layout_page(project, crs, area, layers, paper, portrait):
    pw, ph = page_mm(paper, portrait)
    mw, mh = map_mm(paper, portrait)
    layout = QgsPrintLayout(project)
    layout.initializeDefaults()
    layout.pageCollection().page(0).setPageSize(
        QgsLayoutSize(pw, ph, QgsUnitTypes.LayoutMillimeters))

    mp = QgsLayoutItemMap(layout)
    mp.attemptMove(QgsLayoutPoint(MARGIN_MM, MARGIN_MM, QgsUnitTypes.LayoutMillimeters))
    mp.attemptResize(QgsLayoutSize(mw, mh, QgsUnitTypes.LayoutMillimeters))
    mp.setCrs(crs)
    mp.setLayers(layers)
    mp.setKeepLayerSet(True)
    mp.setBackgroundColor(S.C["sea"])
    mp.setFrameEnabled(True)
    mp.setFrameStrokeWidth(QgsLayoutMeasurement(get("sheet.frame_mm"),
                                                QgsUnitTypes.LayoutMillimeters))
    mp.setExtent(QgsRectangle(-area.half_w, -area.half_h, area.half_w, area.half_h))
    mp.setScale(SCALE)
    layout.addLayoutItem(mp)
    graticule(mp)

    upright_check(layout, MARGIN_MM + mw - CHECK_INSET_MM, MARGIN_MM + (mh - CHECK_MM) / 2)

    # The strip: title and print notice beside the scale, then the notes full width.
    aip, dates = data_dates()
    top = MARGIN_MM + mh + 0.8
    full = pw - 2 * MARGIN_MM
    sx = pw - MARGIN_MM - SCALE_END_MM - CHECK_MM
    title_w = sx - MARGIN_MM - 5
    label(layout, f"{area.title}  —  1:250,000  —  {paper.upper()}", MARGIN_MM, top, title_w,
          3.6, get("sheet.title_pt"), bold=True)
    label(layout, "PRINT AT ACTUAL SIZE (DO NOT FIT TO PAGE) AND MEASURE BOTH CHECK LINES. "
          "NOT FOR NAVIGATION: unfinished and unchecked.",
          MARGIN_MM, top + 3.7, title_w, SCALE_ROW_MM - 3.7, get("sheet.notice_pt"),
          bold=True)
    scale_check(layout, sx, top)
    notes = " ".join([
        dates,
        f"Built {date.today()}. True north up; magnetic variation not shown; meridian "
        f"convergence up to {max_convergence(area):.1f}° at the edges. Heights in feet. "
        "Obstacles below 328 ft AGL may not be shown; cable spans are inferred.",
        NOT_DEPICTED,
        "Contains OS data © Crown copyright and database right 2026 (OGL v3). "
        "© OpenStreetMap contributors (ODbL). Aeronautical data from NATS, transformed; "
        "for aviation use only."])
    body = label(layout, notes, MARGIN_MM, top + SCALE_ROW_MM, full,
                 ph - MARGIN_MM - top - SCALE_ROW_MM, NOTE_PT, family=S.FONT_C)
    body.setMode(QgsLayoutItemLabel.Mode.ModeFont)
    warned = "\n".join(t for t in (out_of_date(aip, date.today()), CH.warning_text().strip())
                       if t)
    if warned:  # over the map's top left corner, where it cannot be missed
        box = label(layout, warned, MARGIN_MM + 6, MARGIN_MM + 6, 90,
                    6 + 3.5 * (warned.count("\n") + 1), get("sheet.warning.pt"), bold=True,
                    color=QColor(*get("sheet.warning.colour")))
        box.setBackgroundEnabled(True)
        box.setFrameEnabled(True)
    return layout


def render(area, paper="a4", portrait=False):
    """Write build/sheet/<area id>.pdf and .qgs; returns the PDF path."""
    QgsApplication.setPrefixPath("/usr", True)
    app = QgsApplication([], False)
    app.initQgis()
    OUT.mkdir(parents=True, exist_ok=True)
    project = QgsProject.instance()
    crs = QgsCoordinateReferenceSystem.fromProj(area.proj)
    project.setCrs(crs)
    layers = CH.chart_layers(CS.Panels(project, area))
    layout = layout_page(project, crs, area, layers, paper, portrait)
    pdf = OUT / f"{area.id}.pdf"
    CH.export(layout, pdf)
    CH.fill_layer_tree(project, area, layers, None)
    CH.save_project(OUT / f"{area.id}.qgs", layout, "sheet")
    app.exitQgis()
    return pdf
