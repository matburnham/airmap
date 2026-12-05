"""Names of large waters (The Solent, Southampton Water, Lyme Bay), spread in capitals
along the middle of the water, as a cartographer letters them.

Nothing is placed by hand. OS Open Names gives each name and the extent of the water
it covers; waters at least LARGE_M across are lettered along a line found from the
shape of the sea inside that extent: the sea is cut across at intervals along its long
axis, the middles of the cuts are joined from the widest part outwards while the water
stays continuous, and the line is smoothed. The letter spacing is chosen so that the
name fills part of the line.
"""
import math

import numpy as np
from shapely.geometry import LineString, MultiPoint, box
from shapely.ops import unary_union

from airmap import dimensions as D
from airmap.settings import get

TYPES = ("Bay", "Estuary", "Sea", "Channel", "Tidal Water")
LARGE_M = get("rules.large_waters.min_extent_m")  # diagonal; smaller are ordinary names
MIN_WIDTH_M = get("rules.large_waters.min_width_m")  # narrower cannot hold lettering
SLICE_M = 500.0
SMOOTH_SLICES = 7
# Ground length of the lettering, per character and per point of extra spacing.
CHAR_M = D.SEA_CHAR_MM * D.M_PER_MM
SPACING_M_PER_PT = D.SEA_MM_PER_SPACING_PT * D.M_PER_MM
MAX_SPACING_PT = D.SEA_MAX_SPACING_PT
FILL = get("rules.large_waters.name_share_of_line")


def extent_m(a):
    if a.get("mbr_xmin") is None:
        return 0.0
    return math.hypot(a["mbr_xmax"] - a["mbr_xmin"], a["mbr_ymax"] - a["mbr_ymin"])


def english(a):
    """The English form where Open Names lists another language first."""
    if a.get("name1_lang") not in (None, "", "eng") and a.get("name2_lang") == "eng":
        return a["name2"]
    return a["name1"]


def axis_line(water, step=SLICE_M, min_width=MIN_WIDTH_M):
    """A line along the middle of a body of water (EPSG:27700 polygon or multipolygon),
    or None where it is nowhere wide enough."""
    if water.is_empty:
        return None
    x0, y0, x1, y1 = water.bounds
    gx, gy = np.meshgrid(np.arange(x0, x1, step / 2), np.arange(y0, y1, step / 2))
    grid = MultiPoint(np.column_stack([gx.ravel(), gy.ravel()]))
    inside = np.array([p.coords[0] for p in getattr(grid.intersection(water), "geoms", [])])
    if len(inside) < 8:
        return None
    mean = inside.mean(axis=0)
    u = np.linalg.eigh(np.cov((inside - mean).T))[1][:, -1]
    # Read left to right; near the vertical, top to bottom (as airspace names).
    if not -125 <= math.degrees(math.atan2(u[1], u[0])) < 55:
        u = -u
    v = np.array([-u[1], u[0]])
    s = (inside - mean) @ u
    reach = np.abs((inside - mean) @ v).max() + step
    slices = []                      # per slice: [(from, to) across, in v coordinates]
    positions = np.arange(s.min(), s.max() + step, step)
    for d in positions:
        c = mean + u * d
        cut = LineString([c - v * reach, c + v * reach]).intersection(water)
        found = []
        for part in getattr(cut, "geoms", [cut]):
            if part.geom_type != "LineString" or part.length < min_width:
                continue
            t = sorted((np.array(q) - c) @ v for q in (part.coords[0], part.coords[-1]))
            found.append((t[0], t[1]))
        slices.append(found)
    best = []
    used = set()
    seeds = sorted(((b - a, i, k) for i, f in enumerate(slices) for k, (a, b) in enumerate(f)),
                   reverse=True)
    for _, i, k in seeds:
        if (i, k) in used:
            continue
        chain = {i: k}
        for direction in (1, -1):
            j, cur = i, slices[i][k]
            while 0 <= j + direction < len(slices):
                j += direction
                over = [(min(cur[1], b) - max(cur[0], a), n)
                        for n, (a, b) in enumerate(slices[j])]
                over = [o for o in over if o[0] >= min_width / 2]
                if not over:
                    break
                n = max(over)[1]
                chain[j], cur = n, slices[j][n]
        used |= set(chain.items())
        if len(chain) > len(best):
            best = sorted(chain.items())
    if len(best) < 4:
        return None
    pts = np.array([mean + u * positions[i] + v * sum(slices[i][k]) / 2 for i, k in best])
    half = SMOOTH_SLICES // 2
    smooth = np.array([pts[max(0, n - half):n + half + 1].mean(axis=0)
                       for n in range(len(pts))])
    return LineString(smooth).simplify(step / 5)


def spacing_pt(name, length):
    """Letter spacing (pt) that lets the name fit the line, or None if it cannot."""
    n = len(name)
    free = (FILL * length / n - CHAR_M) / SPACING_M_PER_PT
    return None if free < 0 else round(min(free, MAX_SPACING_PT), 1)


def large(rows, sea, clip):
    """rows: Open Names (attrs, point). For the large waters showing inside `clip`,
    biggest first, returns (lines, points): [({"name", "spacing"}, LineString)] for
    names that fit along the water, and [({"name"}, Point)] for those too long for it,
    to be placed as ordinary wrapped water names."""
    out, points, taken = [], [], []
    seen = set()
    for a, _ in sorted(rows, key=lambda r: -extent_m(r[0])):
        if extent_m(a) < LARGE_M or english(a) in seen:
            continue
        name = english(a)
        seen.add(name)
        water = sea.intersection(box(a["mbr_xmin"], a["mbr_ymin"], a["mbr_xmax"],
                                     a["mbr_ymax"])).intersection(clip.buffer(-1500))
        if taken:
            water = water.difference(unary_union(taken))
        line = axis_line(water)
        if line is None:
            continue
        spacing = spacing_pt(name, line.length)
        if spacing is None:
            points.append(({"name": name}, line.interpolate(0.5, normalized=True)))
            continue
        out.append(({"name": name, "spacing": spacing}, line))
        taken.append(line.buffer(2 * MIN_WIDTH_M))
    return out, points
