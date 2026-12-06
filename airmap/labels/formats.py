"""Every label text format in one place (docs/LABELS.md 4.5).

``text_format(key)`` makes the ``QgsTextFormat`` for a kind of label. The renderer uses it to
draw and the label placer uses it to measure, so a size, font, halo or line height is defined
once. The colour is the one the key normally has; a caller that colours by class passes its own.
"""
from airmap import dimensions as D
from airmap.settings import get


def _spec(key):
    """(size pt, family key, bold, italic, halo mm, html, line height or None)."""
    if key == "vrp":
        return D.VRP_PT, "c", True, False, 0.0, False, 0.85
    if key == "vrp_tag":
        return D.VRP_PT, "c", True, False, 0.35, False, None
    if key == "water":
        return D.WATER_NAME_PT, "", False, True, get("ground.water_name.halo_mm"), False, None
    if key == "town":
        return get("ground.place.town_pt"), "", True, False, get("ground.place.halo_mm"), False, None
    if key == "city":
        return get("ground.place.city_pt"), "", True, False, get("ground.place.halo_mm"), False, None
    if key == "village":
        return get("ground.place.village_pt"), "", False, False, get("ground.place.halo_mm"), False, None
    if key == "sea":
        return D.SEA_PT, "", False, False, get("ground.sea_name.halo_mm"), False, None
    if key == "spot":
        return get("ground.spot.label_pt"), "c", True, False, get("ground.spot.label_halo_mm"), False, None
    if key == "landmark":
        return (get("ground.landmark.word_pt"), "c", True, False,
                get("ground.landmark.word_halo_mm"), False, None)
    if key == "obstacle":
        return D.OBSTACLE_PT, "c", True, True, get("air.obstacle.figures_halo_mm"), False, None
    if key == "cas":
        return D.CAS_PT, "c", True, False, get("air.label.halo_mm"), True, None
    if key in ("prd", "aerodrome", "site", "matz", "disused"):
        pt = {"prd": "air.danger.label_pt", "aerodrome": "air.aerodrome.label_pt",
              "site": "air.site.label_pt", "matz": "air.matz.label_pt",
              "disused": "air.aerodrome.disused_label_pt"}[key]
        return get(pt), "c", True, False, get("air.label.halo_mm"), False, None
    raise KeyError(key)


KEYS = ("sea", "spot", "landmark", "vrp", "vrp_tag", "water", "town", "city", "village", "obstacle", "cas", "prd",
        "aerodrome", "site", "matz", "disused")


def text_format(key, color=None):
    from airmap.render import style as S
    size, fam, bold, italic, halo, html, lh = _spec(key)
    tf = S.text_format(size, color, bold=bold, italic=italic,
                       family=S.FONT_C if fam == "c" else S.FONT, halo=halo)
    if html:
        tf.setAllowHtmlFormatting(True)
    if lh:
        tf.setLineHeight(lh)
    return tf


def halo_mm(key):
    """The white edge round text of this key; a box measured by `measure` includes it twice."""
    return _spec(key)[4]


# Colour of each key where it has one; aerodromes and sites are coloured by category.
COLOUR = {"town": "ink", "city": "ink", "village": "village_name", "water": "water_name"}
