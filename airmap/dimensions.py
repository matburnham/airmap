"""Sizes on paper that the data build and the drawing must agree on.

The build places labels and works out what covers what; the renderer draws. Any size
both need is defined here once, in millimetres or points on the printed sheet at
1:250,000. Colours and line styles, which only the renderer needs, are in
airmap/render/.
"""
from airmap.build.area import SCALE

M_PER_MM = SCALE / 1000.0     # 250 m of ground per paper millimetre

# VRPs: circle-cross marker, name box and the "VRP" tag on its top edge.
VRP_MARKER_MM = 1.6           # half the round 5 size (organiser)
VRP_PT = 6
VRP_WRAP = 11                 # characters per line of the name
VRP_CHAR_MM, VRP_LINE_MM = 1.05, 2.2      # 6 pt bold condensed capitals
VRP_PAD_MM = (0.7, 0.4)
VRP_TAG_MM = 1.1              # "VRP" stands this far above the box's top edge

# Obstacles: symbol width by class (SVGs are twice as high as wide, anchored at the
# bottom) and the box of the two lines of height figures above the symbol.
OBSTACLE_MM = {"turbine": 1.9, "single": 3.2, "multiple": 3.8, "high": 4.4}
OBSTACLE_PT = 8.0
FIGURES_W_MM, FIGURES_H_MM, FIGURES_GAP_MM = 7.0, 5.6, 0.3

LANDMARK_MM = 2.4             # lighthouse and windmill symbols (round 6: smaller)

# Bay and sea names: wrapped, 6 pt italic.
WATER_NAME_PT = 6
WATER_NAME_WRAP = 10
WATER_CHAR_MM, WATER_LINE_MM = 1.04, 2.64

# Large water names: spaced capitals.
SEA_PT = 9
SEA_MAX_SPACING_PT = 7.0
SEA_CHAR_MM = 1.92            # one 9 pt capital without extra spacing
SEA_MM_PER_SPACING_PT = 0.353

# Half the width of the strip in which airspace names run (9.33 pt with class box).
CAS_PT = 9.33
CAS_STRIP_MM = 2.0
