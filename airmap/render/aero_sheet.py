"""Phase 2 review sheets: aeronautical data over the reference squares (A3, 1:250,000).

  CAA chart (scan) | base map D + aero layers | chart + aero overlay (magenta)
  below: every airspace, MATZ part and site in the square with its limits, for spot
  checks against the AIP.

Local review only: the PDF embeds the chart scan (PLAN 9).
"""
import sys

from pyproj import Transformer
from qgis.core import (Qgis, QgsApplication, QgsCoordinateReferenceSystem,
                       QgsLayoutExporter, QgsPrintLayout, QgsProject, QgsUnitTypes,
                       QgsLayoutSize)
from shapely.geometry import box

from airmap.build.area import SCALE, Area
from airmap.build.gio import read
from airmap.paths import BUILD
from airmap.reference.mapwarper import load_squares
from airmap.render import compare_sheet as CS
from airmap.render import style as S

AERO = BUILD / "aero" / "aero.gpkg"
OUT = BUILD / "aero"
LAYERS = ["airspace", "matz", "wind_farm", "cable", "runway", "aerodrome", "site"]


def aero_layers(P, overlay=False):
    out = []
    for name in LAYERS:
        lyr = P.vec(AERO, name, f"aero {name}{' overlay' if overlay else ''}")
        S.aero_style(lyr, name, overlay)
        out.append(lyr)
    obs = P.vec(AERO, "obstacle", "obstacles")
    S.style(obs, "obstacle")
    out.append(obs)
    return list(reversed(out))  # map item order: top first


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
        up = "+" if a["upper_plus"] else a["upper"]
        lines.append(f"{a['layer']}: {a['name']} {a['ident'] if a['layer'] in ('danger', 'restricted', 'prohibited') else ''} "
                     f"{a['classes']} {a['lower']}-{up}{' (' + ', '.join(extra) + ')' if extra else ''}")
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
    CS.add_label(layout, f"{sq['title']}  —  Phase 2 aeronautical data check  —  1:250,000, "
                 f"{sq['size_km']} km square", CS.M, CS.M, CS.PAGE_W - 2 * CS.M, 8,
                 S.text_format(11, bold=True))
    y1 = CS.M + CS.TITLE_H
    xs = [CS.M + i * (size + CS.GAP) for i in range(3)]
    base = P.candidate("D", names=False) or []
    panels = [
        (xs[0], [chart] if chart else [], "CAA 1:250k chart (© CAA, reference only)"),
        (xs[1], aero_layers(P) + [P.vrp()] + base, "Base map D + aeronautical data (provisional style)"),
        (xs[2], aero_layers(P, overlay=True) + ([chart] if chart else []),
         "Chart with our airspace, sites and aerodromes overlaid (magenta)"),
    ]
    for x, layers, cap in panels:
        CS.add_map(layout, crs, area, layers, x, y1, size, cap)
    y2 = y1 + size + CS.CAP_H + CS.GAP
    listing = square_listing(area)
    half = (len(listing) + 1) // 2
    w = (CS.PAGE_W - 2 * CS.M - CS.GAP) / 2
    for i, chunk in enumerate((listing[:half], listing[half:])):
        CS.add_label(layout, "\n".join(chunk), CS.M + i * (w + CS.GAP), y2, w,
                     CS.PAGE_H - y2 - CS.M, S.text_format(6.5, family=S.FONT_C))
    return layout


def main(ids):
    QgsApplication.setPrefixPath("/usr", True)
    app = QgsApplication([], False)
    app.initQgis()
    for sq in load_squares(ids or None):
        layout = page(sq)
        pdf = OUT / f"review_{sq['id']}.pdf"
        s = QgsLayoutExporter.PdfExportSettings()
        s.dpi = 300
        s.rasterizeWholeImage = False
        s.textRenderFormat = Qgis.TextRenderFormat.AlwaysText
        if QgsLayoutExporter(layout).exportToPdf(str(pdf), s) != QgsLayoutExporter.Success:
            raise RuntimeError(f"export failed for {sq['id']}")
        print(pdf, flush=True)
    app.exitQgis()


if __name__ == "__main__":
    main(sys.argv[1:])
