"""Write what the placer chose as layers QGIS draws (docs/LABELS.md 5.1), and a report.

Layers are in the sheet's own projection (metres), so a label pinned at a point lands where the
placer put it, at any longitude.
"""
import json
from collections import Counter

from shapely.geometry import LineString, Point, box

from airmap.dimensions import M_PER_MM
from airmap.labels import formats
from airmap.build.gio import write

POINT = {"id": str, "kind": str, "style": str, "text": str, "tier": int, "color": str,
         "angle": float, "feature": str, "name": str, "cls": str, "limits": str, "stacked": bool}
LINE = {"id": str, "kind": str, "label": str, "name": str, "cls": str, "limits": str, "tier": int,
        "spacing": float}


def _name(lab, c):
    """The name to print: without its place word where the placer chose the short form."""
    if "short" in c.note:
        return lab.attrs.get("short_name", "")
    return lab.attrs.get("name", "")


def collect(labels, colour=None, shift=(0.0, 0.0)):
    """The rows of the layers label_point, label_leader, label_line, label_box and label_dropped
    for these labels, in metres of the page's projection moved by `shift` (a block's centre in
    the projection of the whole area)."""
    from shapely.affinity import scale, translate

    def _m(g):
        return translate(scale(g, M_PER_MM, M_PER_MM, origin=(0, 0)), *shift)
    colour = colour or {}
    pts, leaders, boxes, dropped, lines = [], [], [], [], []
    for lab in labels:
        if lab.kind == "vrp" and lab.placed:
            boxes.append(({"id": lab.id, "kind": lab.kind, "tier": lab.tier}, _m(box(*lab.chosen.box))))
            continue
        if not lab.placed:
            dropped.append(({"id": lab.id, "kind": lab.kind, "text": lab.text, "tier": lab.tier,
                             "reason": lab.dropped}, _m(Point(*lab.anchor))))
            continue
        c = lab.chosen
        if lab.kind in ("cas_edge", "sea") or (lab.kind.startswith("cas") and c.geom is not None):
            a = lab.attrs
            kind = "sea" if lab.kind == "sea" else "cas_edge"       # an inside name set along a strip draws as an edge name
            lines.append(({"id": lab.id, "kind": kind, "label": a.get("label", ""), "name": _name(lab, c),
                           "cls": a.get("cls", ""), "limits": a.get("limits", ""), "tier": lab.tier,
                           "spacing": a.get("spacing", 0.0)}, _m(c.geom)))
            boxes.extend(({"id": lab.id, "kind": kind, "tier": lab.tier}, _m(box(*p))) for p in c.parts)
            continue
        halo = formats.halo_mm(lab.style) if lab.style else 0.0
        # Pinned by the lower left of the text (alignment Left, Bottom); the box holds the halo as well
        if c.anchor is not None:      # turned: the candidate knows where the text's lower left is
            at = Point(*c.anchor)
        else:
            at = Point(c.box[0] + halo + lab.attrs.get("pad_x", 0.0), c.box[1] + halo + lab.attrs.get("pad_y", 0.0))
        pts.append(({"id": lab.id, "kind": lab.kind, "style": lab.style, "text": lab.text,
                     "tier": lab.tier, "color": colour.get(lab.id, ""), "angle": c.angle,
                     "feature": str(lab.attrs.get("name", "")), "name": _name(lab, c),
                     "cls": lab.attrs.get("cls", ""), "limits": lab.attrs.get("limits", ""),
                     "stacked": "stacked" in c.note}, _m(at)))
        boxes.append(({"id": lab.id, "kind": lab.kind, "tier": lab.tier}, _m(box(*c.box))))
        if c.leader:
            arrow = "outside" in c.note       # an airspace name beside its zone: the arrow points at the zone
            ends = [c.leader[2:], c.leader[:2]] if arrow else [c.leader[:2], c.leader[2:]]
            leaders.append(({"id": lab.id, "arrow": int(arrow), "cls": lab.attrs.get("cls", "")},
                            _m(LineString(ends))))
    return {"points": pts, "leaders": leaders, "lines": lines, "boxes": boxes, "dropped": dropped}


def write_rows(rows, srs, out):
    """Write what `collect` returned to the GeoPackage `out`, in the projection `srs`."""
    write(out, "label_point", "Point", srs, rows["points"], POINT)
    write(out, "label_leader", "Line", srs, rows["leaders"], {"id": str, "arrow": int, "cls": str})
    write(out, "label_line", "Line", srs, rows["lines"], LINE)
    write(out, "label_box", "Polygon", srs, rows["boxes"], {"id": str, "kind": str, "tier": int})
    write(out, "label_dropped", "Point", srs, rows["dropped"],
          {"id": str, "kind": str, "text": str, "tier": int, "reason": str})


def write_layers(page, labels, out, colour=None):
    """Write label_point, label_leader, label_box and label_dropped to the GeoPackage `out`.
    colour: {label id: "r,g,b"}. Returns the report as a dict."""
    write_rows(collect(labels, colour), page.area.proj, out)
    return report(labels)


def report(labels):
    by = {}
    for lab in labels:
        r = by.setdefault(lab.kind, {"placed": 0, "dropped": 0, "overlap": 0, "dropped_text": []})
        if lab.placed:
            r["placed"] += 1
            r["overlap"] += lab.overlap
        else:
            r["dropped"] += 1
            r["dropped_text"].append(lab.text.replace("\n", " "))
    tier1 = [l for l in labels if l.tier == 1]
    return {"kinds": by, "tier1_overlaps": sum(l.overlap for l in tier1),
            "tier1_dropped": [l.text.replace("\n", " ") for l in tier1 if not l.placed]}


def write_json(path, rep):
    with open(path, "w") as f:
        json.dump(rep, f, indent=1, ensure_ascii=False)
