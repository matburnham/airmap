"""A page in paper millimetres (docs/LABELS.md 4.1).

The placer works in the sheet's own Transverse Mercator divided by 250, so "box", "up" and
"mm" mean exactly what is printed, at any longitude. x is east and y is north (up).
"""
from pyproj import Transformer
from shapely.geometry import box
from shapely.ops import transform

from airmap.build.gio import read
from airmap.dimensions import M_PER_MM
from airmap.settings import get


def flat(geom):
    """The simple parts of a geometry."""
    return list(geom.geoms) if hasattr(geom, "geoms") else [geom]


class Page:
    def __init__(self, area, half_h_m):
        self.area, self.half_h_m = area, half_h_m
        self.half_w, self.half_h = area.half_w / M_PER_MM, half_h_m / M_PER_MM
        self.frame = box(-self.half_w, -self.half_h, self.half_w, self.half_h)
        self.margin = get("labels.margin_mm")
        self.read_box = self.frame.buffer(self.margin, join_style=2)
        self._in = {}
        self._out = Transformer.from_crs(area.proj, "EPSG:4326", always_xy=True).transform

    def _to_mm(self, epsg):
        if epsg not in self._in:
            t = Transformer.from_crs(f"EPSG:{epsg}", self.area.proj, always_xy=True).transform
            self._in[epsg] = lambda x, y, z=None, t=t: tuple(v / M_PER_MM for v in t(x, y))
        return self._in[epsg]

    def to_mm(self, geom, epsg=4326):
        """A geometry in EPSG:`epsg` as page millimetres."""
        return transform(self._to_mm(epsg), geom)

    def to_ll(self, geom):
        """A geometry in page millimetres as EPSG:4326."""
        return transform(lambda x, y, z=None: self._out(x * M_PER_MM, y * M_PER_MM), geom)

    def rows(self, path, layer, epsg, **kw):
        """[(attrs, geometry in mm)] of a layer's features that reach the page and its margin."""
        bounds = self.area.bounds(epsg, pad=self.margin * M_PER_MM)
        out = []
        for a, g in read(path, layer, bounds, **kw):
            g = self.to_mm(g, epsg)
            if g.intersects(self.read_box):
                out.append((a, g))
        return out

    def inside(self, b, clear=None):
        """Whether the box (x0, y0, x1, y1) lies in the frame, kept `clear` mm from its edge."""
        c = get("labels.frame_clear_mm") if clear is None else clear
        return (b[0] >= -self.half_w + c and b[2] <= self.half_w - c
                and b[1] >= -self.half_h + c and b[3] <= self.half_h - c)

    def on_page(self, x, y):
        return abs(x) <= self.half_w and abs(y) <= self.half_h

    def reaches(self, x, y, r):
        """Whether a symbol of radius `r` mm about (x, y) is at least partly on the page."""
        return abs(x) <= self.half_w + r and abs(y) <= self.half_h + r
