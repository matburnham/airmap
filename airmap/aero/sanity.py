"""Checks that a whole source is not empty, misplaced or very different from the cycle
the build was checked against (SAFETY_FIXES 2).

A source whose format changed can parse to nothing, or to points on the wrong side of the
world (swapped axes), with no error and no warning, and the sheet then shows no airspace
or no obstacles. These checks stop the build for a whole source that cannot be used, and
warn, on every sheet, when counts merely differ.
"""
from airmap.issues import flag

# A generous box round the British Isles and their airspace: lon, lat.
BOX = (-16.0, 48.0, 8.0, 63.0)
MAX_OUTSIDE = 0.01          # more than this share (and more than one item) of a source outside BOX stops the build
MIN_SHARE = 0.5             # under this share of the expected count stops the build

CHECKED = "2026-11-26"      # the cycle EXPECTED was last checked against; update with it
# Parsed counts, before the Great Britain and chart-limit filters unless noted.
EXPECTED = {
    "MATZ": 27, "glider": 81, "microlight": 76, "parachute": 28, "hang_glider": 12,
    "danger (D)": 219, "restricted (R)": 47, "prohibited (P)": 2,
    "controlled airspace (CAS)": 448, "ATZ": 144, "TMZ": 34, "RMZ": 4,
    "obstacles": 10015, "aerodromes (in GB)": 722, "VRPs": 368,
    "arcs sweeping over 180°": 33,      # arcs of airspaces with a layer, over 180° end - start
}
LONG_ARCS = "arcs sweeping over 180°"
# A different count of these warns but never stops the build (their direction is written
# in the data, so a change of writing changes shapes: SAFETY_FIXES_2 fix 2c).
WARN_ONLY = {LONG_ARCS}
SOURCE = {"MATZ": "ENR 2.2", "glider": "ENR 5.5", "microlight": "ENR 5.5",
          "parachute": "ENR 5.5", "hang_glider": "ENR 5.5", "obstacles": "obstacles",
          "aerodromes (in GB)": "aerodromes", "VRPs": "VRPs"}
WHOLE_SOURCE_EFFECT = (f"counts differ from those checked on {CHECKED}: compare the source; "
                       "an item MAY BE MISSING")


class SourceError(Exception):
    """A whole source that cannot be used."""


def in_box(x0, y0, x1=None, y1=None):
    x1 = x0 if x1 is None else x1
    y1 = y0 if y1 is None else y1
    return BOX[0] <= x0 and x1 <= BOX[2] and BOX[1] <= y0 and y1 <= BOX[3]


class Extent:
    """Collects the features of one source and drops those outside BOX."""

    def __init__(self, source, issues):
        self.source, self.issues = source, issues
        self.total = self.outside = 0

    def ok(self, item, bounds, key=None):
        """bounds: (x0, y0, x1, y1) or (lon, lat). False when the item must not be drawn. key: as
        for issues.flag (a MATZ's problems are one item, whatever the place)."""
        self.total += 1
        if in_box(*bounds):
            return True
        self.outside += 1
        flag(self.issues, SourceError("position outside the area of the chart "
                                      f"(bounds {', '.join(f'{v:.2f}' for v in bounds)})"),
             self.source, item, f"NOT DRAWN: position outside {BOX[0]} to {BOX[2]} E, "
                                f"{BOX[1]} to {BOX[3]} N", key=key)
        return False

    def finish(self):
        # One item alone is a bad row (warned, NOT DRAWN), however small the source; a source
        # whose every item is outside is unusable
        if self.total and (self.outside > 1 or self.outside == self.total) \
                and self.outside / self.total > MAX_OUTSIDE:
            raise SourceError(f"{self.source}: {self.outside} of {self.total} items lie "
                              "outside the British Isles: swapped latitude and longitude, "
                              "or a different coordinate system?")


# The ENR 2.2 and ENR 5.5 parsers already warn when their own counts differ.
PARSER_WARNS = {"MATZ", "glider", "microlight", "parachute", "hang_glider"}


def counts(got, issues):
    """got: {key: count} for any keys of EXPECTED. Raises for a missing source, issues a
    source-wide warning (printed on every sheet) for any other difference."""
    for key, n in got.items():
        want = EXPECTED[key]
        src = SOURCE.get(key, "AIXM")
        if key not in WARN_ONLY and (n == 0 or n < want * MIN_SHARE):
            raise SourceError(f"{src}: {n} {key} where {want} were found on {CHECKED}: "
                              "the source is empty or its format has changed")
        if n != want and key not in PARSER_WARNS:
            flag(issues, SourceError(f"{key}: {n}, checked {CHECKED}: {want}"),
                 src, key, WHOLE_SOURCE_EFFECT)


# Whole-source checks on the obstacle values (SAFETY_FIXES_2 fix 4). 2026-11-26: 10,015
# obstacles, cranes excluded; median height 415 ft AGL, median elevation 846 ft, lowest
# height 328 ft, none with a height over elevation + 50 ft, lit share 0.178.
MIN_AGL_FT = 300                # more than MAX_BAD_SHARE under this: heights in metres
MEDIAN_AGL_FT = (300, 600)      # a median outside this: another unit
MAX_AGL_OVER_ELEV_FT = 50       # more than MAX_BAD_SHARE over elevation + this: columns exchanged
MAX_BAD_SHARE = 0.01
LIT_SHARE = (0.09, 0.36)        # outside this: the lighting flag is not read as it was


def values(obs, issues):
    """obs: [(attrs, point)] as obstacles.parse yields. Stops for heights in the wrong unit or
    elevation and height exchanged; warns, on every sheet, for an odd lit share."""
    n = len(obs)
    if not n:
        return
    agl = sorted(a["agl_ft"] for a, _ in obs)
    low = sum(1 for h in agl if h < MIN_AGL_FT)
    exchanged = sum(1 for a, _ in obs if a["agl_ft"] > a["elev_ft"] + MAX_AGL_OVER_ELEV_FT)
    if low / n > MAX_BAD_SHARE:
        raise SourceError(f"obstacles: {low} of {n} are under {MIN_AGL_FT} ft above ground: "
                          "heights in metres under a feet unit?")
    if not MEDIAN_AGL_FT[0] <= agl[n // 2] <= MEDIAN_AGL_FT[1]:
        raise SourceError(f"obstacles: median height {agl[n // 2]} ft above ground, "
                          f"{MEDIAN_AGL_FT[0]} to {MEDIAN_AGL_FT[1]} ft expected: another unit?")
    if exchanged / n > MAX_BAD_SHARE:
        raise SourceError(f"obstacles: {exchanged} of {n} are higher above ground than their "
                          "elevation: elevation and height exchanged?")
    lit = sum(1 for a, _ in obs if a["lit"]) / n
    if not LIT_SHARE[0] <= lit <= LIT_SHARE[1]:
        flag(issues, SourceError(f"{lit:.2f} of obstacles are lit, checked {CHECKED}: 0.18"),
             "obstacles", "lighting", WHOLE_SOURCE_EFFECT)
