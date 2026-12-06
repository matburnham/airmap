"""An area to build or render: centre, size, and its sheet-style projection."""
from dataclasses import dataclass

from pyproj import Transformer

from airmap.settings import get

SCALE = 250_000


def tm_proj(lat, lon):
    """Transverse Mercator centred on (lat, lon), WGS84, k=1 (PLAN 5.2)."""
    return (f"+proj=tmerc +lat_0={lat} +lon_0={lon} +k=1 +x_0=0 +y_0=0 "
            f"+ellps=WGS84 +towgs84=0,0,0 +units=m +no_defs +type=crs")


# Page sizes (mm, landscape) and the space round the map: the printer's margin
# (Phase 0) and the strip of notes below, kept as small as its contents allow
# (organiser, after the first full sheet: maximise the map).
PAPER_MM = {"a4": (297.0, 210.0), "a3": (420.0, 297.0)}
MARGIN_MM = get("sheet.margin_mm")
STRIP_MM = {False: get("sheet.strip_landscape_mm"),      # keyed by "portrait?"
            True: get("sheet.strip_portrait_mm")}


def page_mm(paper, portrait):
    w, h = PAPER_MM[paper]
    return (h, w) if portrait else (w, h)


def map_mm(paper, portrait):
    """(width, height) of the map on the page."""
    w, h = page_mm(paper, portrait)
    return w - 2 * MARGIN_MM, h - 2 * MARGIN_MM - STRIP_MM[portrait]


def sheet_area(name, centre, paper="a4", portrait=False, title=None):
    """The ground covered by a sheet's map at 1:250,000."""
    w, h = map_mm(paper, portrait)
    half = SCALE / 1000 / 2
    return Area(name, centre[0], centre[1], w * half, h * half, title or name)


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


@dataclass
class BlockArea(Area):
    """A part of a larger area (a placement block, docs/LABELS.md step 11): the same projection,
    moved so that its own centre (cx, cy metres in the larger area's projection) is the origin."""
    cx: float = 0.0
    cy: float = 0.0

    @property
    def proj(self):
        return tm_proj(self.lat, self.lon).replace("+x_0=0 +y_0=0",
                                                    f"+x_0={-self.cx!r} +y_0={-self.cy!r}")
