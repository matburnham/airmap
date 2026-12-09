"""What the label placer needs to know about a VRP's name box (organiser, Phase 3 round 3:
centred text, wrapped, the box's top edge carrying "VRP").

Where each box goes is chosen by the placer (airmap/labels), for each sheet: this module holds
the wrapping, the positions it tries round the marker, and whether a VRP is an aerodrome the
chart already names. Dimensions are paper millimetres at 1:250,000.
"""
import re
import textwrap

from airmap.dimensions import VRP_MARKER_MM as MARKER_MM, VRP_TAG_MM as TAG_MM, VRP_WRAP as WRAP

GAP_MM = 0.7                       # between marker and box
EXTRA_MM = (0.0, 2.0, 4.0)         # further out only when closer positions clash
OWN_AERODROME_M = 1500.0           # a VRP this near an aerodrome of its name is that place


def wrap(name):
    """The name as its box prints it: "RAILWAY STATION" shortened to "RLWY STN" and a numbered
    "JUNCTION 4" to "J4" (organiser, 2026-12-09)."""
    text = name.upper().replace("RAILWAY STATION", "RLWY\xa0STN")    # never split in two
    text = re.sub(r"\bJUNCTION (\d)", r"J\1", text)
    return "\n".join(textwrap.wrap(text, WRAP, break_long_words=False,
                                   break_on_hyphens=False)).replace("\xa0", " ")


def at_own_aerodrome(name, p, aerodromes):
    """Whether a VRP is an aerodrome the chart already names: 'BEAULIEU (DISUSED AD)'
    beside Beaulieu. aerodromes: [(name, Point)], in the same metric CRS as p."""
    def plain(text):
        text = re.sub(r",.*$|\(DISUSED AD\)|\bAD$", "", text.upper().strip())
        return " ".join(text.split())
    return any(plain(n) == plain(name) and p.distance(q) <= OWN_AERODROME_M
               for n, q in aerodromes)


def candidates(w, h):
    """[(dx, top, extra)] in mm: box centre east of the point, top edge below it (y down),
    in order of preference."""
    out = []
    for e in EXTRA_MM:
        near = MARKER_MM / 2 + GAP_MM + e
        side = near + w / 2
        diag = MARKER_MM / 4 + e + w / 2
        down = MARKER_MM / 4 + e + TAG_MM
        up = MARKER_MM / 4 + e + h
        out += [(side, -h / 2, e), (0.0, near + TAG_MM, e), (-side, -h / 2, e),
                (0.0, -(near + h), e), (diag, down, e), (-diag, down, e),
                (diag, -up, e), (-diag, -up, e)]
    return out
