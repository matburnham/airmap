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

from airmap.build.area import SCALE, Area
from airmap.paths import BUILD
from airmap.reference.mapwarper import load_squares
from airmap.render import aero_sheet as AS
from airmap.render import aero_style as A
from airmap.render import compare_sheet as CS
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


WARNINGS_SHOWN = 8


def warnings_found():
    """The aero build's warnings (airmap.issues)."""
    report = BUILD / "aero" / "report.json"
    return json.loads(report.read_text()).get("warnings", []) if report.exists() else []


def warning_text():
    """The build's warnings, to be printed on a review sheet: a sheet must not look
    complete when the build did not understand all of its sources."""
    found = warnings_found()
    if not found:
        return ""
    out = [f"WARNING: {len(found)} items in the source data were not fully understood.",
           "Check them against the AIP before using this sheet."]
    out += [textwrap.fill(f"- {i['item']}: {i['effect']}", 55) for i in found[:WARNINGS_SHOWN]]
    if len(found) > WARNINGS_SHOWN:
        out.append(f"...and {len(found) - WARNINGS_SHOWN} more: build/aero/report.md")
    return "\n".join(out) + "\n\n"


def chart_layers(P, names=True, vrp_source=AERO):
    """Our chart, top first (map item order). vrp_source: where the VRP layers come
    from (a sheet fits its own to its edges)."""
    aero = []
    for name in A.ORDER:
        lyr = P.vec(AERO, "site" if name == "site_ring" else name, f"aero {name}")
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
                 f"1:250,000, {sq['size_km']} km square", CS.M, CS.M,
                 PAGE_W - 2 * CS.M, 8, S.text_format(10, bold=True))
    y1 = CS.M + CS.TITLE_H
    xs = [CS.M + i * (size + CS.GAP) for i in range(2)]
    CS.add_map(layout, crs, area, [chart] if chart else [], xs[0], y1, size,
               "CAA 1:250k chart (© CAA, reference only)")
    ours = chart_layers(P)
    CS.add_map(layout, crs, area, ours, xs[1], y1, size, "Ours")
    nx = xs[1] + size + CS.GAP
    warned = warning_text()
    CS.add_label(layout, warned + NOTES, nx, y1, PAGE_W - nx - CS.M, PAGE_H - y1 - CS.M,
                 S.text_format(6, QColor(200, 0, 0) if warned else None, bold=bool(warned)))
    y2 = y1 + size + CS.CAP_H + CS.GAP
    listing = AS.square_listing(area)
    half = (len(listing) + 1) // 2
    w = (nx - CS.M - CS.GAP) / 2
    for i, chunk in enumerate((listing[:half], listing[half:])):
        CS.add_label(layout, "\n".join(chunk), CS.M + i * (w + CS.GAP), y2, w,
                     PAGE_H - y2 - CS.M, S.text_format(5.5, family=S.FONT_C))
    fill_layer_tree(project, area, ours, chart)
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
