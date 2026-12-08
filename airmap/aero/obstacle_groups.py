"""Wind farms and cables from the NATS obstacle points (PLAN 6.1).

Wind farms: turbines (type WINDMILL) linked when within WIND_LINK_M of each other
(single linkage); a group of at least WIND_MIN turbines is a wind farm, drawn as an
area with the highest elevation; MAJOR_WIND_MIN or more is a major farm. Best effort,
reviewed against the chart.

Cables: the dataset holds TRANSMISSION_LINE points linked only by free-text remarks,
which are inconsistent ("L14" is used in three places; one Usk crossing carries five
different remarks). Points are therefore joined by distance: a minimum spanning tree
with edges up to CABLE_MAX_M (long crossing spans are about 1.6 km). Every chain is
inferred and listed in the build report for review.
"""
from collections import defaultdict

from pyproj import Transformer
from shapely.geometry import LineString, MultiPoint, Point
from shapely.ops import transform
from shapely.strtree import STRtree

WIND_LINK_M = 1000.0
# Offshore turbines stand further apart: of 2,500 turbines on the 2026-11-26 data whose
# ground (elevation less height) is at most SEA_GROUND_FT, the large farms' nearest
# neighbours are 0.2 to 1.6 km apart (median 0.3 to 1.4 km); 2 km joins nearly all of them
# (119 of 3,000 in no farm, against 1,403 at 1 km) and keeps farms 3 km apart separate.
WIND_LINK_SEA_M = 2000.0
SEA_GROUND_FT = 10
WIND_MIN = 3
MAJOR_WIND_MIN = 10
CABLE_MAX_M = 2500.0
# Masts and other structures within this distance of a higher one are drawn with it as
# one multiple-obstacle symbol (round 6: 6 mm on paper, about the width of the height
# figures; was 500 m).
GROUP_REACH_M = 1500.0

TO_M = Transformer.from_crs("EPSG:4326", "EPSG:27700", always_xy=True)
TO_LL = Transformer.from_crs("EPSG:27700", "EPSG:4326", always_xy=True)


def _metric(rows):
    return [Point(*TO_M.transform(g.x, g.y)) for _, g in rows]


def _clusters(pts, link, reach=None):
    """Single-linkage groups of point indices. `reach`: a link distance for each point when
    they differ: two points are linked within the smaller of their two (`link` otherwise)."""
    parent = list(range(len(pts)))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    reach = reach or [link] * len(pts)
    tree = STRtree(pts)
    for i, p in enumerate(pts):
        for j in tree.query(p.buffer(reach[i])):
            if j > i and pts[j].distance(p) <= min(reach[i], reach[j]):
                parent[find(i)] = find(int(j))
    groups = defaultdict(list)
    for i in range(len(pts)):
        groups[find(i)].append(i)
    return list(groups.values())


def wind_farms(rows):
    """rows: (attrs, Point lon/lat) from airmap.build.obstacles.parse(). Returns
    [(attrs, Polygon lon/lat)] for groups of WIND_MIN or more turbines. Also marks
    each turbine's attrs: farm (group number, 0 = none), farm_major, farm_top (the
    highest turbine of its farm, which carries the farm's label)."""
    turb = [r for r in rows if r[0]["cls"] == "turbine"]
    for a, _ in rows:
        a.update(farm=0, farm_major=False, farm_top=False)
    pts = _metric(turb)
    out = []
    sea = [SEA_GROUND_FT >= t[0]["elev_ft"] - t[0]["agl_ft"] for t in turb]
    # two turbines link within WIND_LINK_SEA_M when both stand at sea level, else WIND_LINK_M
    for g in _clusters(pts, WIND_LINK_M, [WIND_LINK_SEA_M if s else WIND_LINK_M for s in sea]):
        if len(g) < WIND_MIN:
            continue
        gid = len(out) + 1
        for i in g:
            turb[i][0].update(farm=gid, farm_major=len(g) >= MAJOR_WIND_MIN)
        hull = MultiPoint([pts[i] for i in g]).convex_hull.buffer(250, 16)
        top = max(g, key=lambda i: turb[i][0]["elev_ft"])
        turb[top][0]["farm_top"] = True
        out.append(({"n": len(g), "major": len(g) >= MAJOR_WIND_MIN,
                     "elev_ft": turb[top][0]["elev_ft"],
                     "agl_ft": max(turb[i][0]["agl_ft"] for i in g)},
                    transform(TO_LL.transform, hull)))
    return out


def combine(rows):
    """Merge neighbouring obstacles into one multiple-obstacle point (legend: grouped
    obstacles). Taken highest first, each obstacle takes in every remaining one within
    GROUP_REACH_M, so the printed height is always the highest and a string of masts
    does not chain into one symbol far from its members. Turbines (wind farms) and
    transmission-line points (cables) are left alone. The group stands at its highest
    member (AMSL) with that member's height, is lit if any member is lit, and keeps the
    class 'high' if any member is 1000 ft AGL or more. Returns (rows, [description of
    each group])."""
    def eligible(a):
        return a["cls"] != "turbine" and a["type"] != "TRANSMISSION_LINE"
    mine = [r for r in rows if eligible(r[0])]
    out = [r for r in rows if not eligible(r[0])]
    notes = []
    pts = _metric(mine) if mine else []
    tree = STRtree(pts) if pts else None
    taken = set()
    for i in sorted(range(len(mine)), key=lambda i: (-mine[i][0]["elev_ft"], i)):
        if i in taken:
            continue
        near = [int(j) for j in tree.query(pts[i].buffer(GROUP_REACH_M * 1.01))
                if j not in taken and j != i and pts[j].distance(pts[i]) <= GROUP_REACH_M]
        taken.update([i, *near])
        if not near:
            out.append(mine[i])
            continue
        members = [mine[i]] + [mine[j] for j in sorted(near)]
        top, point = mine[i]
        high = any(a["cls"] == "high" for a, _ in members)
        lit = any(a["lit"] for a, _ in members)
        out.append(({**top, "cls": "high" if high else "multiple", "lit": lit}, point))
        notes.append(", ".join(f"{a['elev_ft']} ({a['agl_ft']}){' lit' if a['lit'] else ''}"
                               for a, _ in members) + f" at {point.y:.4f},{point.x:.4f}")
    return out, sorted(notes)


def cables(rows):
    """[(attrs, LineString lon/lat)]: spanning-tree edges between TRANSMISSION_LINE
    points up to CABLE_MAX_M apart."""
    pyl = [r for r in rows if r[0]["type"] == "TRANSMISSION_LINE"]
    pts = _metric(pyl)
    out = []
    for g in _clusters(pts, CABLE_MAX_M):
        if len(g) < 2:
            continue
        # Prim's algorithm within the group.
        done, todo = {g[0]}, set(g[1:])
        while todo:
            d, i, j = min((pts[i].distance(pts[j]), i, j) for i in done for j in todo)
            done.add(j)
            todo.discard(j)
            remarks = sorted({pyl[i][0]["remark"], pyl[j][0]["remark"]})
            out.append(({"span_m": round(d), "inferred": True,
                         "top_ft": max(pyl[i][0]["elev_ft"], pyl[j][0]["elev_ft"]),
                         "remark": " / ".join(remarks)},
                        LineString([pyl[i][1].coords[0], pyl[j][1].coords[0]])))
    return out
