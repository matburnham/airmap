"""What is on a page that a label must keep off: the cost map and the hard limits
(docs/LABELS.md 4.4). Read from the aero build's and the ground build's GeoPackages."""
from shapely.geometry import Point
from shapely.ops import unary_union

from airmap.dimensions import OBSTACLE_MM
from airmap.labels.costmap import CostMap
from airmap.labels.page import flat
from airmap.settings import get, group


def _plain(name):
    return " ".join(str(name or "").split()).split(",")[0].strip()


def _first(g):
    return flat(g)[0]


class Scene:
    """The cost map of a page and the boxes labels may never cover.

    aero: path of aero.gpkg (EPSG:4326); ground: path of the area's D.gpkg (EPSG:27700), or None.
    """

    def __init__(self, page, aero, ground=None):
        self.page, self.aero, self.ground = page, aero, ground
        r = page.read_box.bounds
        self.map = CostMap(r, get("labels.cell_mm"))
        self.symbols = {}          # tier 1 symbol boxes, by kind: [(x0, y0, x1, y1)]
        self.land = None
        self._aero()
        if ground:
            self._ground()

    def _aero(self):
        p, a, m = self.page, self.aero, self.map
        rows = lambda layer, **kw: p.rows(a, layer, 4326, **kw)
        edge = 0.5
        m.add_polygons("airspace", [g for _, g in rows("cas_band")] +
                       [g for _, g in rows("prd_band")])
        m.add_lines("airspace", [g for _, g in rows("cas_edge")], edge)
        m.add_lines("airspace", [g.boundary for _, g in rows("cas_region")] +
                    [g.boundary for _, g in rows("matz_union")], edge)
        m.add_lines("airspace", [g.boundary for a_, g in rows("airspace")
                                 if a_["layer"] in ("atz", "tmz", "rmz", "danger", "restricted",
                                                    "prohibited", "unclassified")
                                 and not a_.get("atz_hidden")], edge)
        m.add_points("airspace", [_first(g) for _, g in rows("atz_dot")], 0.4)
        m.add_lines("strip", [g for _, g in rows("cas_label_line")], 4.0)
        # Symbols a name may not cover (tier 1) and may only cover at a price (the rest)
        boxes = {"aerodrome": [], "site": [], "obstacle": []}
        what = {"aerodrome": [], "site": [], "obstacle": []}     # what each box is, in the same order
        for at, g in rows("aerodrome"):
            q = _first(g)
            boxes["aerodrome"].append((q.x - 1.6, q.y - 1.6, q.x + 1.6, q.y + 1.6))
            what["aerodrome"].append(f"the aerodrome symbol of {_plain(at.get('name'))}")
        for at, g in rows("site"):
            q = _first(g)
            boxes["site"].append((q.x - 1.3, q.y - 1.3, q.x + 1.3, q.y + 1.3))
            what["site"].append(f"the site symbol of {_plain(at.get('name'))}")
        for at, g in rows("obstacle"):
            q = _first(g)
            what["obstacle"].append(f"an obstacle symbol ({at.get('elev_ft')} ({at.get('agl_ft')}))")
            w = OBSTACLE_MM[at["cls"]] if at["cls"] in OBSTACLE_MM else 2.0
            top = q.y + 2 * w
            boxes["obstacle"].append((q.x - w / 2 - 0.2, q.y, q.x + w / 2 + 0.2, top + 0.2))
        self.symbols, self.symbol_what = boxes, what
        m.add_lines("symbol", [g.boundary for _, g in rows("site_ring")], 0.3)
        m.add_points("symbol", [Point((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) for k in boxes
                                for b in boxes[k]], 1.2)

    def _ground(self):
        p, d, m = self.page, self.ground, self.map
        rows = lambda layer, **kw: p.rows(d, layer, 27700, **kw)
        land = [g for _, g in rows("land")]
        if land:
            m.add_polygons("land", land)
            m.add_lines("line", [g.boundary for g in land], 0.3)
            self.land = unary_union(land)
        m.add_polygons("built_up", [g for _, g in rows("urban")])
        roads = rows("road")
        m.add_lines("line", [g for a, g in roads if a["cls"] in ("motorway", "primary", "a")], 0.5)
        m.add_lines("minor", [g for a, g in roads if a["cls"] not in ("motorway", "primary", "a")], 0.3)
        m.add_lines("line", [g for a, g in rows("rail") if a["kind"] in ("rail", "narrow")], 0.3)
        m.add_polygons("minor", [g for _, g in rows("wood")])
        lm = d.parent / "landmarks.gpkg"
        if lm.exists():
            m.add_points("symbol", [_first(g) for _, g in p.rows(lm, "point", 4326)], 1.0)
        m.add_lines("minor", [g for _, g in rows("river")], 0.3)

    def hard_boxes(self, kinds=("aerodrome", "site", "obstacle")):
        return [b for k in kinds for b in self.symbols.get(k, [])]

    def named_boxes(self, kinds=("aerodrome", "site", "obstacle")):
        """hard_boxes with what each is: [(box, "the aerodrome symbol of ODIHAM")]."""
        return [(b, w) for k in kinds for b, w in zip(self.symbols.get(k, []),
                                                       self.symbol_what.get(k, []))]

    def weights(self):
        w = group("labels.weights")
        return {k: w[k] for k in ("airspace", "symbol", "line", "built_up", "minor", "strip")}

    def land_weight(self):
        return {"land": get("labels.weights.land")}
