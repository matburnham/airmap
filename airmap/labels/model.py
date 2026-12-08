"""What the placer works with (docs/LABELS.md 4.2): labels, their tiers and positions."""
from dataclasses import dataclass, field

# Tier 1: an aeronautical fact a pilot needs, never dropped. 2: navigation. 3: detail.
MUST, NAVIGATION, DETAIL = 1, 2, 3


@dataclass
class Candidate:
    """One position of a label: the box it fills on the page (x0, y0, x1, y1, mm), its cost
    for where it sits, and a leader line (x0, y0, x1, y1) from the feature to the box, if any."""
    box: tuple
    cost: float = 0.0
    leader: tuple = None
    note: str = ""
    parts: list = None              # boxes that together fill it, for text along a curve
    geom: object = None             # for text along a curve: the stretch of line it runs on
    angle: float = 0.0              # the text is turned this many degrees clockwise (QGIS), about its lower left
    anchor: tuple = None            # where a turned text is pinned (its lower left), page mm
    covers: list = None             # when a tier 1 limit was relaxed: what this position lies over
    off: bool = False               # when a tier 1 limit was relaxed: a part of it is outside the allowed area

    def __post_init__(self):
        if self.parts is None:
            self.parts = [self.box]


@dataclass
class Label:
    id: str
    kind: str                       # vrp, town, village, water, aerodrome, ...
    text: str
    tier: int
    anchor: tuple                   # the feature's point on the page (mm)
    candidates: list = field(default_factory=list)
    attrs: dict = field(default_factory=dict)
    style: str = ""                 # key of labels.formats
    weights: dict = None            # cost map weights for this label, instead of the page's
    extra: list = field(default_factory=list)   # positions held back, added only if none of `candidates` is free
    # What the solver decides
    chosen: Candidate = None
    overlap: bool = False           # placed over another tier 1 label, as a last resort
    overlaps: list = field(default_factory=list)   # the text of the labels it overlaps
    dropped: str = ""               # why it was not placed

    @property
    def placed(self):
        return self.chosen is not None
