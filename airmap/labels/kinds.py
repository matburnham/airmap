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
        if not page.reaches(p.x, p.y, VRP_MARKER_MM / 2):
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
        if not page.reaches(p.x, p.y, 1.6):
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
SEA_ALLOWANCE = 1.15          # curved text of a large water is drawn longer than it measures
FLOOR_MM2 = 150.0             # airspace showing this much of the page must be named (SAFETY_FIXES 8)
SMALL_MM2 = 60.0              # smaller regions are named inside only if there is room


def cas_html(name, cls, limits, stacked=False):
    """The text of an airspace name as the renderer builds it (aero_style.cas_label_expr)."""
    box = f'<span style="background-color:{CAS_BG};color:#ffffff">&nbsp;{cls}&nbsp;</span>'
    return f"{name}<br>{box} {limits}" if stacked else f"{name} {box} {limits}"


def _turns(line):
    """[(distance along the line, signed turn in degrees)] at each vertex of a line."""
    import math
    c = list(line.coords)
    out, dist = [], 0.0
    for p, q, r in zip(c, c[1:], c[2:]):
        dist += math.hypot(q[0] - p[0], q[1] - p[1])
        h1 = math.atan2(q[1] - p[1], q[0] - p[0])
        h2 = math.atan2(r[1] - q[1], r[0] - q[0])
        out.append((dist, math.degrees((h2 - h1 + math.pi) % (2 * math.pi) - math.pi)))
    return out


def _bend_ok(line, step=1.5, limit=None):
    """True when text can be set along the line: no more than `limit` degrees of turn between
    points `step` mm apart, and none at a vertex or within a character's width of one. QGIS
    draws nothing for a curved name it cannot fit, and a sharp kink shorter than the sampling
    step (a spur at the start of a stretch) is missed by sampling alone."""
    n = max(2, int(line.length / step))
    pts = [line.interpolate(line.length * i / n) for i in range(n + 1)]
    import math
    head = [math.atan2(b.y - a.y, b.x - a.x) for a, b in zip(pts, pts[1:])]
    for a, b in zip(head, head[1:]):
        d = abs((b - a + math.pi) % (2 * math.pi) - math.pi)
        if math.degrees(d) > (limit or BEND_DEG):
            return False
    turns = _turns(line)
    for d0, t0 in turns:
        if abs(t0) > (limit or BEND_DEG):
            return False
        if abs(sum(t for d, t in turns if abs(d - d0) <= step / 2)) > (limit or BEND_DEG):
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
    (plus 4%). The first name of the longest part of each airspace is tier 1, the repeats tier 2.
    Where the full name does not fit, the type alone is the position; where it has no free place,
    the type alone is held back in `Label.extra` for the caller to add (the CAA chart drops the
    place word where space is tight; `short_name`)."""
    from shapely.ops import substring
    inside = page.frame.buffer(-get("labels.frame_clear_mm"), join_style=2)
    out, longest = [], {}
    work = []
    for i, (a, line) in enumerate(rows):
        short = short_name(a["name"])
        for part in flat(line.intersection(inside)):
            if part.geom_type != "LineString" or part.length < 8:
                continue
            variants = []                      # (name, tag, stretch length, text height), the full name first
            for name, tag in ((a["name"], ""), (short, "short")):
                if not name:
                    continue
                w, h = measure.html_mm("cas", cas_html(name, a["cls"], a["limits"]))
                if part.length >= w * 1.04:
                    variants.append((name, tag, w * 1.04, h))
            if not variants:
                continue
            work.append((i, a, part, variants))
            k = (a["name"], a["label"])
            if part.length > longest.get(k, (0,))[0]:
                longest[k] = (part.length, len(work) - 1)
    for n, (i, a, part, variants) in enumerate(work):
        k = (a["name"], a["label"])
        if longest[k][1] != n and part.length < every_mm:
            continue      # one name for the airspace: another side of it only repeats it if it is long
        count = max(1, int(part.length / every_mm))      # one name on a short outline (organiser)
        for j in range(count):
            lo, hi = part.length * j / count, part.length * (j + 1) / count
            mid = (lo + hi) / 2
            cands, held = [], []
            for name, tag, L, h in variants:
                s0, s1 = max(L / 2, lo + L / 2), min(part.length - L / 2, hi - L / 2)
                if s1 < s0:
                    s0 = s1 = min(max(mid, L / 2), part.length - L / 2)
                s = s0
                while s <= s1 + 1e-9:
                    st = substring(part, s - L / 2, s + L / 2)
                    if st.length > 0 and _bend_ok(st):
                        (held if tag and any(not t for _, t, _, _ in variants) else cands).append(
                            Candidate(tuple(st.bounds), 0.02 * abs(s - mid) + (SHORT_COST if tag else 0.0),
                                      None, tag, _chain(st, h), st))
                    s += 4.0
            first = j == 0 and longest[k][1] == n
            out.append(Label(f"e{i}_{n}_{j}", "cas_edge", a["label"], 1 if first else 2,
                             (part.interpolate(mid).x, part.interpolate(mid).y), cands,
                             style="cas", attrs={**a, "stacked": False, "short_name": short_name(a["name"])},
                             weights=None, extra=held))
    return out


TURN_STEP_DEG = 5             # angles tried for a name in a strip too thin to hold it flat
TURN_COST = 0.1               # per step away from flat
TURN_BASE = 3.0               # a turned name costs more than any that fits flat
TURN_MAX = 150                # most turned positions kept for a label


def turned(poly, size, note, extra_cost=0.0, step=1.5):
    """Positions for text of size (w, h) (mm, halo included) turned to read upwards or left to
    right at an angle, wholly inside `poly`: for a thin strip of airspace, which the CAA chart
    names. Each carries the angle QGIS turns the label (clockwise), where it pins it, and the boxes
    along the text for clashes."""
    import math
    from shapely.affinity import rotate
    from shapely.geometry import LineString
    from shapely.prepared import prep
    from airmap.labels import formats
    w, h = size
    halo = formats.halo_mm("cas")
    pp = prep(poly)
    cen = poly.representative_point()
    x0, y0, x1, y1 = poly.bounds
    out = []
    for phi in range(-75, 91, TURN_STEP_DEG):          # anticlockwise, reading left to right or upwards
        if phi == 0:
            continue
        r = math.radians(phi)
        u, v = (math.cos(r), math.sin(r)), (-math.sin(r), math.cos(r))
        x = x0
        while x <= x1:
            y = y0
            while y <= y1:
                rect = rotate(sbox(x - w / 2, y - h / 2, x + w / 2, y + h / 2), phi, origin=(x, y))
                if pp.contains(rect):
                    axis = LineString([(x - u[0] * w / 2, y - u[1] * w / 2), (x + u[0] * w / 2, y + u[1] * w / 2)])
                    ax, ay = (x - u[0] * (w / 2 - halo) - v[0] * (h / 2 - halo),
                              y - u[1] * (w / 2 - halo) - v[1] * (h / 2 - halo))
                    cost = (TURN_BASE + extra_cost + TURN_COST * abs(phi) / 15
                            + 0.05 * math.hypot(x - cen.x, y - cen.y))
                    out.append(Candidate(tuple(rect.bounds), cost, None, note, _chain(axis, h),
                                         None, (360 - phi) % 360, (ax, ay)))
                y += step
            x += step
    out.sort(key=lambda c: c.cost)
    return out[:TURN_MAX]


OUTSIDE_REACH_MM = 6.0        # a name outside its airspace stays this near to it
OUTSIDE_COST = 2000.0         # beside the zone: only where not even the short name fits inside
OUTSIDE_KEEP = 150
OUTSIDE_FLAT_COST = 3.0       # beside a zone, two lines are preferred to one (organiser)
OUTSIDE_GAP_MM = 2.5          # the name stands at least this far from the zone, so the arrow shows
OUTSIDE_TIP_MM = 2.0          # and the arrow ends this far inside it
OUTSIDE_DISTANCE_COST = 3.0   # per mm from the zone: the nearest free place wins


def outside(poly, size, note="", extra_cost=0.0, step=5.0):
    """Positions for text of size (w, h) beside the airspace `poly`, not over it, each with a
    leader (feature point, box point) that ends just inside the edge: the chart moves the name out of a
    zone too small to hold it and points to the zone with an arrow."""
    from shapely.geometry import Point
    from shapely.prepared import prep
    w, h = size
    pp = prep(poly)
    core = next((c for c in (poly.buffer(-d, join_style=2) for d in (OUTSIDE_TIP_MM, OUTSIDE_TIP_MM / 2))
                 if not c.is_empty and c.geom_type == "Polygon"), poly)
    cen = poly.representative_point()
    ring = poly.exterior
    n = max(1, int(ring.length / step))
    seen, out = set(), []
    for i in range(n):
        q = ring.interpolate(ring.length * i / n)
        tip = core.exterior.interpolate(core.exterior.project(q)) if core.geom_type == "Polygon" else q
        for c in C.ring((q.x, q.y), (w, h), OUTSIDE_REACH_MM, step=1.5):
            b = sbox(*c.box)
            if pp.intersects(b) or poly.distance(b) < OUTSIDE_GAP_MM:
                continue
            key = tuple(round(v) for v in c.box)
            if key in seen:
                continue
            seen.add(key)
            near = Point(min(max(tip.x, c.box[0]), c.box[2]), min(max(tip.y, c.box[1]), c.box[3]))
            c.cost = (OUTSIDE_COST + extra_cost + OUTSIDE_DISTANCE_COST * b.distance(Point(q.x, q.y))
                      + 0.02 * cen.distance(tip))
            c.leader = (tip.x, tip.y, near.x, near.y)
            c.note = f"outside {note}".strip()
            out.append(c)
    out.sort(key=lambda c: c.cost)
    return out[:OUTSIDE_KEEP]


def _area_candidates(a, seen, step, stack_cost):
    """Positions for the name of airspace `a` inside `seen`: flat on one line or two; failing
    that turned to fit a thin strip."""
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
    if not cands:
        for stacked in (False, True):
            size = measure.html_mm("cas", cas_html(a["name"], a["cls"], a["limits"], stacked))
            for poly in sorted(flat(seen), key=lambda p: -p.area):
                if poly.geom_type == "Polygon":
                    cands += turned(poly, size, "stacked" if stacked else "", stack_cost if stacked else 0.0)
        cands.sort(key=lambda c: c.cost)
    return cands


SHORT_COST = 1000.0           # the name without its place word: only where the full name has no free place inside
SHORT_OUTSIDE_COST = 100.0


def short_name(name):
    """The name as the CAA chart prints it where space is tight: the type without the place
    ('FARNBOROUGH CTA' -> 'CTA'). A one-word name (LTMA) has none."""
    words = name.split()
    return words[-1] if len(words) > 1 else ""


def area_label(page, ident, a, seen, tier, kind, step=3.0, stack_cost=4.0):
    """An airspace name inside the part `seen` of an airspace (mm): on one line, or else on two,
    or else, in a thin strip, turned to fit it. Where even that does not fit (a sliver that tapers
    to a point) only the class and limits are printed, without the name: the limits are what a
    pilot needs, and the neighbouring sectors carry the name. Beside the zone, with an arrow to
    it, is also tried (the chart's way with a zone too small for its name); it is chosen when no
    position inside is free."""
    cands = _area_candidates(a, seen, step, stack_cost)
    short = short_name(a["name"])
    if short:        # where space is tight the chart drops the place word
        for c in _area_candidates({**a, "name": short}, seen, step, stack_cost):
            c.cost += SHORT_COST
            c.note = f"{c.note} short".strip()
            cands.append(c)
    for poly in sorted(flat(seen), key=lambda p: -p.area)[:1 if kind == "cas_inner" else 0]:
        if poly.geom_type == "Polygon":
            for name, tag, extra in ((a["name"], "", 0.0), (short, "short", SHORT_OUTSIDE_COST)):
                if not name:
                    continue
                for stacked in (False, True):          # on two lines it stands nearer
                    size = measure.html_mm("cas", cas_html(name, a["cls"], a["limits"], stacked))
                    note = " ".join(w for w in ("stacked" if stacked else "", tag) if w)
                    cands += outside(poly, size, note, extra + (0.0 if stacked else OUTSIDE_FLAT_COST))
    cands.sort(key=lambda c: c.cost)
    if not cands:
        a = {**a, "name": ""}
        cands = _area_candidates(a, seen, step, stack_cost)
    here = seen.representative_point()
    return Label(ident, kind, a["label"], tier, (here.x, here.y), cands, style="cas",
                 attrs={**a, "stacked": False, "short_name": short})


def prd_text(a):
    """The name of a danger, restricted or prohibited area, a TMZ or an RMZ, as the renderer
    builds it (aero_style 'airspace' layer): D123/2.0, R101/OCNL/..., TMZ."""
    layer = a["layer"]
    if layer in ("tmz", "rmz"):
        return layer.upper()
    if layer == "unclassified":
        return a.get("label") or ""
    up = str(a["upper"])
    if a.get("upper_ft") is None and not up.startswith("FL") and up not in ("UNL", "?"):
        up = "?"                     # no usable top: never stop the placer for one bad row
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


# ---- sites, obstacles, landmarks (docs/LABELS.md 6d)

def _ring_positions(anchor, R, size, step_deg=22.5, near=0.0):
    """Boxes centred on a circle of radius R round `anchor`, the bottom of the ring first and
    then either side of it (the glider and hang-glider figures stand on the bottom of their ring)."""
    import math
    w, h = size
    ax, ay = anchor
    out, n = [], 0
    for k in range(int(180 / step_deg) + 1):
        for sign in ((1,) if k in (0, int(180 / step_deg)) else (1, -1)):
            th = math.radians(sign * k * step_deg)
            cx, cy = ax + R * math.sin(th), ay - R * math.cos(th)
            out.append(Candidate((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2),
                                 get("labels.order_cost") * n + 0.05 * k))
            n += 1
    return out


RING_KINDS = ("glider", "hang_glider", "unknown")   # sites drawn with a 1 NM ring


def site_labels(page, rows):
    """Winch figures, hang-glider heights and names of glider sites, T/U marks. rows: [(attrs of
    the aero `site` layer; Point in mm)]. A figure (and G at an aerodrome, a hang-glider height, a
    T or U) is tier 1; a glider site's name is tier 2 and may go round the ring."""
    import re
    from airmap.dimensions import SITE_RING_MM
    R = SITE_RING_MM / 2
    out = []
    for i, (a, p) in enumerate(rows):
        if not page.reaches(p.x, p.y, R if a["kind"] in RING_KINDS else 1.6):
            continue
        kind, win = a["kind"], (a.get("winch_label") or "").strip()
        anchor = (p.x, p.y)
        figure, name = None, None
        if kind == "glider" and a.get("at_aerodrome"):
            figure = "G" + win
        elif kind == "glider":
            name = re.sub(r"( GLIDER SITE|,).*$", "", (a.get("name") or "").upper()).strip()
            figure = win or None
        elif kind == "unknown":
            name = re.sub(r",.*$", "", (a.get("name") or "").upper()).strip()
            if name and win:
                name += "\n" + win       # its cable altitude, as the QGIS rule printed it
        elif kind == "hang_glider":
            figure = (f"{a['elevation_ft']}\n" if a.get("elevation_ft") not in (None, "") else "") + win
        elif kind == "aerodrome_mark":
            figure = ("T" if a.get("training") else "") + (" " if a.get("training") and a.get("unusual") else "") \
                + ("U" if a.get("unusual") else "")
        elif win:
            figure = win                # a winch marker on a microlight or parachute site
        if figure:
            w, h = measure.size_mm("site", figure)
            if kind not in RING_KINDS:
                cands = C.around_symbol(anchor, (1.6, 1.6), (w, h), ["E", "W", "N", "S", "NE", "SE", "NW", "SW"],
                                        gap=0.5, extras=(0.0, 1.0, 2.0, 3.0))
            else:
                cands = _ring_positions(anchor, R, (w, h))
            out.append(Label(f"g{i}", "site", figure, MUST, anchor, cands, style="site",
                             attrs={"name": a.get("name"), "kind": kind}))
        if name:
            w, h = measure.size_mm("site", name)
            cands = C.around_symbol(anchor, (R, R), (w, h), ["S", "N", "E", "W", "SE", "SW", "NE", "NW"],
                                    gap=0.2, extras=(0.0, 1.0, 2.0, 4.0))
            # inside the ring is clear ground too
            cands += [Candidate((p.x - w / 2, p.y - h / 2, p.x + w / 2, p.y + h / 2), 1.0)]
            tier = 1 if kind == "unknown" else 2
            out.append(Label(f"gn{i}", "site_name", name, tier, anchor, cands, style="site",
                             attrs={"name": a.get("name"), "kind": kind}))
    return out


def obstacle_labels(page, rows):
    """The figures of each obstacle on the page, as 'AMSL\\n(AGL)' (tier 1), above the symbol if there
    is room, then slightly to either side, beside it, and below."""
    from airmap.dimensions import FIGURES_GAP_MM, OBSTACLE_MM
    out = []
    for i, (a, p) in enumerate(rows):
        if a.get("elev_ft") is None or a.get("agl_ft") is None \
                or not page.reaches(p.x, p.y, 2 * OBSTACLE_MM.get(a["cls"], 2.0)):
            continue
        if a.get("farm", 0) and not a.get("farm_top"):
            continue                    # only the highest turbine of a wind farm carries figures
        text = f"{a['elev_ft']}\n({a['agl_ft']})"
        w, h = measure.size_mm("obstacle", text)
        sw = OBSTACLE_MM.get(a["cls"], 2.0)
        # The symbol stands on the point and is as high as it is wide times two (vrp_place.obstacle_footprint).
        top, gap = p.y + 2 * sw, FIGURES_GAP_MM
        cx = p.x
        spec = [(cx - w / 2, top + gap), (cx - w / 2 + sw, top + gap), (cx - w / 2 - sw, top + gap),
                (cx + sw / 2, top + gap), (cx - sw / 2 - w, top + gap),
                (cx + sw / 2 + gap, p.y + sw - h / 2), (cx - sw / 2 - gap - w, p.y + sw - h / 2),
                (cx - w / 2, p.y - gap - h)]
        cands = []
        for n, (x0, y0) in enumerate(spec):
            cands.append(Candidate((x0, y0, x0 + w, y0 + h), get("labels.order_cost") * n))
        cands += C.around_symbol((p.x, p.y + sw), (sw / 2, sw), (w, h),
                                 ["N", "NE", "NW", "E", "W", "SE", "SW", "S"], gap=gap,
                                 extras=(1.0, 2.0, 4.0))
        out.append(Label(f"o{i}", "obstacle", text, MUST, (p.x, p.y), cands, style="obstacle",
                         attrs={"name": f"{a['cls']}", "cls": a["cls"],
                                "remark": (a.get("remark") or "").strip()}))
    return out


LANDMARK_WORDS = {"racecourse": "Racecourse", "hill_figure": "Hill fig", "hill_fort": "Fort",
                  "power_station": "Power\nStation", "mineshaft": "Mine", "aerodrome": "AD"}


def landmark_labels(page, rows):
    """The words by landmark symbols (Power Station, Racecourse, ...): tier 2."""
    from airmap.dimensions import LANDMARK_MM
    out = []
    for i, (a, p) in enumerate(rows):
        text = LANDMARK_WORDS.get(a["cls"])
        if text is None or not page.on_page(p.x, p.y):
            continue
        w, h = measure.size_mm("landmark", text)
        half = LANDMARK_MM / 2
        cands = C.around_symbol((p.x, p.y), (half, half), (w, h),
                                ["E", "W", "N", "S", "NE", "SE", "NW", "SW"], gap=0.4,
                                extras=(0.0, 1.0, 2.0, 3.0))
        out.append(Label(f"m{i}", "landmark", text, 2, (p.x, p.y), cands, style="landmark",
                         attrs={"name": a["cls"], "cls": a["cls"]}))
    return out


# ---- waters and spot heights (docs/LABELS.md 6b, 6f)

def water_labels(page, scene, rows):
    """Names of bays, estuaries (tier 2) and lakes (tier 3). rows: [(attrs name, kind; Point mm)],
    where the water is. A name goes at most `labels.reach.water` from it, over the water (a bay name
    may have at most the largest share of the tried dry shares on land and its line from the point
    may cross at most `max_overland_m` of land), nearer its own water than any other's."""
    from shapely.geometry import box as bx
    from airmap.build.candidates import wrap_name
    from airmap.dimensions import M_PER_MM
    dry_max = max(get("rules.bay_names.dry_share_tried"))
    over_mm = get("rules.bay_names.max_overland_m") / M_PER_MM
    w_cost = {**scene.weights(), "land": get("labels.weights.land")}
    out = []
    pts = [(a, p) for a, p in rows if page.read_box.contains(p)]
    for i, (a, p) in enumerate(pts):
        text = wrap_name(a["name"])
        w, h = measure.size_mm("water", text)
        cands = []
        for c in C.ring((p.x, p.y), (w, h), get("labels.reach.water"), step=0.8, gap=0.0):
            r = bx(*c.box)
            cx, cy = (c.box[0] + c.box[2]) / 2, (c.box[1] + c.box[3]) / 2
            if any(r.distance(q) < r.distance(p) for j, (_, q) in enumerate(pts) if j != i
                   and abs(q.x - p.x) < 60 and abs(q.y - p.y) < 60):
                continue
            if a["kind"] == "bay":
                if scene.map.area("land", [c.box])[0] > dry_max * w * h:
                    continue
                if scene.map.length_on("land", (p.x, p.y), (cx, cy)) > over_mm:
                    continue
            cands.append(c)
        out.append(Label(f"w{i}", "water", text, 2 if a["kind"] == "bay" else 3, (p.x, p.y), cands,
                         style="water", attrs={"name": a["name"]}, weights=w_cost))
    return out


def _letters(line, text, cw, h):
    """A box for each letter of `text` spread evenly along `line` (spaced capitals leave gaps that
    other labels may use)."""
    n = len(text)
    out = []
    for x, y in (line.coords[0], line.coords[-1]):      # the ends too: all of the stretch is on the page
        out.append((x - 1.0, y - 1.0, x + 1.0, y + 1.0))
    for i, ch in enumerate(text):
        if ch == " ":
            continue
        p = line.interpolate(line.length * (i + 0.5) / n)
        r = max(cw, h) / 2
        out.append((p.x - r, p.y - r, p.x + r, p.y + r))
    return out


def sea_labels(page, rows):
    """Names of large waters (THE SOLENT), lettered along the water's own line with the spacing the
    ground build chose to fill 85% of it: the stretch, as long as that, may slide along the line."""
    from shapely.ops import substring
    out = []
    for i, (a, line) in enumerate(rows):
        if line.geom_type != "LineString" or line.length < 10:
            continue
        # as long as the lettering is, measured with its spacing, plus 4%
        L = measure.sea_width_mm(a["name"], a["spacing"]) * SEA_ALLOWANCE
        if L > line.length:
            continue
        w, h = measure.size_mm("sea", a["name"].upper())
        cw = measure.size_mm("sea", "W")[0]
        cands, t = [], 0.0
        mid = (line.length - L) / 2
        while t <= line.length - L + 1e-9:
            st = substring(line, t, t + L)
            # QGIS drops curved text whose letters turn more than 25 degrees from one to the next
            bad = 0.0 if _bend_ok(st, max(1.5, L / max(1, len(a["name"]))), 25.0) else 50.0
            cands.append(Candidate(tuple(st.bounds), 0.02 * abs(t - mid) + bad, None, "",
                                   _letters(st, a["name"].upper(), cw, h), st))
            t += 5.0
        here = line.interpolate(0.5, normalized=True)
        out.append(Label(f"sea{i}", "sea", a["name"], 2, (here.x, here.y), cands, style="sea",
                         attrs={"name": a["name"], "spacing": a["spacing"]}))
    return out


def spot_labels(page, rows):
    """The figure beside each spot height (tier 3): east first, then round the dot."""
    out = []
    for i, (a, p) in enumerate(rows):
        if not page.on_page(p.x, p.y) or a.get("ft") is None:
            continue
        text = str(a["ft"])
        w, h = measure.size_mm("spot", text)
        cands = C.around_symbol((p.x, p.y), (0.5, 0.5), (w, h), ["E", "N", "W", "S", "NE", "SE", "NW", "SW"],
                                gap=0.3, extras=(0.0, 1.0, 2.0))
        out.append(Label(f"h{i}", "spot", text, 3, (p.x, p.y), cands, style="spot",
                         attrs={"name": text}))
    return out
