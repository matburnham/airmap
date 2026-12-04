"""Phase 3 review sheets: our chart beside the CAA chart, per reference square.

  CAA chart (scan) | our chart: base map D, OSM landmarks, aeronautical layers | notes
  below: the airspace, sites and aerodromes in the square, for checking labels.

A3, both panels at 1:250,000. Local review only: the PDF embeds the chart scan (PLAN 9).
Rebuild: bin/airmap --sh "python3 -m airmap.render.chart_sheet [squares]"
"""
import sys

from qgis.core import (Qgis, QgsApplication, QgsCoordinateReferenceSystem,
                       QgsLayoutExporter, QgsLayoutSize, QgsPrintLayout, QgsProject,
                       QgsUnitTypes)

from airmap.build.area import SCALE, Area
from airmap.paths import BUILD
from airmap.reference.mapwarper import load_squares
from airmap.render import aero_sheet as AS
from airmap.render import aero_style as A
from airmap.render import compare_sheet as CS
from airmap.render import style as S

AERO = BUILD / "aero" / "aero.gpkg"
OUT = BUILD / "chart"
ROUND = 1
NOTES = """Phase 3, round 1: aeronautical symbology

Print at actual size (A3, no fit to page). Left: CAA chart (© CAA, reference only). Right: ours.

New this round
- Controlled airspace: translucent band inside the edge of the union of all displayed CAS, in the class colour (A magenta, D blue-violet, E pale violet); a narrow band, half in each side's colour, where the limits change inside it. Label along the band: name, class letter reversed out of a box, limits.
- Surface-based CAS and ATZs share one pink tint.
- ATZ: magenta dotted circle. MATZ: dotted blue-violet outline of the amalgamated zones, faint fill.
- P/R/D: crimson boundary with a hatched inside band; broken boundary when activated by NOTAM.
- TMZ / RMZ: scalloped edge (none in these squares).
- Aerodromes: runway pattern (AIXM; OSM hard runways for military, unlicensed and disused fields), else a minor-aerodrome disc; heliport H; disused dashed circle; name and elevation.
- Sites: G and M circles with winch altitude; G/n.n beside aerodromes; parachute and hang-glider glyphs; T/U marks.
- Wind farms of 10+ turbines: one shaded area with the highest turbine labelled.

Questions for this round
1. Band widths (wide 2.5 mm, narrow 1.0 mm) and tint strength.
2. Narrow band centred on the level change, half in each colour: acceptable?
3. Class C has no legend entry: drawn as D.
4. CAS label text: full name without sector number ('SOLENT CTA'); the chart abbreviates (LTMA).
5. Aerodrome labels: name and elevation only (no ICAO code or frequency, 6.2).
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
        QgsLayoutSize(CS.PAGE_W, CS.PAGE_H, QgsUnitTypes.LayoutMillimeters))
    CS.add_label(layout, f"{sq['title']}  —  Phase 3 cartography, round {ROUND}  —  "
                 f"1:250,000, {sq['size_km']} km square", CS.M, CS.M,
                 CS.PAGE_W - 2 * CS.M, 8, S.text_format(11, bold=True))
    y1 = CS.M + CS.TITLE_H
    xs = [CS.M + i * (size + CS.GAP) for i in range(2)]
    CS.add_map(layout, crs, area, [chart] if chart else [], xs[0], y1, size,
               "CAA 1:250k chart (© CAA, reference only)")
    CS.add_map(layout, crs, area, chart_layers(P), xs[1], y1, size, "Ours")
    nx = xs[1] + size + CS.GAP
    CS.add_label(layout, NOTES, nx, y1, CS.PAGE_W - nx - CS.M, size + 40, S.text_format(7.5))
    y2 = y1 + size + CS.CAP_H + CS.GAP
    listing = AS.square_listing(area)
    half = (len(listing) + 1) // 2
    w = (nx - CS.M - CS.GAP) / 2
    for i, chunk in enumerate((listing[:half], listing[half:])):
        CS.add_label(layout, "\n".join(chunk), CS.M + i * (w + CS.GAP), y2, w,
                     CS.PAGE_H - y2 - CS.M, S.text_format(6.5, family=S.FONT_C))
    return layout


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
        print(pdf, flush=True)
    app.exitQgis()


if __name__ == "__main__":
    main(sys.argv[1:])
