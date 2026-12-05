"""A full sheet at 1:250,000: the chart with graticule and marginalia (PLAN 2.1).

Page: the map, a column at its right for the upright 100 mm check line, and a strip
below with the title, notices, data dates, scale bars and the level check line.
Used by `airmap sheet`, after the ground map for the area is built.
"""
import json
import re
from datetime import date

from pyproj import Proj
from qgis.core import (Qgis, QgsApplication, QgsCoordinateReferenceSystem,
                       QgsLayoutItemLabel, QgsLayoutItemMap, QgsLayoutItemMapGrid,
                       QgsLayoutItemPolyline, QgsLayoutItemScaleBar, QgsLayoutMeasurement,
                       QgsLayoutPoint, QgsLayoutSize, QgsLineSymbol, QgsPrintLayout,
                       QgsProject, QgsRectangle, QgsUnitTypes)
from qgis.PyQt.QtCore import QPointF, Qt
from qgis.PyQt.QtGui import QColor, QPolygonF

from airmap import airac
from airmap.build.area import CHECK_COLUMN_MM, MARGIN_MM, SCALE, map_mm, page_mm
from airmap.paths import BUILD, MANIFEST, SRC
from airmap.render import chart_sheet as CH
from airmap.render import compare_sheet as CS
from airmap.render import style as S

OUT = BUILD / "sheet"
CHECK_MM = 100.0
GRATICULE_DEG = 10 / 60
RED = QColor(200, 0, 0)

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


def label(layout, text, x, y, w, h, size, bold=False, color=None, align=None, family=S.FONT):
    item = QgsLayoutItemLabel(layout)
    item.setText(text)
    item.setTextFormat(S.text_format(size, color, bold=bold, family=family))
    if align is not None:
        item.setHAlign(align)
    item.attemptMove(QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters))
    item.attemptResize(QgsLayoutSize(w, h, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(item)
    return item


def rule(layout, pts):
    item = QgsLayoutItemPolyline(QPolygonF([QPointF(x, y) for x, y in pts]), layout)
    item.setSymbol(QgsLineSymbol([S.line(S.C["ink"], 0.2, cap=Qt.PenCapStyle.FlatCap)]))
    layout.addLayoutItem(item)


def check_line(layout, x, y, level):
    """A 100 mm line with end ticks, from (x, y) rightwards or downwards."""
    dx, dy = (CHECK_MM, 0) if level else (0, CHECK_MM)
    tx, ty = (0, 1.5) if level else (1.5, 0)
    rule(layout, [(x, y), (x + dx, y + dy)])
    for px, py in ((x, y), (x + dx, y + dy)):
        rule(layout, [(px - tx, py - ty), (px + tx, py + ty)])


def graticule(mp):
    """10 minute lines of latitude and longitude, numbered inside the frame."""
    g = QgsLayoutItemMapGrid("graticule", mp)
    g.setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
    g.setIntervalX(GRATICULE_DEG)
    g.setIntervalY(GRATICULE_DEG)
    g.setStyle(QgsLayoutItemMapGrid.GridStyle.Solid)
    g.setLineSymbol(QgsLineSymbol([S.line(QColor(40, 40, 40, 170), 0.12)]))
    g.setAnnotationEnabled(True)
    # Fira has no prime glyph, so minutes take an apostrophe.
    g.setAnnotationFormat(QgsLayoutItemMapGrid.AnnotationFormat.CustomFormat)
    g.setAnnotationExpression(
        "with_variable('tm', round(abs(@grid_number) * 60),"
        " concat(to_string(floor(@tm / 60)), '°', lpad(to_string(@tm % 60), 2, '0'), '\\'',"
        " CASE WHEN @grid_axis = 'x' THEN (CASE WHEN @grid_number < 0 THEN 'W' ELSE 'E' END)"
        " ELSE 'N' END))")
    g.setAnnotationTextFormat(S.text_format(5.5, family=S.FONT_C, halo=0.5))
    side = QgsLayoutItemMapGrid.BorderSide
    for s in (side.Left, side.Right, side.Top, side.Bottom):
        g.setAnnotationPosition(QgsLayoutItemMapGrid.AnnotationPosition.InsideMapFrame, s)
        g.setAnnotationDirection(QgsLayoutItemMapGrid.AnnotationDirection.Horizontal, s)
    g.setAnnotationFrameDistance(1.0)
    mp.grids().addGrid(g)


def scale_bar(layout, mp, x, y, unit, name, per_segment):
    sb = QgsLayoutItemScaleBar(layout)
    sb.setStyle("Single Box")
    sb.setLinkedMap(mp)
    sb.setUnits(unit)
    sb.setUnitLabel(name)
    sb.setUnitsPerSegment(per_segment)
    sb.setNumberOfSegments(4)
    sb.setNumberOfSegmentsLeft(0)
    sb.setHeight(1.2)
    sb.setTextFormat(S.text_format(5.5))
    sb.attemptMove(QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(sb)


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
    mp.setFrameStrokeWidth(QgsLayoutMeasurement(0.3, QgsUnitTypes.LayoutMillimeters))
    mp.setExtent(QgsRectangle(-area.half_w, -area.half_h, area.half_w, area.half_h))
    mp.setScale(SCALE)
    layout.addLayoutItem(mp)
    graticule(mp)

    # Upright check line beside the map.
    cx = MARGIN_MM + mw + CHECK_COLUMN_MM / 2 + 1.5
    cy = MARGIN_MM + (mh - CHECK_MM) / 2
    check_line(layout, cx, cy, level=False)
    side = label(layout, "100 mm check line", cx - 31, cy + CHECK_MM / 2 - 2, 60, 3.5, 5.5,
                 align=Qt.AlignmentFlag.AlignHCenter)
    side.setItemRotation(-90, True)

    aip, dates = data_dates()
    top = MARGIN_MM + mh + 1.5
    full = pw - 2 * MARGIN_MM
    # Landscape: text on the left, scales and check line on the right. Portrait: the
    # text takes the width, with scales and check line under it.
    text_w = full if portrait else full - CHECK_MM - 8
    label(layout, f"{area.title}  —  1:250,000  —  {paper.upper()}", MARGIN_MM, top, text_w, 4.5,
          8.5, bold=True)
    label(layout, "PRINT AT ACTUAL SIZE (DO NOT FIT TO PAGE) AND MEASURE BOTH CHECK LINES. "
          "NOT FOR NAVIGATION: unfinished and unchecked.",
          MARGIN_MM, top + 4.5, text_w, 3.5, 6, bold=True)
    notes = " ".join([
        dates,
        f"Built {date.today()}. True north up; magnetic variation not shown; meridian "
        f"convergence up to {max_convergence(area):.1f}° at the edges. Heights in feet. "
        "Obstacles below 328 ft AGL may not be shown; cable spans are inferred.",
        NOT_DEPICTED,
        "Contains OS data © Crown copyright and database right 2026 (OGL v3). "
        "© OpenStreetMap contributors (ODbL). Aeronautical data from NATS, transformed; "
        "for aviation use only."])
    body = label(layout, notes, MARGIN_MM, top + 8.2, text_w, ph - MARGIN_MM - top - 8.2
                 - (20 if portrait else 0), 5.2, family=S.FONT_C)
    body.setMode(QgsLayoutItemLabel.Mode.ModeFont)

    rx = MARGIN_MM if portrait else pw - MARGIN_MM - CHECK_MM - 2
    ry = ph - MARGIN_MM - 19 if portrait else top + 1
    lx = pw - MARGIN_MM - CHECK_MM - 2 if portrait else rx
    scale_bar(layout, mp, rx, ry, Qgis.DistanceUnit.Kilometers, "km", 5)
    scale_bar(layout, mp, rx, ry + 9, Qgis.DistanceUnit.NauticalMiles, "NM", 2.5)
    ly = ry + (9 if portrait else 21)
    check_line(layout, lx, ly, level=True)
    label(layout, "100 mm check line", lx, ly + 1, CHECK_MM, 3.5, 5.5,
          align=Qt.AlignmentFlag.AlignHCenter)

    warned = "\n".join(t for t in (out_of_date(aip, date.today()), CH.warning_text().strip())
                       if t)
    if warned:  # over the map's top left corner, where it cannot be missed
        box = label(layout, warned, MARGIN_MM + 6, MARGIN_MM + 6, 90,
                    6 + 3.5 * (warned.count("\n") + 1), 7, bold=True, color=RED)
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
