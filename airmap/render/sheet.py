"""A full sheet at 1:250,000: the chart with graticule and marginalia (PLAN 2.1).

Page: the map, with the upright 100 mm check line just inside its right edge, and a
strip below with the title, the level check line that is also the km and NM scale,
and the notices and data dates across the full width.
Used by `airmap sheet`, after the ground map for the area is built.
"""
import json
import re
import textwrap
from datetime import date

from pyproj import Proj
from shapely.geometry import box
from qgis.core import (Qgis, QgsApplication, QgsCoordinateReferenceSystem,
                       QgsLayoutItemLabel, QgsLayoutItemMap, QgsLayoutItemMapGrid, QgsLayoutItemPage,
                       QgsLayoutItemPolyline, QgsLayoutMeasurement,
                       QgsLayoutPoint, QgsLayoutSize, QgsLineSymbol, QgsPrintLayout,
                       QgsProject, QgsRectangle, QgsUnitTypes)
from qgis.PyQt.QtCore import QPointF, Qt
from qgis.PyQt.QtGui import QColor, QPolygonF

from airmap import airac
from airmap.build.area import MARGIN_MM, SCALE, map_mm, page_mm
from airmap.paths import BUILD, MANIFEST, SRC
from airmap.render import aero_style as A
from airmap.render import chart_sheet as CH
from airmap.render import compare_sheet as CS
from airmap.render import label_check, sheet_edges
from airmap.render import style as S
from airmap.settings import get

OUT = BUILD / "sheet"
CHECK_MM = 100.0
KM_MM, NM_MM = 1000.0 / (SCALE / 1000), 1852.0 / (SCALE / 1000)   # on paper
SCALE_ROW_MM = 8.5        # height of the title and scale row of the strip
SCALE_END_MM = 4.0        # room right of the scale for its last figure
NOTE_PT = get("sheet.note_pt")
WARNING_PT = get("sheet.warning.pt")
MM_PER_PT, CHAR_EM, LINE_EM = 25.4 / 72, 0.46, 1.25   # allowances for wrapped text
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


def warning_lines(aip, today, found, chars, others=0, max_lines=None):
    """(lines for the foot of the sheet, lines for a second page or []). `found` are the
    build's warnings (airmap.issues) that concern the sheet, `others` how many more
    concern the rest of GB. All of them are printed: on the sheet when they fit, else
    as many as fit, then "CONTINUED ON PAGE 2" and the whole list on a second page.
    ([], []) when there are no warnings."""
    max_lines = max_lines or get("sheet.warning.max_lines")
    head = [t for t in [out_of_date(aip, today)] if t]

    def wrapped(blocks):
        return [line for t in head + blocks for line in textwrap.wrap(t, chars)]
    lines = wrapped(CH.warning_blocks(found, others, 10 ** 6))
    if len(lines) <= max_lines:
        return lines, []
    full = wrapped(CH.warning_blocks(found, others, 10 ** 6, full=True))
    return lines[:max_lines - 1] + ["CONTINUED ON PAGE 2"], full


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


def map_room(paper, portrait, area, extra=()):
    """(warning lines, the height they take, map width, map height, warning lines for
    page 2), mm. The warnings take their room from the map, never from its scale. The
    warnings are those that concern the area at its full height, so every one that
    concerns the shorter map is among them."""
    pw, _ = page_mm(paper, portrait)
    mw, mh = map_mm(paper, portrait)
    aip, _ = data_dates()
    found, others = CH.concerning(CH.warnings_found(), CH.sheet_bounds(area))
    found = found + list(extra)     # found on this sheet, concerning only it
    warned, page2 = warning_lines(aip, date.today(), found,
                                  int((pw - 2 * MARGIN_MM) / (WARNING_PT * MM_PER_PT * CHAR_EM)),
                                  others)
    warned_mm = len(warned) * WARNING_PT * MM_PER_PT * LINE_EM + (1.0 if warned else 0.0)
    return warned, warned_mm, mw, mh - warned_mm, page2


def under_check_line(area, mh):
    """The ground under the upright check line and its caption, in sheet metres."""
    per_mm = SCALE / 1000
    return box(area.half_w - (CHECK_INSET_MM + 5.0) * per_mm,
               -min(CHECK_MM + 3, mh) / 2 * per_mm,
               area.half_w, min(CHECK_MM + 3, mh) / 2 * per_mm)


def layout_page(project, crs, area, layers, paper, portrait, extra=()):
    pw, ph = page_mm(paper, portrait)
    full = pw - 2 * MARGIN_MM
    aip, dates = data_dates()
    warned, warned_mm, mw, mh, page2 = map_room(paper, portrait, area, extra)
    half_h = mh * SCALE / 2000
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
    mp.setExtent(QgsRectangle(-area.half_w, -half_h, area.half_w, half_h))
    mp.setScale(SCALE)
    layout.addLayoutItem(mp)
    graticule(mp)

    upright_check(layout, MARGIN_MM + mw - CHECK_INSET_MM, MARGIN_MM + (mh - CHECK_MM) / 2)

    # The strip: title and print notice beside the scale, then the notes full width.
    top = MARGIN_MM + mh + 0.8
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
    if warned:        # with the notes, in red (organiser, after round 7)
        label(layout, "\n".join(warned), MARGIN_MM, top + SCALE_ROW_MM, full, warned_mm,
              WARNING_PT, bold=True, color=QColor(*get("sheet.warning.colour")),
              family=S.FONT_C)
    notes_top = top + SCALE_ROW_MM + warned_mm
    body = label(layout, notes, MARGIN_MM, notes_top, full, ph - MARGIN_MM - notes_top,
                 NOTE_PT, family=S.FONT_C)
    body.setMode(QgsLayoutItemLabel.Mode.ModeFont)
    if page2:
        warnings_page(layout, pw, ph, page2, aip)
    return layout


def warnings_page(layout, pw, ph, lines, aip):
    """A second page listing every warning that concerns the sheet."""
    page = QgsLayoutItemPage(layout)
    page.setPageSize(QgsLayoutSize(pw, ph, QgsUnitTypes.LayoutMillimeters))
    layout.pageCollection().addPage(page)
    full = pw - 2 * MARGIN_MM
    y = MARGIN_MM
    for text, size, bold in ((f"WARNINGS CONCERNING THIS SHEET (page 2). Aeronautical data of "
                              f"{aip}.", get("sheet.title_pt"), True),
                             ("\n".join(lines), WARNING_PT, True)):
        item = QgsLayoutItemLabel(layout)
        item.setText(text)
        item.setTextFormat(S.text_format(size, QColor(*get("sheet.warning.colour")),
                                         bold=bold, family=S.FONT_C))
        item.attemptMove(QgsLayoutPoint(MARGIN_MM, y, QgsUnitTypes.LayoutMillimeters),
                         True, False, 1)
        h = 6 if size == get("sheet.title_pt") else ph - 2 * MARGIN_MM - 8
        item.attemptResize(QgsLayoutSize(full, h, QgsUnitTypes.LayoutMillimeters))
        layout.addLayoutItem(item)
        y += 8


def sheet_layers(P, edges_file):
    """The sheet's layers, top first, and the layer of names inside airspace."""
    layers = CH.chart_layers(P, vrp_source=edges_file)
    clear = P.vec(edges_file, "keep_clear", "under the check line")
    S.style(clear, "keep_clear")
    inner = P.vec(edges_file, "cas_label_inner", "airspace names inside")
    A.style(inner, "cas_label_inner")
    placed = []
    if get("labels.placed_by_build"):
        from airmap.labels import draw
        for name, fn in (("label_point", draw.style_points), ("label_line", draw.style_lines),
                         ("label_leader", draw.style_leaders), ("label_box", draw.style_boxes),
                         ("label_dropped", draw.style_dropped)):
            lyr = P.vec(edges_file, name, name.replace("_", " "))
            fn(lyr)
            placed.append(lyr)
    return placed + [clear, inner] + layers, inner


def unnamed_airspace(project, crs, area, mh, layers, edges, inner):
    """Draw the map to see which airspace names QGIS placed. Airspace left without one
    is named inside it, where there is room, and the map drawn again; what is still
    unnamed is returned as warnings for the sheet (SAFETY_FIXES 8)."""
    half_h = mh * SCALE / 2000
    if edges.unnamed is not None:      # the placer named what it could and says what it could not
        return edges.label_problems + [{"source": "sheet", "item": a["name"].strip(),
                 "problem": f"its name could not be placed ({a['label']})",
                 "effect": f"limits not printed on this sheet ({a['label']})", "bbox": None}
                for a, _ in edges.unnamed]

    def missing():
        placed = label_check.placed_names(project, layers, crs, area.half_w, half_h)
        return sheet_edges.unnamed(edges.regions, placed, edges.frame)
    gaps = missing()
    if gaps:
        edges.name_missing(gaps)
        inner.reload()
        gaps = missing()
    return [{"source": "sheet", "item": a["name"].strip(),
             "problem": f"its name could not be placed ({a['label']})",
             "effect": f"limits not printed on this sheet ({a['label']})", "bbox": None}
            for a, _ in gaps]


def render(area, paper="a4", portrait=False):
    """Write build/sheet/<area id>.pdf and .qgs; returns the PDF path."""
    QgsApplication.setPrefixPath("/usr", True)
    app = QgsApplication([], False)
    app.initQgis()
    OUT.mkdir(parents=True, exist_ok=True)
    S.PLACED = set(get("labels.placed_by_build"))
    project = QgsProject.instance()
    crs = QgsCoordinateReferenceSystem.fromProj(area.proj)
    project.setCrs(crs)
    P = CS.Panels(project, area)
    edges_file = OUT / f"{area.id}_edges.gpkg"
    extra = []
    for attempt in range(3):      # again with room made for what was found, until it is the same
        _, _, _, mh, _ = map_room(paper, portrait, area, extra)
        edges_file.unlink(missing_ok=True)
        edges = sheet_edges.build(area, mh * SCALE / 2000, [under_check_line(area, mh)],
                                  CH.AERO, P.d / "D.gpkg", edges_file)
        layers, inner = sheet_layers(P, edges_file)
        found = unnamed_airspace(project, crs, area, mh, layers, edges, inner)
        same = [f["item"] for f in found] == [f["item"] for f in extra]
        if found and not same and attempt < 2:
            project.removeMapLayers([l.id() for l in layers])
            extra = found
            continue
        extra = found
        break
    printed = [l for l in layers if l.name() != "label dropped"]      # a review layer, never printed
    layout = layout_page(project, crs, area, printed, paper, portrait, extra)
    pdf = OUT / f"{area.id}.pdf"
    CH.export(layout, pdf)
    CH.fill_layer_tree(project, area, layers, None)
    if get("labels.placed_by_build"):
        from airmap.labels import draw
        draw.group_layers(project)
    CH.save_project(OUT / f"{area.id}.qgs", layout, "sheet")
    app.exitQgis()
    return pdf
