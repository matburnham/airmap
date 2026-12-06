"""Web Mercator tile arithmetic, and the latitude bands tiles are drawn in.

A Web Mercator pixel covers less ground the further north it is. The chart's text, symbols
and widths are paper sizes at 1:250,000, so each band of latitude is drawn at its own
resolution: every paper size then means the same ground everywhere, as on a sheet
(docs/WEB.md).
"""
from math import atan, ceil, cos, degrees, floor, log, pi, radians, sinh, tan

TILE = 256
Z_MAX = 12                 # deepest level made (organiser, 2026-12-05)
EARTH_M = 6378137.0
ORIGIN_M = pi * EARTH_M    # half the width of the Web Mercator world
# Most rows of Z_MAX tiles drawn at one resolution: about 120 km or 1.1 degrees at 51 N,
# which holds paper sizes to within about 1.5% of true up to 60 N. A taller area is cut
# into bands; names may be cut on the joins, so an area that fits is drawn in one.
MOST_ROWS = 20


def tile_size_m(z):
    """Side of a tile in Web Mercator metres."""
    return 2 * ORIGIN_M / 2 ** z


def tile_x(lon, z):
    return floor((lon + 180) / 360 * 2 ** z)


def tile_y(lat, z):
    r = radians(lat)
    return floor((1 - log(tan(r) + 1 / cos(r)) / pi) / 2 * 2 ** z)


def row_lat(y, z):
    """Latitude of the top edge of tile row y."""
    return degrees(atan(sinh(pi * (1 - 2 * y / 2 ** z))))


def column_lon(x, z):
    return x / 2 ** z * 360 - 180


def tile_range(bbox, z=Z_MAX):
    """(x0, y0, x1, y1), upper ends exclusive: the tiles touching (W, S, E, N)."""
    w, s, e, n = bbox
    return tile_x(w, z), tile_y(n, z), tile_x(e, z) + 1, tile_y(s, z) + 1


def snapped(bbox, z=Z_MAX):
    """bbox widened to whole tiles of level z, so that no tile is half built."""
    x0, y0, x1, y1 = tile_range(bbox, z)
    return column_lon(x0, z), row_lat(y1, z), column_lon(x1, z), row_lat(y0, z)


def band_dpi(y0, y1):
    """Resolution at which rows y0 to y1 (exclusive) of Z_MAX are drawn: true for the
    latitude of their middle."""
    lat = row_lat((y0 + y1) / 2, Z_MAX)
    px_m = tile_size_m(Z_MAX) / TILE * cos(radians(lat))        # ground per pixel
    return 25.4 * 250.0 / px_m                                   # 1 paper mm = 250 m


def bands(y0, y1):
    """[(first row, end row)]: rows y0 to y1 (exclusive) of Z_MAX in as few bands of no
    more than MOST_ROWS as will hold them, as equal as may be."""
    n = ceil((y1 - y0) / MOST_ROWS)
    cuts = [y0 + round(i * (y1 - y0) / n) for i in range(n + 1)]
    return list(zip(cuts, cuts[1:]))


def chunks(x0, x1, most):
    """[(first, end)] columns, no more than `most` in each."""
    return [(x, min(x1, x + most)) for x in range(x0, x1, most)]
