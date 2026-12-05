"""Sizes on paper that the data build and the drawing must agree on.

The build places labels and works out what covers what; the renderer draws. Any size
both need is read here once, in millimetres or points on the printed sheet at
1:250,000, from settings.yaml.
"""
from airmap.build.area import SCALE
from airmap.settings import get, group

M_PER_MM = SCALE / 1000.0     # 250 m of ground per paper millimetre

# Circle round glider and hang/para gliding winch sites: 1 NM radius on the ground,
# 14.8 mm across at 1:250,000. Measured on the chart scan (Limerstone Down and Upavon:
# 14.6 mm, 2026-12-04). Pilots avoid the circle, so its size matters.
SITE_RING_RADIUS_M = 1852.0
SITE_RING_MM = SITE_RING_RADIUS_M * 2 / M_PER_MM

# VRPs: circle-cross marker, name box and the "VRP" tag on its top edge.
VRP_MARKER_MM = get("air.vrp.marker_mm")
VRP_PT = get("air.vrp.name_pt")
VRP_WRAP = get("air.vrp.wrap_chars")           # characters per line of the name
VRP_CHAR_MM, VRP_LINE_MM = get("air.vrp.char_mm"), get("air.vrp.line_height_mm")
VRP_PAD_MM = get("air.vrp.box_pad_mm")
VRP_TAG_MM = get("air.vrp.tag_mm")             # "VRP" stands this far above the box

# Obstacles: symbol width by class (SVGs are twice as high as wide, anchored at the
# bottom) and the box of the two lines of height figures above the symbol.
OBSTACLE_MM = group("air.obstacle.symbol_mm")
OBSTACLE_PT = get("air.obstacle.figure_pt")
FIGURES_W_MM, FIGURES_H_MM = get("air.obstacle.figures_box_mm")
FIGURES_GAP_MM = get("air.obstacle.figures_gap_mm")

LANDMARK_MM = get("ground.landmark.symbol_mm")  # lighthouse and windmill symbols

# Bay and sea names: wrapped italic.
WATER_NAME_PT = get("ground.water_name.pt")
WATER_NAME_WRAP = get("ground.water_name.wrap_chars")
WATER_CHAR_MM, WATER_LINE_MM = (get("ground.water_name.char_mm"),
                                get("ground.water_name.line_mm"))

# Large water names: spaced capitals.
SEA_PT = get("ground.sea_name.pt")
SEA_MAX_SPACING_PT = get("ground.sea_name.max_spacing_pt")
SEA_CHAR_MM = get("ground.sea_name.char_mm")   # one capital without extra spacing
SEA_MM_PER_SPACING_PT = get("ground.sea_name.mm_per_spacing_pt")

# Half the width of the strip in which airspace names run.
CAS_PT = get("air.cas.label_pt")
CAS_STRIP_MM = get("air.cas.label_strip_mm")
