"""Where the layout prints the graticule figures, as boxes labels keep out of (docs/LABELS.md 4.7).

The layout draws them after the map: latitudes inside the left edge, longitudes inside the top
and bottom edges (`render/sheet.graticule`). Each box is the text, centred on its line, 1 mm
inside the frame, with a little to spare.
"""
import math
from functools import lru_cache

from shapely.geometry import LineString

from airmap.settings import get

FRAME_DISTANCE_MM = 1.0     # setAnnotationFrameDistance in render/sheet.graticule
SPARE_MM = 0.5


@lru_cache(maxsize=None)
def _size(pt, text):
    from qgis.core import Qgis, QgsTextRenderer
    from airmap.labels.measure import SCALE, _context
    from airmap.render import style as S
    tf = S.text_format(pt, family=S.FONT_C, halo=0.5)
    lines = [text]
    w = QgsTextRenderer.textWidth(_context(), tf, lines) / SCALE
    h = QgsTextRenderer.textHeight(_context(), tf, lines, Qgis.TextLayoutMode.Point) / SCALE
    return w + 1.0, h + 1.0


def figure(value, axis):
    tm = round(abs(value) * 60)
    hemi = ("W" if value < 0 else "E") if axis == "x" else "N"
    if tm % 60 == 0:
        return f"{tm // 60}°{hemi}"          # 2°W, as the CAA chart prints it
    return f"{tm // 60}°{tm % 60:02d}'{hemi}"


def boxes(page):
    """Boxes (x0, y0, x1, y1) in page mm of every graticule figure on the page."""
    step = get("sheet.graticule.interval_minutes") / 60
    pt = get("sheet.graticule.figure_pt")
    lo_x, lo_y, hi_x, hi_y = page.to_ll(page.frame).bounds
    out = []
    hw, hh = page.half_w, page.half_h
    d = FRAME_DISTANCE_MM
    n = math.floor(lo_y / step)
    while n * step <= hi_y:
        lat = n * step
        n += 1
        if lat < lo_y:
            continue
        line = page.to_mm(LineString([(lo_x - 1, lat), (hi_x + 1, lat)]).segmentize(0.01))
        y = _cross(line, -hw, "x")
        if y is None:
            continue
        w, h = _size(pt, figure(lat, "y"))
        out.append((-hw + d - SPARE_MM, y - h / 2 - SPARE_MM, -hw + d + w + SPARE_MM, y + h / 2 + SPARE_MM))
    n = math.floor(lo_x / step)
    while n * step <= hi_x:
        lon = n * step
        n += 1
        if lon < lo_x:
            continue
        line = page.to_mm(LineString([(lon, lo_y - 1), (lon, hi_y + 1)]).segmentize(0.01))
        w, h = _size(pt, figure(lon, "x"))
        for edge, top in ((hh, True), (-hh, False)):
            x = _cross(line, edge, "y")
            if x is None:
                continue
            y0 = edge - d - h if top else edge + d
            out.append((x - w / 2 - SPARE_MM, y0 - SPARE_MM, x + w / 2 + SPARE_MM, y0 + h + SPARE_MM))
    return out


def _cross(line, at, axis):
    """The other coordinate where a line (page mm) crosses x = at (axis "x") or y = at."""
    pts = list(line.coords)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        a0, a1, b0, b1 = (x0, x1, y0, y1) if axis == "x" else (y0, y1, x0, x1)
        if (a0 - at) * (a1 - at) <= 0 and a0 != a1:
            return b0 + (b1 - b0) * (at - a0) / (a1 - a0)
    return None
