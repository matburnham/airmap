"""Phase 3 review sheets: our chart beside the CAA chart, per reference square.

  CAA chart (scan) | our chart: base map D, OSM landmarks, aeronautical layers | notes
  below: the airspace, sites and aerodromes in the square, for checking labels.

A4 landscape, both panels at 1:250,000. Local review only: the PDF embeds the chart scan (PLAN 9).
Rebuild: bin/airmap --sh "python3 -m airmap.render.chart_sheet [squares]"
"""
import json
import sys
import textwrap

from qgis.core import (Qgis, QgsApplication, QgsCoordinateReferenceSystem,
                       QgsLayoutExporter, QgsLayoutSize, QgsPrintLayout, QgsProject,
                       QgsRectangle, QgsReferencedRectangle, QgsUnitTypes)
from qgis.PyQt.QtGui import QColor

from pyproj import Transformer
from shapely.geometry import box

from airmap.build.area import SCALE, Area
from airmap.build.gio import read
from airmap.paths import BUILD
from airmap.reference.mapwarper import load_squares
from airmap.render import aero_style as A
from airmap.render import panels as CS
from airmap.render import style as S

AERO = BUILD / "aero" / "aero.gpkg"
OUT = BUILD / "chart"
ROUND = 7
PAGE_W, PAGE_H = 297.0, 210.0   # A4 landscape (organiser: most use is A4)
NOTES = """Phase 3, round 7

Print on A4 at actual size (no fit to page). Left: CAA chart (© CAA, reference only). Right: ours.

Changed since round 6
- No ATZ marked inside controlled airspace that reaches up to its top (Southampton, Bournemouth).
- ATZs that adjoin keep the line between them, dotted once (Lee-on-Solent, Fleetlands).
- Coastline generalised: creeks too narrow to draw are filled and the line smoothed.
- New squares: Southampton and Bournemouth.

Lighting is as in the NATS obstacle data.
"""


PAD_KM = 10.0   # warnings within this distance of a sheet's edge concern the sheet



def square_listing(area):
    """Text list of the aero features intersecting the square."""
    tr = Transformer.from_crs(area.proj, "EPSG:4326", always_xy=True)
    x0, y0 = tr.transform(-area.half_w, -area.half_h)
    x1, y1 = tr.transform(area.half_w, area.half_h)
    b = (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
    sq = box(*b)
    lines = []
    air = sorted((a for a, g in read(AERO, "airspace", b) if g.intersects(sq)),
                 key=lambda a: (a["layer"], a["name"]))
    for a in air:
        extra = []
        if a["notam_only"]:
            extra.append("NOTAM only")
        if a["coast_fixed"]:
            extra.append("coast fixed")
        if a["atz_hidden"]:
            extra.append("hidden in CAS")
        lim = a["label"] or f"{a['lower']}-{a['upper']}"
        lines.append(f"{a['layer']}: {a['name']} {a['ident'] if a['layer'] in ('danger', 'restricted', 'prohibited') else ''} "
                     f"{lim}{' (' + ', '.join(extra) + ')' if extra else ''}")
    for a, g in read(AERO, "matz", b):
        if g.intersects(sq):
            lines.append(f"MATZ {a['name']} {a['part']}: {a['lower_ft'] or 'SFC'}-{a['upper_ft']} ft ALT")
    for a, g in read(AERO, "site", b):
        if g.intersects(sq):
            lines.append(f"site {a['kind']}: {a['name']} elev {a['elevation_ft']}"
                         f"{' cable ' + a['winch_label'] if a['winch_label'] else ''}")
    n_obs = sum(1 for _, g in read(AERO, "obstacle", b) if g.intersects(sq))
    lines.append(f"obstacles in square: {n_obs}")
    return lines

def warnings_found():
    """The aero build's warnings (airmap.issues), every item: a sheet merges only those that
    concern it (`concerning`)."""
    report = BUILD / "aero" / "report.json"
    if not report.exists():
        return []
    r = json.loads(report.read_text())
    return r.get("warnings_items", r.get("warnings", []))


def sheet_bounds(area, pad_km=PAD_KM):
    """Lon/lat bounds (west, south, east, north) of an area, padded."""
    return area.bounds(4326, pad_km * 1000.0)


def concerning(found, bounds):
    """(warnings that concern a sheet with these lon/lat bounds, how many others). Those with no
    place (the whole source) concern every sheet; bounds None: all. More than 20 of one problem
    and effect that concern the sheet are merged into one line that names some of them
    (issues.summarise); `others` counts items."""
    from airmap.issues import summarise
    if bounds is None:
        return summarise(list(found)), 0
    w, s, e, n = bounds
    mine = [i for i in found
            if not i.get("bbox") or not (i["bbox"][2] < w or i["bbox"][0] > e
                                         or i["bbox"][3] < s or i["bbox"][1] > n)]
    return summarise(mine), len(found) - len(mine)


def _sheet():
    from airmap.render import sheet
    return sheet


def incomplete(found):
    """True when something may be missing or the wrong shape on the sheet."""
    from airmap.issues import incomplete as is_incomplete
    return any(is_incomplete(i["effect"]) for i in found)


def warning_blocks(found, others, chars, full=False, fill=None):
    """The sheet's warnings as paragraphs, each wrapped to `chars`: a header, then one
    paragraph per warning (item and effect; with full=True the problem too). []
    when there is nothing to say."""
    if not found and not others:
        return []
    head = "INCOMPLETE SHEET: " if incomplete(found) else ""
    out = []
    if found:
        from airmap.issues import count
        out.append(f"{head}WARNING: {count(found)} items in the source data concerning this "
                   "sheet were not fully understood. Check them against the AIP before "
                   "using this sheet.")
    if others:
        out.append(f"{others} other warnings concern the rest of GB: build/aero/report.md.")
    for i in found:
        text = (f"{i['item']}: {i['problem']}. {i['effect']}" if full
                else f"{i['item']}: {i['effect']}")
        out.append("- " + text)
    fill = fill or (lambda t: textwrap.fill(t, chars, subsequent_indent="  "))
    return [fill(t) for t in out]


def warning_text(area=None, extra=(), fit=None, chars=55, fill=None):
    """(the build's warnings that concern a review sheet, to be printed on it, the lines for
    the pages after it). A sheet must not look complete when the build did not understand all
    of its sources. extra: warnings found on this square, as the placer's. With `fit` lines
    to spare, more warnings than that are cut to fit, then "CONTINUED ON PAGE 2", and the
    whole list is the second part."""
    found, others = concerning(warnings_found(), sheet_bounds(area) if area else None)
    found = found + list(extra)
    lines = [l for b in warning_blocks(found, others, chars, fill=fill) for l in b.split("\n")]
    page2 = []
    if fit is not None and len(lines) > fit:
        page2 = [l for b in warning_blocks(found, others, chars, full=True, fill=fill)
                 for l in b.split("\n")]
        lines = lines[:max(fit - 1, 1)] + ["CONTINUED ON PAGE 2"]
    return "\n".join(lines) + ("\n\n" if found or others else ""), page2


def chart_layers(P, names=True, vrp_source=AERO):
    """Our chart, top first (map item order). vrp_source: where the VRP layers come
    from (a sheet fits its own to its edges)."""
    aero = []
    for name in A.ORDER:
        lyr = P.vec(AERO, name, f"aero {name}")
        A.style(lyr, name)
        aero.append(lyr)
    marks = []
    lm = P.d / "landmarks.gpkg"
    if lm.exists():
        pts = P.vec(lm, "point", "landmarks")
        S.style(pts, "landmark")
        marks.append(pts)
    vrp = P.vec(vrp_source, "vrp", "VRP")
    S.style(vrp, "vrp")
    leader = P.vec(vrp_source, "vrp_leader", "VRP leader")
    S.style(leader, "vrp_leader")
    base = P.candidate("D", names=names) or []
    top = list(reversed(aero))
    obstacle = next(l for l in top if l.name() == "aero obstacle")
    top.remove(obstacle)  # obstacles over VRP markers: the hazard must stay visible
    ours = [obstacle, vrp, leader] + top + marks + base
    # Symbols, widths and text keep their proportion to the map when the QGIS window is
    # zoomed (organiser, round 4); at 1:250,000 they are as specified.
    for lyr in ours:
        if hasattr(lyr, "renderer") and hasattr(lyr.renderer(), "setReferenceScale"):
            lyr.renderer().setReferenceScale(SCALE)
    return ours


def placed_layers(P, area):
    """Our chart with the names placed by the build (as a sheet's), top first, and the problems
    the placer found: tier 1 labels dropped or overlapping, airspace without a name."""
    from airmap.render import sheet, sheet_edges
    edges_file = OUT / f"{area.id}_edges.gpkg"
    edges_file.unlink(missing_ok=True)
    edges = sheet_edges.build(area, area.half_h, [], AERO, P.d / "D.gpkg", edges_file,
                              graticule=False)
    layers = sheet.sheet_layers(P, edges_file)
    crs = QgsCoordinateReferenceSystem.fromProj(area.proj)
    mm = 2 * area.half_w / 250.0, 2 * area.half_h / 250.0
    return layers, sheet.unnamed_airspace(edges) + sheet.qgis_problems(layers, edges, area, crs, *mm)


def page(sq):
    area = Area.from_square(sq)
    project = QgsProject.instance()
    project.clear()
    crs = QgsCoordinateReferenceSystem.fromProj(area.proj)
    project.setCrs(crs)
    P = CS.Panels(project, area)
    chart = P.raster(CS.CHART_DIR / str(sq["map"]) / f"{area.id}.tif", "CAA chart")
    size = 2 * area.half_w / SCALE * 1000
    layout = QgsPrintLayout(project)
    layout.initializeDefaults()
    layout.pageCollection().page(0).setPageSize(
        QgsLayoutSize(PAGE_W, PAGE_H, QgsUnitTypes.LayoutMillimeters))
    CS.add_label(layout, f"{sq['title']}  —  Phase 3 cartography, round {ROUND}  —  "
                 f"1:250,000, {sq['size_km']} km square  —  built {_sheet().built_at()}", CS.M, CS.M,
                 PAGE_W - 2 * CS.M, 8, S.text_format(10, bold=True))
    y1 = CS.M + CS.TITLE_H
    xs = [CS.M + i * (size + CS.GAP) for i in range(2)]
    CS.add_map(layout, crs, area, [chart] if chart else [], xs[0], y1, size,
               "CAA 1:250k chart (© CAA, reference only)")
    ours, problems = placed_layers(P, area)
    CS.add_map(layout, crs, area, _sheet().printed(ours), xs[1], y1, size, "Ours")
    nx = xs[1] + size + CS.GAP
    from airmap.render import sheet
    box_w, box_h = PAGE_W - nx - CS.M, PAGE_H - y1 - CS.M
    from airmap.labels import measure
    chars = int(box_w / (6 * sheet.MM_PER_PT * sheet.CHAR_EM))
    # Wrapped as QGIS sets the box: measured in its font, so the line count is the printed one
    fill = lambda t: "\n".join(measure.wrap(t, box_w, 6, True, "  "))
    notes = [l for t in NOTES.split("\n") for l in measure.wrap(t, box_w, 6, True)]
    notes_lines = len(notes)
    warned, page2 = warning_text(area, problems, sheet.lines_fitting(box_h, 6) - notes_lines - 2,
                                 chars, fill)
    CS.add_label(layout, warned + "\n".join(notes), nx, y1, box_w, box_h,
                 S.text_format(6, QColor(200, 0, 0) if warned else None, bold=bool(warned)))
    y2 = y1 + size + CS.CAP_H + CS.GAP
    listing = square_listing(area)
    half = (len(listing) + 1) // 2
    w = (nx - CS.M - CS.GAP) / 2
    for i, chunk in enumerate((listing[:half], listing[half:])):
        CS.add_label(layout, "\n".join(chunk), CS.M + i * (w + CS.GAP), y2, w,
                     PAGE_H - y2 - CS.M, S.text_format(5.5, family=S.FONT_C))
    if page2:
        sheet.warnings_page(layout, PAGE_W, PAGE_H, page2, sheet.data_dates()[0])
    fill_layer_tree(project, area, ours, chart)
    from airmap.labels import draw
    draw.group_layers(project)
    return layout


def fill_layer_tree(project, area, ours, chart):
    """Show our layers (in draw order) and the chart scan (switched off) in the layer
    panel of the saved project, opening on the square in the sheet's projection."""
    root = project.layerTreeRoot()
    root.clear()
    for lyr in ours:
        root.addLayer(lyr)
    if chart:
        root.addLayer(chart).setItemVisibilityChecked(False)
    project.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(
        QgsRectangle(-area.half_w, -area.half_h, area.half_w, area.half_h), project.crs()))
    project.setBackgroundColor(S.C["sea"])


def save_project(path, layout, name="review sheet"):
    """Save the project with the review page as a print layout, so that QGIS Desktop
    can show exactly what is in the PDF (the map canvas places labels differently)."""
    project = QgsProject.instance()
    layout.setName(name)
    if not project.layoutManager().addLayout(layout):
        raise RuntimeError("cannot add the layout to the project")
    project.setFilePathStorage(Qgis.FilePathType.Relative)
    if not project.write(str(path)):
        raise RuntimeError(f"cannot write {path}")


def export(layout, pdf):
    s = QgsLayoutExporter.PdfExportSettings()
    s.dpi = 300
    s.rasterizeWholeImage = False
    s.textRenderFormat = Qgis.TextRenderFormat.AlwaysText
    if QgsLayoutExporter(layout).exportToPdf(str(pdf), s) != QgsLayoutExporter.Success:
        raise RuntimeError(f"export failed: {pdf}")


def main(ids):
    QgsApplication.setPrefixPath("/usr", True)
    app = QgsApplication([], False)
    app.initQgis()
    OUT.mkdir(parents=True, exist_ok=True)
    for sq in load_squares(ids or None):
        pdf = OUT / f"review_{sq['id']}.pdf"
        layout = page(sq)
        export(layout, pdf)
        save_project(OUT / f"{sq['id']}.qgs", layout)
        print(pdf, flush=True)
    app.exitQgis()


if __name__ == "__main__":
    main(sys.argv[1:])
