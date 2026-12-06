"""Labels of each kind, made from the layers of a page (docs/LABELS.md 4.2, 4.3, 6)."""
from shapely.geometry import LineString, box as sbox

from airmap.aero import vrp_place
from airmap.dimensions import VRP_MARKER_MM, VRP_PAD_MM, VRP_TAG_MM
from airmap.labels import candidates as C, measure
from airmap.labels.model import Candidate, Label, MUST
from airmap.labels.page import flat
from airmap.settings import get

PAD_X, PAD_Y = VRP_PAD_MM


def vrp_labels(page, rows):
    """One label for each VRP whose marker is on the page. rows: [(attrs, point in mm)] with
    the attributes of the aero build's `vrp` layer. Candidates are those of vrp_place, whose
    shape this keeps: a box centred `dx` east of the marker, its top edge `top` below it."""
    dist, step = get("labels.distance_cost"), get("labels.order_cost")
    out = []
    for i, (a, p) in enumerate(rows):
        if not page.on_page(p.x, p.y):
            continue
        text = "VRP" if a.get("named") else vrp_place.wrap(a["name"])
        tw, th = measure.size_mm("vrp", text)
        w, h = tw + 2 * PAD_X, th + 2 * PAD_Y
        cands = []
        for n, (dx, top, extra) in enumerate(vrp_place.candidates(w, h)):
            b = (p.x + dx - w / 2, p.y - top - h, p.x + dx + w / 2, p.y - top + VRP_TAG_MM)
            cands.append(Candidate(b, dist * extra + step * n, None, f"{dx:.3f},{top:.3f}"))
        out.append(Label(f"vrp{i}", "vrp", text, MUST, (p.x, p.y), cands, style="vrp",
                         attrs={**a, "w": w, "h": h}))
    return out


def vrp_rows(label):
    """The `vrp` layer's attributes for a placed VRP, and the leader line (page mm) or None."""
    a, c = label.attrs, label.chosen
    dx, top = (float(v) for v in c.note.split()[0].split(","))
    out = {"name": a["name"], "aerodrome": a.get("aerodrome") or "", "named": bool(a.get("named")),
           "label": label.text, "dx": round(dx, 2), "top": round(top, 2),
           "w": round(a["w"], 2), "h": round(a["h"], 2)}
    x, y = label.anchor
    b = sbox(x + dx - a["w"] / 2, y - top - a["h"], x + dx + a["w"] / 2, y - top)
    from shapely.geometry import Point
    from shapely.ops import nearest_points
    gap = Point(x, y).distance(b) - VRP_MARKER_MM / 2
    if gap < get("labels.leader_min_mm"):
        return out, None
    end = nearest_points(b.exterior, Point(x, y))[0]
    line = LineString([(x, y), (end.x, end.y)])
    return out, LineString([line.interpolate(VRP_MARKER_MM / 2), end])


def _plain_name(name):
    import re
    return re.sub(r",.*$", "", name or "")


def place_labels(page, rows):
    """Towns, cities and villages: rows [(attrs name, rank; Point in mm)]. A city or town is
    tier 2 and may move 6 mm; a village is tier 3 and may move 3 mm. A name keeps nearer its
    own place than any other (docs/LABELS.md 4.3)."""
    from shapely.geometry import box as bx
    pts = [(a, p) for a, p in rows if a["rank"] in (1, 2, 3) and a.get("name")]
    out = []
    for i, (a, p) in enumerate(pts):
        key = {1: "city", 2: "town", 3: "village"}[a["rank"]]
        w, h = measure.size_mm(key, a["name"])
        reach = get("labels.reach.town") if a["rank"] <= 2 else get("labels.reach.village")
        near = [q for j, (b, q) in enumerate(pts) if j != i and abs(q.x - p.x) < reach + 40
                and abs(q.y - p.y) < reach + 40]
        cands = []
        for c in C.ring((p.x, p.y), (w, h), reach):
            r = bx(*c.box)
            if any(r.distance(q) < r.distance(p) for q in near):
                continue
            cands.append(c)
        out.append(Label(f"p{i}", key, a["name"], 2 if a["rank"] <= 2 else 3, (p.x, p.y), cands,
                         style=key, attrs={"name": a["name"], "rank": a["rank"]}))
    return out


AERODROME_COLOURS = {"military": "government", "disused": "disused"}


def aerodrome_labels(page, rows):
    """Every aerodrome whose point is on the page is named (tier 1), disused ones too."""
    import textwrap
    wrap = get("air.aerodrome.wrap_chars")
    gap = get("air.aerodrome.label_gap_mm")
    out = []
    for i, (a, p) in enumerate(rows):
        if not page.on_page(p.x, p.y):
            continue
        nm = _plain_name(a["name"]).upper()
        disused = a["category"] == "disused"
        if disused:
            text = nm
        else:
            text = "\n".join(textwrap.wrap(nm, wrap, break_long_words=False, break_on_hyphens=False)
                             or [nm])
            if a.get("icao"):
                text += "\n" + a["icao"]
            if a.get("elevation_ft") not in (None, ""):
                text += f"\n{a['elevation_ft']}"
        key = "disused" if disused else "aerodrome"
        size = measure.size_mm(key, text)
        order = ["E", "W", "N", "S", "NE", "SE", "NW", "SW"]
        cands = C.around_symbol((p.x, p.y), (1.6, 1.6), size, order, gap=max(gap, 0.5),
                                extras=tuple(float(e) for e in range(int(get("labels.reach.symbol")) + 1)))
        out.append(Label(f"a{i}", "aerodrome", text, MUST, (p.x, p.y), cands, style=key,
                         attrs={"name": a["name"], "category": a["category"]}))
    return out
