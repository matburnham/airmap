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


# ---- airspace names (docs/LABELS.md 4.3, 6e)

CAS_BG = "#3c46a0"            # the class box's colour is set when drawing; any colour measures the same
EDGE_EVERY_MM = None          # set from settings in edge_labels
BEND_DEG = 20.0               # most a stretch may turn within one character
INNER_MIN_MM2 = 600.0          # airspace stacked on a control zone is named inside it from this size
FLOOR_MM2 = 150.0             # airspace showing this much of the page must be named (SAFETY_FIXES 8)
SMALL_MM2 = 60.0              # smaller regions are named inside only if there is room


def cas_html(name, cls, limits, stacked=False):
    """The text of an airspace name as the renderer builds it (aero_style.cas_label_expr)."""
    box = f'<span style="background-color:{CAS_BG};color:#ffffff">&nbsp;{cls}&nbsp;</span>'
    return f"{name}<br>{box} {limits}" if stacked else f"{name} {box} {limits}"


def _bend_ok(line, step=1.5):
    n = max(2, int(line.length / step))
    pts = [line.interpolate(line.length * i / n) for i in range(n + 1)]
    import math
    head = [math.atan2(b.y - a.y, b.x - a.x) for a, b in zip(pts, pts[1:])]
    for a, b in zip(head, head[1:]):
        d = abs((b - a + math.pi) % (2 * math.pi) - math.pi)
        if math.degrees(d) > BEND_DEG:
            return False
    return True


def _chain(line, h, step=2.5):
    """Boxes that cover text of height h set along line."""
    n = max(1, int(line.length / step))
    pts = [line.interpolate(line.length * i / n) for i in range(n + 1)]
    r = h / 2
    return [(min(a.x, b.x) - r, min(a.y, b.y) - r, max(a.x, b.x) + r, max(a.y, b.y) + r)
            for a, b in zip(pts, pts[1:])]


def edge_labels(page, rows, every_mm):
    """Airspace names along edges. rows: [(attrs label, name, cls, limits; LineString in mm)],
    each line already directed for reading (aero/bands.py). A line is cut where it leaves the
    page, and each part carries a name about every `every_mm`, a stretch as long as the text
    (plus 4%). The first name of the longest part of each airspace is tier 1, the repeats tier 2."""
    from shapely.ops import substring
    inside = page.frame.buffer(-get("labels.frame_clear_mm"), join_style=2)
    out, longest = [], {}
    work = []
    for i, (a, line) in enumerate(rows):
        for part in flat(line.intersection(inside)):
            if part.geom_type != "LineString" or part.length < 8:
                continue
            html = cas_html(a["name"], a["cls"], a["limits"])
            w, h = measure.html_mm("cas", html)
            L = w * 1.04
            if part.length < L:
                continue
            work.append((i, a, part, L, h))
            k = (a["name"], a["label"])
            if part.length > longest.get(k, (0,))[0]:
                longest[k] = (part.length, len(work) - 1)
    for n, (i, a, part, L, h) in enumerate(work):
        k = (a["name"], a["label"])
        count = max(1, int((part.length - L) / every_mm) + 1)
        for j in range(count):
            lo, hi = part.length * j / count, part.length * (j + 1) / count
            mid = (lo + hi) / 2
            s0, s1 = max(L / 2, lo + L / 2), min(part.length - L / 2, hi - L / 2)
            if s1 < s0:
                s0 = s1 = min(max(mid, L / 2), part.length - L / 2)
            cands, s = [], s0
            while s <= s1 + 1e-9:
                st = substring(part, s - L / 2, s + L / 2)
                if st.length > 0 and _bend_ok(st):
                    cands.append(Candidate(tuple(st.bounds), 0.02 * abs(s - mid), None,
                                           "", _chain(st, h), st))
                s += 4.0
            first = j == 0 and longest[k][1] == n
            out.append(Label(f"e{i}_{n}_{j}", "cas_edge", a["label"], 1 if first else 2,
                             (part.interpolate(mid).x, part.interpolate(mid).y), cands,
                             style="cas", attrs={**a, "stacked": False}, weights=None))
    return out


def area_label(page, ident, a, seen, tier, kind, step=3.0, stack_cost=4.0):
    """An airspace name inside the part `seen` of an airspace (mm): on one line, or else on two."""
    from shapely.geometry import box as sbox
    cands = []
    for stacked in (False, True):
        w, h = measure.html_mm("cas", cas_html(a["name"], a["cls"], a["limits"], stacked))
        for poly in sorted(flat(seen), key=lambda p: -p.area):
            if poly.geom_type != "Polygon":
                continue
            st = max(step, (poly.area / 400) ** 0.5)
            for c in C.inside(poly, (w, h), st):
                c.cost += stack_cost if stacked else 0.0
                c.note = "stacked" if stacked else ""
                cands.append(c)
    here = seen.representative_point()
    return Label(ident, kind, a["label"], tier, (here.x, here.y), cands, style="cas",
                 attrs={**a, "stacked": False})


def prd_text(a):
    """The name of a danger, restricted or prohibited area, a TMZ or an RMZ, as the renderer
    builds it (aero_style 'airspace' layer): D123/2.0, R101/OCNL/..., TMZ."""
    layer = a["layer"]
    if layer in ("tmz", "rmz"):
        return layer.upper()
    if layer == "unclassified":
        return a.get("label") or ""
    up = str(a["upper"])
    if a.get("ocnl"):
        pre = f"{int(float(a['upper_normal'])) / 1000.0:.1f} OCNL/"
    else:
        pre = ""
    if up.startswith("FL") or up in ("UNL", "?"):
        top = up
    else:
        top = f"{a['upper_ft'] / 1000.0:.1f}" + (" AGL" if up.endswith("AGL") else "")
    return f"{a['ident']}/{pre}{top}"


def zone_labels(page, rows, matz_rows):
    """Names inside danger, restricted and prohibited areas, TMZs, RMZs (tier 1) and MATZs: inside
    the part of the area on the page where it fits, otherwise close beside it."""
    inside = page.frame.buffer(-get("labels.frame_clear_mm"), join_style=2)
    out = []
    items = []
    for a, g in rows:
        if a["layer"] in ("danger", "restricted", "prohibited", "tmz", "rmz", "unclassified"):
            style = "prd"
            items.append((a, g, prd_text(a), style, a["layer"]))
    for a, g in matz_rows:
        if a.get("part") == "core":
            items.append((a, g, "MATZ", "matz", "matz"))
    for i, (a, g, text, style, layer) in enumerate(items):
        if not text:
            continue
        seen = g.intersection(inside)
        if seen.is_empty:
            continue
        w, h = measure.size_mm(style, text)
        cands = []
        for poly in sorted(flat(seen), key=lambda p: -p.area):
            if poly.geom_type == "Polygon":
                cands += C.inside(poly, (w, h), max(1.5, (poly.area / 300) ** 0.5))
            if len(cands) > 300:
                break
        here = seen.representative_point()
        if not cands:         # too small to hold it: close beside
            cands = C.ring((here.x, here.y), (w, h), get("labels.reach.town"), step=1.5)
        out.append(Label(f"z{i}", "zone", text, MUST, (here.x, here.y), cands, style=style,
                         attrs={"name": a.get("name", ""), "layer": layer}))
    return out
