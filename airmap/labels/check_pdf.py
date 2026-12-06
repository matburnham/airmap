"""Check a sheet's PDF against the placer: every pinned label's text must lie inside its box
(docs/LABELS.md 7.2, check 4).  python3 -m airmap.labels.check_pdf <name> [paper]"""
import sys

from airmap.build.area import MARGIN_MM
from airmap.build.gio import read


def check(pdf, edges, mw, mh, tol=0.3):
    import pymupdf
    mm = 25.4 / 72
    ox, oy = MARGIN_MM + mw / 2, MARGIN_MM + mh / 2
    spans = [(s["text"].strip(), tuple(v * mm for v in s["bbox"]))
             for b in pymupdf.open(str(pdf))[0].get_text("dict")["blocks"]
             for ln in b.get("lines", []) for s in ln["spans"] if s["text"].strip()]
    bad, n = [], 0
    boxes = {a["id"]: g.bounds for a, g in read(edges, "label_box")}
    for a, _ in read(edges, "label_point"):
        x0, y0, x1, y1 = (v / 250.0 for v in boxes[a["id"]])
        X0, X1, Y0, Y1 = ox + x0, ox + x1, oy - y1, oy - y0
        first = a["text"].split("\n")[0]
        if a["style"] == "cas":       # printed as the name, then the class letter and limits
            first = a["name"]
        hits = [b for t, b in spans if (t == first or (a["style"] == "cas" and t.startswith(first))) and b[0] >= X0 - 3 and b[2] <= X1 + 3
                and b[1] >= Y0 - 3 and b[3] <= Y1 + 3]
        n += 1
        if not hits:
            bad.append((a["id"], a["text"])); continue
        b = hits[0]
        if b[0] < X0 - tol or b[2] > X1 + tol or b[1] < Y0 - tol or b[3] > Y1 + tol:
            bad.append((a["id"], a["text"], [round(v, 2) for v in b], [round(v, 2) for v in (X0, Y0, X1, Y1)]))
    return n, bad


def tier4_overlaps(pdf, edges, mw, mh, tol=0.3, min_mm2=0.3):
    """Printed text that partly covers a placed label's box without lying inside one: a label
    QGIS placed (road number, river name, contour figure) over a label the build placed
    (docs/LABELS.md step 7). Returns [(text, span in mm, box)]."""
    import pymupdf
    mm = 25.4 / 72
    ox, oy = MARGIN_MM + mw / 2, MARGIN_MM + mh / 2
    # Upright text only: the box of a turned span is much larger than the text
    spans = [(s["text"].strip(), tuple(v * mm for v in s["bbox"]))
             for b in pymupdf.open(str(pdf))[0].get_text("dict")["blocks"]
             for ln in b.get("lines", []) if abs(ln["dir"][1]) < 0.01
             for s in ln["spans"] if s["text"].strip()]
    boxes = [(a["kind"], (ox + g.bounds[0] / 250.0, oy - g.bounds[3] / 250.0,
                          ox + g.bounds[2] / 250.0, oy - g.bounds[1] / 250.0))
             for a, g in read(edges, "label_box")]
    out = []
    for t, b in spans:
        hit = None
        inside = False
        for k, x in boxes:
            w = min(b[2], x[2]) - max(b[0], x[0])
            h = min(b[3], x[3]) - max(b[1], x[1])
            if w <= 0 or h <= 0:
                continue
            if b[0] >= x[0] - tol and b[2] <= x[2] + tol and b[1] >= x[1] - tol and b[3] <= x[3] + tol:
                inside = True
                break
            if w * h >= min_mm2:
                hit = (t, [round(v, 1) for v in b], k)
        if hit and not inside:
            out.append(hit)
    return out


if __name__ == "__main__":
    from airmap.render import sheet
    import json
    name = sys.argv[1]
    mw, mh = json.load(open(sheet.OUT / f"{name}_labels.json"))["map_mm"]
    n, bad = check(sheet.OUT / f"{name}.pdf", sheet.OUT / f"{name}_edges.gpkg", mw, mh)
    print(f"{n} labels, {len(bad)} outside their box")
    for b in bad[:20]:
        print(b)
    over = tier4_overlaps(sheet.OUT / f"{name}.pdf", sheet.OUT / f"{name}_edges.gpkg", mw, mh)
    print(f"{len(over)} printed texts partly over a placed label's box")
    for o in over[:30]:
        print(o)
