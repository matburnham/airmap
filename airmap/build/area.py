"""An area to build or render: centre, size, and its sheet-style projection."""
from dataclasses import dataclass

from pyproj import Transformer

SCALE = 250_000


def tm_proj(lat, lon):
    """Transverse Mercator centred on (lat, lon), WGS84, k=1 (PLAN 5.2)."""
    return (f"+proj=tmerc +lat_0={lat} +lon_0={lon} +k=1 +x_0=0 +y_0=0 "
            f"+ellps=WGS84 +towgs84=0,0,0 +units=m +no_defs +type=crs")


@dataclass
class Area:
    id: str
    lat: float
    lon: float
    half_w: float  # metres
    half_h: float
    title: str = ""

    @classmethod
    def from_square(cls, sq):
        lat, lon = sq["centre"]
        h = sq["size_km"] * 500.0
        return cls(sq["id"], lat, lon, h, h, sq.get("title", ""))

    @property
    def proj(self):
        return tm_proj(self.lat, self.lon)

    def bounds(self, epsg, pad=0.0):
        """(xmin, ymin, xmax, ymax) of the padded area in EPSG:<epsg>."""
        t = Transformer.from_crs(self.proj, f"EPSG:{epsg}", always_xy=True)
        hw, hh = self.half_w + pad, self.half_h + pad
        pts = [t.transform(x * hw, y * hh) for x in (-1, -0.5, 0, 0.5, 1)
               for y in (-1, -0.5, 0, 0.5, 1)]
        xs, ys = zip(*pts)
        return min(xs), min(ys), max(xs), max(ys)
