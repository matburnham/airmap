"""A grid of what lies under the page, to price label positions (docs/LABELS.md 4.4).

Each kind of thing is drawn into its own mask. A running total (summed-area table) of each
mask gives the area of a kind under any upright box with four lookups, so thousands of
positions are priced at once with numpy.
"""
import numpy as np
from PIL import Image, ImageDraw

from airmap.labels.page import flat


class CostMap:
    def __init__(self, bounds, cell_mm):
        x0, y0, x1, y1 = bounds
        self.x0, self.y1, self.cell = x0, y1, cell_mm
        self.w, self.h = int(np.ceil((x1 - x0) / cell_mm)), int(np.ceil((y1 - y0) / cell_mm))
        self._img = {}
        self._sat = {}

    def _draw(self, name):
        if name not in self._img:
            im = Image.new("L", (self.w, self.h), 0)
            self._img[name] = (im, ImageDraw.Draw(im))
            self._sat.pop(name, None)
        return self._img[name][1]

    def _px(self, x, y):
        return ((x - self.x0) / self.cell, (self.y1 - y) / self.cell)

    def add_polygons(self, name, geoms):
        d = self._draw(name)
        for g in geoms:
            for p in flat(g):
                if p.geom_type != "Polygon" or p.is_empty:
                    continue
                d.polygon([self._px(*c) for c in p.exterior.coords], fill=1)
                for ring in p.interiors:
                    d.polygon([self._px(*c) for c in ring.coords], fill=0)

    def add_lines(self, name, geoms, width_mm=0.3):
        d = self._draw(name)
        wpx = max(1, round(width_mm / self.cell))
        for g in geoms:
            for ln in flat(g):
                if ln.geom_type == "LineString" and not ln.is_empty:
                    d.line([self._px(*c) for c in ln.coords], fill=1, width=wpx)
                elif ln.geom_type == "Polygon" and not ln.is_empty:
                    d.line([self._px(*c) for c in ln.exterior.coords], fill=1, width=wpx)

    def add_points(self, name, points, radius_mm):
        d = self._draw(name)
        r = radius_mm / self.cell
        for p in points:
            x, y = self._px(p.x, p.y)
            d.ellipse([x - r, y - r, x + r, y + r], fill=1)

    def kinds(self):
        return list(self._img)

    def mask(self, name):
        return np.asarray(self._img[name][0])

    def _table(self, name):
        if name not in self._sat:
            m = np.asarray(self._img[name][0], dtype=np.int64)
            t = np.zeros((self.h + 1, self.w + 1), dtype=np.int64)
            t[1:, 1:] = m.cumsum(0).cumsum(1)
            self._sat[name] = t
        return self._sat[name]

    def area(self, name, boxes):
        """Area in mm2 of kind `name` under each box (x0, y0, x1, y1) of an (n, 4) array."""
        if name not in self._img:
            return np.zeros(len(boxes))
        b = np.asarray(boxes, dtype=float).reshape(-1, 4)
        c0 = np.clip(np.floor((b[:, 0] - self.x0) / self.cell), 0, self.w).astype(int)
        c1 = np.clip(np.ceil((b[:, 2] - self.x0) / self.cell), 0, self.w).astype(int)
        r0 = np.clip(np.floor((self.y1 - b[:, 3]) / self.cell), 0, self.h).astype(int)
        r1 = np.clip(np.ceil((self.y1 - b[:, 1]) / self.cell), 0, self.h).astype(int)
        t = self._table(name)
        n = t[r1, c1] - t[r0, c1] - t[r1, c0] + t[r0, c0]
        return n * self.cell ** 2

    def cost(self, boxes, weights):
        """Total weighted cover of each box: sum of weight[kind] * area of that kind under it."""
        b = np.asarray(boxes, dtype=float).reshape(-1, 4)
        total = np.zeros(len(b))
        for name, w in weights.items():
            if w:
                total += w * self.area(name, b)
        return total

    def length_on(self, name, a, b):
        """Length in mm of the segment a-b (points of (x, y)) that lies on kind `name`."""
        if name not in self._img:
            return 0.0
        d = float(np.hypot(b[0] - a[0], b[1] - a[1]))
        n = max(1, int(d / self.cell))
        t = np.linspace(0, 1, n + 1)
        cols = np.clip(((a[0] + (b[0] - a[0]) * t - self.x0) / self.cell).astype(int), 0, self.w - 1)
        rows = np.clip(((self.y1 - (a[1] + (b[1] - a[1]) * t)) / self.cell).astype(int), 0, self.h - 1)
        return float((self.mask(name)[rows, cols] > 0).mean() * d)
