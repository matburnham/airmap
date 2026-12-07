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
MAX_OUTSIDE = 0.01          # more than this share of a source outside BOX stops the build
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
WHOLE_SOURCE_EFFECT = f"counts differ from those checked on {CHECKED}: compare the source"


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

    def ok(self, item, bounds):
        """bounds: (x0, y0, x1, y1) or (lon, lat). False when the item must not be drawn."""
        self.total += 1
        if in_box(*bounds):
            return True
        self.outside += 1
        flag(self.issues, SourceError("position outside the area of the chart "
                                      f"(bounds {', '.join(f'{v:.2f}' for v in bounds)})"),
             self.source, item, f"NOT DRAWN: position outside {BOX[0]} to {BOX[2]} E, "
                                f"{BOX[1]} to {BOX[3]} N")
        return False

    def finish(self):
        if self.total and self.outside / self.total > MAX_OUTSIDE:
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
