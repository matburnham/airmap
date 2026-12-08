"""Check a sheet's PDF against the placer: every pinned label's text must lie inside its box
(docs/LABELS.md 7.2, check 4).  python3 -m airmap.labels.check_pdf <name> [paper]"""
import sys
import unicodedata

from airmap.build.area import MARGIN_MM
from airmap.build.gio import read


def norm(text):
    """Text as compared: ligatures (fi, fl, ff) and no-break spaces folded, spaces trimmed."""
    return unicodedata.normalize("NFKC", text).replace("\xa0", " ").strip()


def _spans(pdf):
    import pymupdf
    mm = 25.4 / 72
    return [(norm(s["text"]), tuple(v * mm for v in s["bbox"]))
            for b in pymupdf.open(str(pdf))[0].get_text("dict")["blocks"]
            for ln in b.get("lines", []) for s in ln["spans"] if s["text"].strip()]


def _items(a):
    """What a label should print, line by line: an airspace name as its name and its limits (the
    class letter is reversed out of a box), anything else as its lines of text."""
    if a.get("style") == "cas" or a.get("kind") == "cas_edge":
        return [x for x in (a.get("name"), a.get("limits")) if x]
    return [l for l in a["text"].split("\n") if l.strip()]


NEAR_MM = 3.0     # a span that holds the line among other words must lie this near the label's box


def _gap(b, box):
    """Distance in mm between two boxes (0 when they touch or overlap)."""
    dx = max(box[0] - b[2], b[0] - box[2], 0.0)
    dy = max(box[1] - b[3], b[1] - box[3], 0.0)
    return (dx * dx + dy * dy) ** 0.5


def find(item, spans, box):
    """The spans that print a label's line: those equal to it (after `norm`); only if there are
    none, those that contain it as whole words (QGIS may set two lines of a label as one span)
    and lie within NEAR_MM of the label's box. `box`: the label's (x0, y0, x1, y1) on the page."""
    same = [b for t, b in spans if t == item]
    if same:
        return same
    import re
    whole = re.compile(r"(?<!\w)" + re.escape(item) + r"(?!\w)")
    return [b for t, b in spans if whole.search(t) and _gap(b, box) <= NEAR_MM]


def check(pdf, edges, mw, mh, tol=0.3):
    """Every line of every pinned label (`label point`) lies inside its box, and every airspace
    name set along an edge (`label line`) has its text printed along its stretch. Each line is
    matched to the nearest span with its text. Returns (labels checked, [what is wrong])."""
    from shapely.geometry import Point, box as bx
    ox, oy = MARGIN_MM + mw / 2, MARGIN_MM + mh / 2
    spans = _spans(pdf)
    bad, n = [], 0
    boxes = {a["id"]: g.bounds for a, g in read(edges, "label_box")}
    for a, _ in read(edges, "label_point"):
        x0, y0, x1, y1 = (v / 250.0 for v in boxes[a["id"]])
        X0, X1, Y0, Y1 = ox + x0, ox + x1, oy - y1, oy - y0
        cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
        n += 1
        for item in map(norm, _items(a)):
            same = find(item, spans, (X0, Y0, X1, Y1))
            if not same:
                bad.append((a["id"], a["text"], f"'{item}' not printed")); continue
            b = min(same, key=lambda b: (((b[0] + b[2]) / 2 - cx) ** 2 + ((b[1] + b[3]) / 2 - cy) ** 2))
            if b[0] < X0 - tol or b[2] > X1 + tol or b[1] < Y0 - tol or b[3] > Y1 + tol:
                bad.append((a["id"], a["text"], [round(v, 2) for v in b],
                            [round(v, 2) for v in (X0, Y0, X1, Y1)]))
    for a, g in read(edges, "label_line"):
        if a["kind"] != "cas_edge":
            continue                  # a water's letters are spaced out: not checked by text
        n += 1
        x0, y0, x1, y1 = (v / 250.0 for v in g.bounds)
        zone = bx(ox + x0 - 3, oy - y1 - 3, ox + x1 + 3, oy - y0 + 3)
        line = max(getattr(g, "geoms", [g]), key=lambda p: p.length)
        here = []
        for t, b in spans:
            c = bx(*b).centroid
            if zone.contains(c):       # in metres on the sheet, so far along the stretch
                here.append((line.project(Point((c.x - ox) * 250.0, (oy - c.y) * 250.0)), t))
        for item in map(norm, _items(a)):
            want = item.replace(" ", "")
            # the pieces of the name (curved text is set in several runs), in order along the
            # stretch, either way round; other printed text near the stretch is left out
            pieces = sorted((d, t.replace(" ", "")) for d, t in here if t.replace(" ", "") in want)
            if want not in "".join(t for _, t in pieces) \
                    and want not in "".join(t for _, t in reversed(pieces)):
                bad.append((a["id"], a["label"], f"'{item}' not printed along its stretch"))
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
