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
