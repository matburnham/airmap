"""The positions each kind of label may take (docs/LABELS.md 4.3). Boxes are (x0, y0, x1, y1)
in page millimetres, y up."""
import math

from shapely.geometry import Point

from airmap.labels.model import Candidate
from airmap.settings import get

# The eight standard positions round a symbol: unit directions.
DIRS = {"N": (0, 1), "NE": (1, 1), "E": (1, 0), "SE": (1, -1),
        "S": (0, -1), "SW": (-1, -1), "W": (-1, 0), "NW": (-1, 1)}


def _beside(anchor, half_w, half_h, w, h, d, gap):
    """Box of size w x h on direction d of a symbol with the given half-extents."""
    ax, ay = anchor
    if d[0] == 0:
        x0 = ax - w / 2
    elif d[0] > 0:
        x0 = ax + half_w + gap
    else:
        x0 = ax - half_w - gap - w
    if d[1] == 0:
        y0 = ay - h / 2
    elif d[1] > 0:
        y0 = ay + half_h + gap
    else:
        y0 = ay - half_h - gap - h
    return (x0, y0, x0 + w, y0 + h)


def around_symbol(anchor, sym, size, order, gap=0.5, extras=(0.0, 2.0, 4.0, 6.0),
                  leader_min=None, leader_from=None):
    """The eight standard positions in `order` (names of DIRS) round a symbol, then the same
    again at each of the `extras` further out. sym: (half width, half height) of the symbol;
    size: (w, h) of the label. A position `leader_min` or more away carries a leader line from
    `leader_from` (default the anchor)."""
    w, h = size
    dist, step = get("labels.distance_cost"), get("labels.order_cost")
    out = []
    for e in extras:
        for n, name in enumerate(order):
            box = _beside(anchor, sym[0], sym[1], w, h, DIRS[name], gap + e)
            lead = None
            if leader_min is not None and e + gap >= leader_min:
                lead = _leader(leader_from or anchor, box)
            out.append(Candidate(box, dist * e + step * n, lead, name))
    return out


def _leader(p, box):
    """A segment from point p to the nearest point of the box."""
    x = min(max(p[0], box[0]), box[2])
    y = min(max(p[1], box[1]), box[3])
    return (p[0], p[1], x, y)


def ring(anchor, size, reach, first=("E", "W", "N", "S"), gap=0.8, step=1.0, n_dirs=16):
    """Positions of a name round a point: the plain ones first, then rings out to `reach`."""
    w, h = size
    dist, ostep = get("labels.distance_cost"), get("labels.order_cost")
    ax, ay = anchor
    out, seen = [], set()

    def add(d, ux, uy, order):
        half = abs(ux) * w / 2 + abs(uy) * h / 2
        cx, cy = ax + ux * (d + half), ay + uy * (d + half)
        box = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
        key = tuple(round(v, 2) for v in box)
        if key in seen:
            return
        seen.add(key)
        out.append(Candidate(box, dist * d + ostep * order))

    for n, name in enumerate(first):
        ux, uy = DIRS[name]
        k = math.hypot(ux, uy)
        add(gap, ux / k, uy / k, n)
    d = gap
    while d <= reach + 1e-9:
        for i in range(n_dirs):
            a = 2 * math.pi * i / n_dirs
            add(d, math.cos(a), math.sin(a), len(first) + i)
        d += step
    return out


def inside(poly, size, step=3.0, bounds=None):
    """Positions wholly inside `poly` on a grid `step` apart, nearest the middle first."""
    from shapely.geometry import box as sbox
    from shapely.prepared import prep
    w, h = size
    pp = prep(poly)
    x0, y0, x1, y1 = bounds or poly.bounds
    out = []
    cen = poly.representative_point()
    x = x0 + w / 2
    while x <= x1 - w / 2 + 1e-9:
        y = y0 + h / 2
        while y <= y1 - h / 2 + 1e-9:
            b = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
            if pp.contains(sbox(*b)):
                out.append(Candidate(b, 0.05 * Point(x, y).distance(cen)))
            y += step
        x += step
    return out
