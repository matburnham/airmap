"""Great Britain filter (PLAN 2.3): Northern Ireland, the Isle of Man and the Channel
Islands are out of scope. Source data covering them (AIXM, ENR 5.5, aerosites) is
filtered by these boxes, which contain no part of GB."""

OUT_OF_SCOPE = {
    # Two boxes: south of 54.95 N the Ards peninsula reaches -5.43; north of it the
    # Antrim coast stays west of -5.92 while the Mull of Kintyre (GB) reaches -5.80.
    "Northern Ireland": (-8.3, 53.9, -5.35, 54.95),
    "Northern Ireland (north)": (-8.3, 54.95, -5.90, 55.45),
    "Isle of Man": (-4.9, 54.0, -4.3, 54.45),
    "Channel Islands": (-3.0, 49.1, -2.0, 49.8),
}


def region(lon, lat):
    """Name of the out-of-scope region containing the point, or None (in GB)."""
    for name, (x0, y0, x1, y1) in OUT_OF_SCOPE.items():
        if x0 <= lon <= x1 and y0 <= lat <= y1:
            return name.split(" (")[0]
    return None


def in_gb(lon, lat):
    return region(lon, lat) is None


def polygon_region(poly):
    """Out-of-scope region holding the whole of a lon/lat polygon, or None. Airspace
    that reaches outside the boxes is kept (e.g. the Isle of Man CTR and Channel Islands
    CTR South over the sea within reach of GB sheets); the sheet frame clips it."""
    x0, y0, x1, y1 = poly.bounds
    for name, (bx0, by0, bx1, by1) in OUT_OF_SCOPE.items():
        if bx0 <= x0 and x1 <= bx1 and by0 <= y0 and y1 <= by1:
            return name.split(" (")[0]
    from shapely.geometry import box
    from shapely.ops import unary_union
    if poly.within(unary_union([box(*b) for b in OUT_OF_SCOPE.values()])):
        return region(*poly.representative_point().coords[0]) or "out of scope"
    return None
