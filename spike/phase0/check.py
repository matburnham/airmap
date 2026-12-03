"""Phase 0 spike checks on the exported PDF.

1. No raster images (pdfimages -list) and all fonts embedded (pdffonts).
2. Positions: the magenta test crosses drawn at VRPs are found in the PDF vector
   content and compared with where the projection says they belong. The expected
   position is computed independently of QGIS: pyproj forward TM, then the layout
   geometry from sheet_params. Target: within 0.1 mm.
3. Check lines: the 100 mm check-line paths measure 100 mm in PDF units.
"""
import subprocess
import sys

import pymupdf as fitz
from osgeo import ogr
from pyproj import Proj

from sheet_params import MAP_H_MM, MAP_W_MM, MAP_X_MM, MAP_Y_MM, PROJ, SCALE

PDF = sys.argv[1] if len(sys.argv) > 1 else "/work/build/spike/solent_a3.pdf"
GPKG = "/work/build/spike/spike.gpkg"
PT = 72 / 25.4  # PDF points per mm
TOL_MM = 0.1


def images_and_fonts():
    imgs = subprocess.run(["pdfimages", "-list", PDF], capture_output=True, text=True).stdout
    n_img = len(imgs.strip().splitlines()) - 2
    fonts = subprocess.run(["pdffonts", PDF], capture_output=True, text=True).stdout
    rows = fonts.strip().splitlines()[2:]
    not_emb = [r for r in rows if r.split()[-5] != "yes"]
    print(f"raster images: {n_img}  -> {'PASS' if n_img == 0 else 'FAIL'}")
    print(f"fonts: {len(rows)}, not embedded: {len(not_emb)}  -> {'PASS' if not not_emb else 'FAIL'}")
    for r in rows:
        print("   ", r.split()[0])
    return n_img == 0 and not not_emb


def expected_positions():
    p = Proj(PROJ)
    ds = ogr.Open(GPKG)
    out = {}
    for f in ds.GetLayerByName("vrp"):
        x, y = p(f.GetField("lon"), f.GetField("lat"))
        # Page mm, origin top-left, y down (PDF viewers / PyMuPDF convention).
        px = MAP_X_MM + MAP_W_MM / 2 + x / SCALE * 1000
        py = MAP_Y_MM + MAP_H_MM / 2 - y / SCALE * 1000
        if MAP_X_MM <= px <= MAP_X_MM + MAP_W_MM and MAP_Y_MM <= py <= MAP_Y_MM + MAP_H_MM:
            out[f.GetField("name")] = (px, py)
    return out


def found_crosses(page):
    """Centres of magenta cross markers, in page mm."""
    found = []
    for d in page.get_drawings():
        col = d.get("color")
        if not col or abs(col[0] - 1) > 0.01 or col[1] > 0.01 or abs(col[2] - 1) > 0.01:
            continue
        # Centre = intersection of the two strokes = midpoint of each stroke.
        mids = [((it[1].x + it[2].x) / 2, (it[1].y + it[2].y) / 2)
                for it in d["items"] if it[0] == "l"]
        if not mids:
            continue
        cx = sum(m[0] for m in mids) / len(mids) / PT
        cy = sum(m[1] for m in mids) / len(mids) / PT
        found.append((cx, cy))
    return found


def positions(page):
    exp = expected_positions()
    got = found_crosses(page)
    worst = 0.0
    print(f"test markers: expected {len(exp)}, found {len(got)}")
    for name, (ex, ey) in sorted(exp.items()):
        d, (gx, gy) = min(((((gx - ex) ** 2 + (gy - ey) ** 2) ** 0.5, (gx, gy)) for gx, gy in got),
                          default=(999, (0, 0)))
        worst = max(worst, d)
        print(f"   {name[:34]:34s} dx {gx - ex:+.4f} dy {gy - ey:+.4f} mm  |d| {d:.4f}")
    ok = worst <= TOL_MM and len(got) >= len(exp)
    print(f"worst position error {worst:.4f} mm (tolerance {TOL_MM}) -> {'PASS' if ok else 'FAIL'}")
    return ok


def check_lines(page):
    """Find straight 100 mm black strokes."""
    lens = []
    for d in page.get_drawings():
        for it in d["items"]:
            if it[0] != "l":
                continue
            a, b = it[1], it[2]
            L = ((a.x - b.x) ** 2 + (a.y - b.y) ** 2) ** 0.5 / PT
            if 99 < L < 101:
                lens.append((L, "horizontal" if abs(a.y - b.y) < 1e-3 else "vertical"))
    for L, o in lens:
        print(f"   check line {o}: {L:.4f} mm")
    ok = {o for L, o in lens if abs(L - 100) < 0.01} == {"horizontal", "vertical"}
    print(f"check lines -> {'PASS' if ok else 'FAIL'}")
    return ok


def main():
    doc = fitz.open(PDF)
    page = doc[0]
    print(f"page {page.rect.width / PT:.2f} x {page.rect.height / PT:.2f} mm")
    results = [images_and_fonts(), positions(page), check_lines(page)]
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
