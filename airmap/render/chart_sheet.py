"""Phase 3 review sheets: our chart beside the CAA chart, per reference square.

  CAA chart (scan) | our chart: base map D, OSM landmarks, aeronautical layers | notes
  below: the airspace, sites and aerodromes in the square, for checking labels.

A4 landscape, both panels at 1:250,000. Local review only: the PDF embeds the chart scan (PLAN 9).
Rebuild: bin/airmap --sh "python3 -m airmap.render.chart_sheet [squares]"
"""
import sys

from qgis.core import (Qgis, QgsApplication, QgsCoordinateReferenceSystem,
                       QgsLayoutExporter, QgsLayoutSize, QgsPrintLayout, QgsProject,
                       QgsRectangle, QgsReferencedRectangle, QgsUnitTypes)

from airmap.build.area import SCALE, Area
from airmap.paths import BUILD
from airmap.reference.mapwarper import load_squares
from airmap.render import aero_sheet as AS
from airmap.render import aero_style as A
from airmap.render import compare_sheet as CS
from airmap.render import style as S

AERO = BUILD / "aero" / "aero.gpkg"
OUT = BUILD / "chart"
ROUND = 2
PAGE_W, PAGE_H = 297.0, 210.0   # A4 landscape (organiser: most use is A4)
NOTES = """Phase 3, round 2

Print on A4 at actual size (no fit to page). Left: CAA chart (© CAA, reference only). Right: ours.

Changed since round 1
- "+" only for an upper limit of FL195 or above; otherwise both limits (Bristol CTR D SFC-FL105, Solent CTA D 2000'-5500').
- Bands half as wide again (3.75 mm; level change 1.5 mm), with a darker line on the boundary.
- Level-change band wholly on the side with the lower base (split only where both bases are equal).
- LTMA for the London TMA.
- ATZ and MATZ: fewer, larger dots. ATZ dots and P/R/D boundaries #912958; NOTAM boundaries thicker, longer dashes.
- Hang-glider sites: 10.5 mm site symbol, not the 2 NM area.
- Road numbers in the road colour, fewer of them.
- Power lines over roads and railways.
- Hatching of adjoining danger areas merged (no doubled hatching).
- Roundabouts on motorway, A and B roads (white ring). Motorway services: S diamond.

Questions
1. Holyhead CTA 2, 6, 7, 12, 17, 19 are class C (FL35-FL195) in the AIXM: drawn like D.
2. Parachute drop zones: we draw the AIXM 1.5/2 NM circle. Should it be a fixed symbol, like the hang-glider sites?
3. Roundabouts: right roads and size? Too many in towns?
"""


def chart_layers(P, names=True):
    """Our chart, top first (map item order)."""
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
    vrp = P.vec(AERO, "vrp", "VRP")
    S.style(vrp, "vrp")
    base = P.candidate("D", names=names) or []
    top = list(reversed(aero))
    obstacle = next(l for l in top if l.name() == "aero obstacle")
    top.remove(obstacle)  # obstacles over VRP markers: the hazard must stay visible
    return [obstacle, vrp] + top + marks + base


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
    CS.add_label(layout, NOTES, nx, y1, PAGE_W - nx - CS.M, PAGE_H - y1 - CS.M,
                 S.text_format(6))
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


def save_project(path):
    project = QgsProject.instance()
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
        export(page(sq), pdf)
        save_project(OUT / f"{sq['id']}.qgs")
        print(pdf, flush=True)
    app.exitQgis()


if __name__ == "__main__":
    main(sys.argv[1:])
