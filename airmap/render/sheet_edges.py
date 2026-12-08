"""What a sheet needs from the placer: its labels, written beside the sheet (PLAN 7.5).

The aero build places nothing for a sheet: `labels.run.place_page` chooses where each name
goes for the sheet's own frame, and this writes the layers QGIS draws (docs/LABELS.md).
"""
import math

from pyproj import Transformer
from shapely.ops import transform

from airmap.aero import bands
from airmap.build.gio import read, write
from airmap.labels import run
from airmap.labels.write import collect, report, write_json, write_layers, write_rows
from airmap.dimensions import M_PER_MM
from airmap.settings import get

VRP_SCHEMA = {"name": str, "aerodrome": str, "named": bool, "label": str, "dx": float,
              "top": float, "w": float, "h": float}


def build(area, half_h, keep_clear, aero, places, out, graticule=True):
    """Place the labels of a sheet and write them, the VRPs and keep_clear to the GeoPackage
    `out`. half_h: half the height of the map shown, metres; keep_clear: polygons on the map
    (sheet metres) that names and boxes must not go under; places: the ground map's GeoPackage;
    graticule: whether the layout prints graticule figures that labels must keep off."""
    to_ll = Transformer.from_crs(area.proj, "EPSG:4326", always_xy=True).transform
    rows_ll = list(read(aero, "vrp", area.bounds(4326, pad=10000)))
    placed = run.place_page(area, half_h, aero, places, keep_clear, rows_ll,
                            graticule_figures=graticule)
    write(out, "vrp", "Point", 4326, placed.vrps, VRP_SCHEMA)
    write(out, "vrp_leader", "Line", 4326, placed.leaders, {"name": str})
    write_layers(placed.page, placed.labels, out, placed.colours)
    write_json(str(out).replace("_edges.gpkg", "_labels.json"),
               {**report(placed.labels), "map_mm": [2 * placed.page.half_w, 2 * placed.page.half_h]})
    write(out, "keep_clear", "Polygon", 4326,
          [({}, transform(to_ll, k.segmentize(5000))) for k in keep_clear], {})
    return Edges(placed)


def blocks_of(width_mm, height_mm, block_mm, overlap_mm):
    """[(x0, y0, x1, y1, own)] for an area width_mm by height_mm centred on 0, 0: the frames of
    the placement blocks, row by row, each with the part it owns (a rectangle in the same
    millimetres). Owned parts tile the area; a frame reaches overlap_mm/2 into each neighbour."""
    def cuts(total):
        n = max(1, math.ceil(total / (block_mm - overlap_mm))) if total > block_mm else 1
        return [-total / 2 + i * total / n for i in range(n + 1)]
    xs, ys = cuts(width_mm), cuts(height_mm)
    half = overlap_mm / 2
    out = []
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            own = (xs[i], ys[j], xs[i + 1], ys[j + 1])
            frame = (max(own[0] - half, xs[0]), max(own[1] - half, ys[0]),
                     min(own[2] + half, xs[-1]), min(own[3] + half, ys[-1]))
            out.append((*frame, own))
    return out


def build_blocks(area, aero, places, out, block_mm, overlap_mm, graticule=False):
    """As `build`, for an area too large to place in one go (no keep-clear zone): the names are
    placed block by block, each holding the labels of the earlier ones fixed and placing only the
    features in its own part, so that no label is cut or doubled at a join. Everything is written
    in the projection of `area`."""
    from airmap.build.area import BlockArea
    to_ll = Transformer.from_crs(area.proj, "EPSG:4326", always_xy=True).transform
    all_vrps, all_leaders, rows = [], [], None
    labels_all, unnamed, held, missing = [], [], [], []
    plan = blocks_of(2 * area.half_w / M_PER_MM, 2 * area.half_h / M_PER_MM, block_mm, overlap_mm)
    for n, (x0, y0, x1, y1, own) in enumerate(plan):
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        sub = BlockArea(area.id, area.lat, area.lon, (x1 - x0) / 2 * M_PER_MM,
                        (y1 - y0) / 2 * M_PER_MM, area.title, cx * M_PER_MM, cy * M_PER_MM)

        def owns(pt, own=own, cx=cx, cy=cy):
            x, y = pt[0] + cx, pt[1] + cy
            return own[0] <= x < own[2] and own[1] <= y < own[3]
        fixed = [(b[0] - cx, b[1] - cy, b[2] - cx, b[3] - cy) for b in held
                 if b[2] > x0 - overlap_mm and b[0] < x1 + overlap_mm
                 and b[3] > y0 - overlap_mm and b[1] < y1 + overlap_mm]
        rows_ll = list(read(aero, "vrp", sub.bounds(4326, pad=10000)))
        placed = run.place_page(sub, sub.half_h, aero, places, [], rows_ll, extra_fixed=fixed,
                                graticule_figures=graticule, owns=owns)
        for lab in placed.labels:
            if lab.placed:
                held += [(b[0] + cx, b[1] + cy, b[2] + cx, b[3] + cy) for b in lab.chosen.parts]
        prefix = f"{n}:"
        colours = {prefix + k: v for k, v in placed.colours.items()}
        for lab in placed.labels:
            lab.id = prefix + lab.id
        part = collect(placed.labels, colours, (cx * M_PER_MM, cy * M_PER_MM))
        rows = part if rows is None else {k: rows[k] + part[k] for k in rows}
        all_vrps += placed.vrps
        all_leaders += placed.leaders
        labels_all += placed.labels
        unnamed += [(a, g) for a, g in placed.unnamed
                    if owns((g.centroid.x, g.centroid.y))]
        missing += [m for m in placed.missing if m not in missing]
    write(out, "vrp", "Point", 4326, all_vrps, VRP_SCHEMA)
    write(out, "vrp_leader", "Line", 4326, all_leaders, {"name": str})
    write_rows(rows, area.proj, out)
    write_json(str(out).replace("_edges.gpkg", "_labels.json"),
               {**report(labels_all), "blocks": len(plan),
                "map_mm": [2 * area.half_w / M_PER_MM, 2 * area.half_h / M_PER_MM]})
    write(out, "keep_clear", "Polygon", 4326, [], {})
    edges = Edges.__new__(Edges)
    edges.unnamed, edges.label_problems = unnamed, tier1_problems(labels_all) + missing
    edges.labels = labels_all
    return edges


def label_text(lab):
    """The text of a label as a warning names it: one line, with an airspace's name."""
    text = lab.text.replace("\n", " ").strip()
    if lab.kind in ("cas_edge", "cas_inner", "cas_stacked"):
        text = f"{lab.attrs.get('name', '')} {text}".strip()
    return text


def unplaced_problems(labels, ids):
    """Sheet warnings for the tier 1 labels the placer placed and QGIS did not draw: `ids` are the
    ids of the features QGIS left unplaced (labels/qgis_check.py)."""
    return [{"source": "sheet", "item": label_text(l) or l.id,
             "problem": "QGIS could not fit its label to the place chosen",
             "effect": f"'{label_text(l)}' NOT PRINTED on this sheet", "bbox": None}
            for l in labels if l.id in ids and l.tier == 1 and l.placed]


def feature_name(lab):
    """The name of the feature a label belongs to, when it has one: a site's or aerodrome's name,
    an obstacle's remark. "" otherwise (the warning then names the label's text)."""
    attrs = getattr(lab, "attrs", None) or {}
    if lab.kind in ("site", "site_name", "aerodrome"):
        return (attrs.get("name") or "").strip()
    if lab.kind == "obstacle":      # the file's remark; many obstacles have none, or the word "None"
        remark = (attrs.get("remark") or "").strip()
        return "" if remark.lower() == "none" else remark
    return ""


def _named_symbols(covers, limit=5):
    """"A", "A and B", "A, B and C"; over `limit` symbols, the first `limit` and "and k more symbols"."""
    if len(covers) > limit:
        return ", ".join(covers[:limit]) + f" and {len(covers) - limit} more symbols"
    return ", ".join(covers[:-1]) + (" and " if len(covers) > 1 else "") + covers[-1]


def tier1_problems(labels):
    """Sheet warnings (docs/LABELS.md step 8) for the tier 1 labels the placer could not keep clear
    of others or could not place. An airspace name not placed is reported by `unnamed`; one placed over another label is reported here."""
    airspace = ("cas_edge", "cas_inner", "cas_stacked")
    out = []
    for lab in labels:
        if lab.tier != 1:
            continue
        note = getattr(getattr(lab, "chosen", None), "note", "") or ""
        relaxed = any(n in note for n in ("over a symbol", "off the frame", "anywhere"))
        if lab.kind in airspace and not lab.overlap and not (lab.placed and relaxed):
            continue         # a name not placed is reported by `unnamed`, once for the airspace
        text = label_text(lab)
        if not lab.placed:
            problem, effect = "its label could not be placed", f"'{text}' NOT PRINTED on this sheet"
        elif lab.overlap:
            other = getattr(lab, "overlaps", None) or []
            problem = f"its label overlaps {', '.join(repr(o) for o in other[:3])}" if other \
                else "its label overlaps another"
            effect = "MAY BE HARD TO READ"
        elif relaxed:
            covers = getattr(lab.chosen, "covers", None) or []
            cut = getattr(lab.chosen, "off", "off the frame" in note or "anywhere" in note)
            if not cut and not covers:
                covers = ["a symbol"]          # "over a symbol" with nothing recorded
            said = []
            if cut:
                said.append(f"'{text}' cut by the frame: NOT PRINTED in full")
            if covers:
                said.append(f"printed over {_named_symbols(covers)}: "
                            f"{'that symbol' if len(covers) == 1 else 'those symbols'} MAY BE HIDDEN")
            problem, effect = "no free place for its label", "; ".join(said)
        else:
            continue
        name = feature_name(lab)
        if name and text:
            problem = f"{problem} ('{text}')"
        out.append({"source": "sheet", "item": name or text or lab.id, "problem": problem,
                    "effect": effect, "bbox": None})
    return out


class Edges:
    """What `build` placed: the airspace left without a name and the tier 1 problems."""

    def __init__(self, placed):
        self.unnamed = placed.unnamed
        self.labels = placed.labels
        self.label_problems = tier1_problems(placed.labels) + placed.missing
