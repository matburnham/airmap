"""The one settings file, settings.yaml: how the chart looks and how much is on it.

Every setting is declared here with its type and allowed range. The file is the only
source of the values: there are no defaults in the code. A setting that is unknown,
missing, of the wrong type or out of range stops the build, naming it: this is our own
file, so a mistake in it is never guessed round.

Read a value with get("section.name"), or all settings under a prefix with
group("section.prefix"). Names are written out in full where they are read; a test
checks that every declared setting is read somewhere.
"""
from dataclasses import dataclass

import yaml

from airmap.paths import ROOT

PATH = ROOT / "settings.yaml"


class SettingsError(Exception):
    pass


@dataclass(frozen=True)
class Spec:
    kind: str            # colour, number, whole, numbers, words
    lo: float = 0.0
    hi: float = 0.0
    n: int = 0           # length of a colour or list of numbers


def _num(lo, hi):
    return Spec("number", lo, hi)


def _int(lo, hi):
    return Spec("whole", lo, hi)


def _nums(n, lo, hi):
    return Spec("numbers", lo, hi, n)


RGB, RGBA = Spec("colour", n=3), Spec("colour", n=4)
LINE = _num(0.05, 3.0)        # line widths, mm
SYMBOL = _num(0.3, 12.0)      # symbol sizes, mm
GAP = _num(0.2, 20.0)         # dash lengths and intervals, mm
PT = _num(4.0, 20.0)          # type sizes, points
HALO = _num(0.0, 2.0)         # white edge round text, mm


def _many(prefix, spec, names):
    return {f"{prefix}.{n}": spec for n in names.split()}


DECLARED = {
    # ---- ground: colours
    **_many("ground.colour", RGB,
            "sea land foreshore contour wood urban urban_edge water river coast motorway "
            "primary a b minor casing rail power_line aero station obstacle water_name ink "
            "village_name landmark"),
    **_many("ground.relief_colour", RGB, "ft200 ft400 ft600 ft800 ft1000 ft1400"),
    # ---- ground: lines, symbols, type
    "ground.coast.width_mm": LINE,
    "ground.urban.edge_mm": LINE,
    "ground.water.edge_mm": LINE,
    **_many("ground.river.width_mm", LINE, "major river stream"),
    **_many("ground.contour", LINE, "index_mm other_mm"),
    "ground.contour.label_pt": PT,
    "ground.contour.label_halo_mm": HALO,
    "ground.spot.dot_mm": _num(0.2, 3.0),
    "ground.spot.label_pt": PT,
    "ground.spot.label_halo_mm": HALO,
    "ground.power_line.width_mm": LINE,
    "ground.power_line.pylon_every_mm": GAP,
    "ground.power_line.pylon_mm": SYMBOL,
    "ground.rail.width_mm": LINE,
    "ground.rail.tick_every_mm": GAP,
    "ground.rail.tick_length_mm": _num(0.3, 5.0),
    "ground.rail.tick_width_mm": LINE,
    "ground.rail.narrow_width_mm": LINE,
    "ground.rail.disused_width_mm": LINE,
    "ground.rail.disused_dash_mm": GAP,
    "ground.rail.disused_gap_mm": GAP,
    "ground.rail.tunnel_width_mm": LINE,
    "ground.station.dot_mm": SYMBOL,
    "ground.station.edge_mm": LINE,
    **_many("ground.road.width_mm", LINE, "motorway primary a b minor"),
    "ground.road.dual_extra_mm": _num(0.0, 1.0),
    "ground.road.casing_extra_mm": LINE,
    "ground.road.number_pt": PT,
    "ground.road.number_halo_mm": HALO,
    "ground.road.number_every_mm": _num(20.0, 500.0),
    "ground.road.number_min_road_mm": _num(0.0, 200.0),
    "ground.roundabout.ring_mm": SYMBOL,
    "ground.roundabout.ring_edge_mm": LINE,
    "ground.roundabout.hole_mm": _num(0.1, 3.0),
    "ground.road.dual_sliver_mm": LINE,
    "ground.cliff.tooth_mm": SYMBOL,
    "ground.cliff.tooth_every_mm": GAP,
    "ground.junction.disc_mm": SYMBOL,
    "ground.junction.number_pt": PT,
    "ground.place.city_pt": PT,
    "ground.place.town_pt": PT,
    "ground.place.village_pt": PT,
    "ground.place.halo_mm": HALO,
    "ground.water_name.pt": PT,
    "ground.water_name.wrap_chars": _int(4, 40),
    "ground.water_name.char_mm": _num(0.3, 5.0),
    "ground.water_name.line_mm": _num(0.8, 10.0),
    "ground.water_name.halo_mm": HALO,
    "ground.sea_name.pt": PT,
    "ground.sea_name.max_spacing_pt": _num(0.0, 30.0),
    "ground.sea_name.char_mm": _num(0.5, 8.0),
    "ground.sea_name.mm_per_spacing_pt": _num(0.1, 1.0),
    "ground.sea_name.halo_mm": HALO,
    "ground.river_name.pt": PT,
    "ground.river_name.halo_mm": HALO,
    "ground.river_name.every_mm": _num(20.0, 500.0),
    "ground.landmark.symbol_mm": SYMBOL,
    "ground.landmark.diamond_mm": SYMBOL,
    "ground.landmark.services_mm": SYMBOL,
    "ground.landmark.services_letter_mm": SYMBOL,
    "ground.landmark.power_station_mm": SYMBOL,
    "ground.landmark.word_pt": PT,
    "ground.landmark.word_halo_mm": HALO,
    "ground.landmark.runway_mm": LINE,
    # ---- aeronautical
    **_many("air.colour", RGB, "civil government danger tmz_label disused unknown"),
    **_many("air.colour", RGBA, "tmz rmz atz surface_tint matz_fill wind_farm"),
    **_many("air.band_colour", RGBA, "a c d e"),
    **_many("air.label_colour", RGB, "a c d e"),
    "air.label.halo_mm": HALO,
    "air.cas.label_pt": PT,
    "air.cas.label_strip_mm": _num(0.5, 6.0),
    "air.cas.label_every_mm": _num(30.0, 500.0),
    "air.cas.edge_mm": LINE,
    "air.cas.dash_mm": _nums(2, 0.2, 20.0),
    "air.atz.dots_mm": _nums(2, 0.3, 10.0),
    "air.matz.dots_mm": _nums(2, 0.3, 10.0),
    "air.matz.label_pt": PT,
    "air.danger.label_pt": PT,
    "air.danger.edge_mm": _num(0.2, 3.0),
    "air.danger.notam_edge_mm": _num(0.2, 3.0),
    "air.danger.notam_dash_mm": _nums(2, 0.2, 20.0),
    "air.danger.hatch_spacing_mm": _num(0.3, 5.0),
    "air.danger.hatch_width_mm": LINE,
    "air.danger.hatch_alpha": _int(40, 255),
    "air.scallop_mm": SYMBOL,
    "air.parachute_area.edge_mm": LINE,
    "air.unknown.edge_mm": _num(0.3, 3.0),
    "air.unknown.dash_mm": _nums(2, 0.2, 20.0),
    "air.unknown.mark_mm": _num(1.0, 8.0),
    "air.wind_farm.edge_mm": LINE,
    "air.cable.width_mm": LINE,
    "air.obstacle.symbol_mm.turbine": _num(1.0, 12.0),
    "air.obstacle.symbol_mm.single": _num(1.0, 12.0),
    "air.obstacle.symbol_mm.multiple": _num(1.0, 12.0),
    "air.obstacle.symbol_mm.high": _num(1.0, 12.0),
    "air.obstacle.figure_pt": _num(5.0, 20.0),
    "air.obstacle.figures_box_mm": _nums(2, 2.0, 30.0),
    "air.obstacle.figures_gap_mm": _num(0.0, 3.0),
    "air.obstacle.figures_halo_mm": HALO,
    "air.runway.width_mm": LINE,
    "air.runway.edge_mm": LINE,
    "air.runway.off_field_width_mm": _num(0.2, 3.0),
    "air.runway.minor_width_mm": _num(0.2, 3.0),
    "air.field.fill_alpha": _int(0, 255),
    "air.field.edge_mm": LINE,
    "air.aerodrome.label_pt": PT,
    "air.aerodrome.disused_label_pt": PT,
    "air.aerodrome.label_gap_mm": _num(0.0, 10.0),
    "air.aerodrome.wrap_chars": _int(4, 40),
    "air.aerodrome.circle_mm": SYMBOL,
    "air.aerodrome.circle_edge_mm": LINE,
    "air.aerodrome.circle_fill_alpha": _int(0, 255),
    "air.heliport.circle_mm": SYMBOL,
    "air.heliport.edge_mm": LINE,
    "air.heliport.letter_mm": SYMBOL,
    "air.disused.circle_mm": SYMBOL,
    "air.disused.edge_mm": LINE,
    "air.site.label_pt": PT,
    "air.site.ring_width_mm": _num(0.2, 3.0),
    "air.site.glider_letter_mm": SYMBOL,
    "air.site.microlight_circle_mm": SYMBOL,
    "air.site.microlight_letter_mm": SYMBOL,
    "air.site.microlight_edge_mm": LINE,
    "air.site.hang_glider_mm": SYMBOL,
    "air.site.parachute_mm": SYMBOL,
    "air.vrp.marker_mm": SYMBOL,
    "air.vrp.line_mm": LINE,
    "air.vrp.name_pt": PT,
    "air.vrp.wrap_chars": _int(4, 40),
    "air.vrp.char_mm": _num(0.3, 5.0),
    "air.vrp.line_height_mm": _num(0.8, 10.0),
    "air.vrp.box_pad_mm": _nums(2, 0.0, 5.0),
    "air.vrp.tag_mm": _num(0.0, 5.0),
    "air.vrp.leader_mm": LINE,
    # ---- label placement
    "labels.placed_by_build": Spec("words"),
    "labels.cell_mm": _num(0.1, 1.0),
    "labels.frame_clear_mm": _num(0.0, 5.0),
    "labels.margin_mm": _num(0.0, 50.0),
    "labels.web_block_mm": _num(150.0, 1500.0),
    "labels.web_overlap_mm": _num(20.0, 150.0),
    **_many("labels.weights", _num(0.0, 100.0),
            "airspace symbol line built_up minor strip land label"),
    **_many("labels.reach", _num(0.0, 30.0), "symbol town village water"),
    "labels.distance_cost": _num(0.0, 20.0),
    "labels.order_cost": _num(0.0, 5.0),
    "labels.leader_min_mm": _num(0.0, 10.0),
    # ---- sheet layout
    "sheet.margin_mm": _num(6.0, 25.0),
    "sheet.strip_landscape_mm": _num(16.0, 60.0),
    "sheet.strip_portrait_mm": _num(19.0, 80.0),
    "sheet.title_pt": PT,
    "sheet.notice_pt": _num(5.0, 12.0),
    "sheet.note_pt": _num(5.0, 12.0),
    "sheet.frame_mm": LINE,
    "sheet.rule_mm": LINE,
    "sheet.check_inset_mm": _num(1.4, 15.0),
    "sheet.graticule.interval_minutes": _int(1, 60),
    "sheet.graticule.colour": RGBA,
    "sheet.graticule.width_mm": LINE,
    "sheet.graticule.figure_pt": _num(5.0, 12.0),
    "sheet.warning.colour": RGB,
    "sheet.warning.pt": _num(6.0, 14.0),
    "sheet.warning.max_lines": _int(4, 30),
    # ---- what is on the ground map (clutter rules)
    "rules.spot_heights.min_prominence_ft": _int(0, 2000),
    "rules.spot_heights.spacing_m": _num(0, 20000),
    "rules.places.village_min_buildings": _int(0, 1000),
    "rules.places.village_spacing_m": _num(0, 20000),
    "rules.places.building_radius_m": _num(50, 5000),
    "rules.built_up.join_buildings_m": _num(10, 500),
    "rules.built_up.min_area_m2": _num(0, 5e6),
    "rules.built_up.min_hole_m2": _num(0, 5e6),
    "rules.built_up.simplify_m": _num(0, 200),
    "rules.built_up.village_min_area_m2": _num(0, 5e6),
    "rules.built_up.village_min_buildings": _int(0, 1000),
    "rules.built_up.village_widen_m": _num(0, 300),
    "rules.built_up.town_area_m2": _num(0, 2e7),
    "rules.woods.join_gap_m": _num(0, 300),
    "rules.woods.min_area_m2": _num(0, 5e6),
    "rules.woods.min_hole_m2": _num(0, 5e6),
    "rules.woods.simplify_m": _num(0, 200),
    "rules.lakes.min_area_m2": _num(0, 5e6),
    "rules.lakes.min_hole_m2": _num(0, 5e6),
    "rules.lakes.simplify_m": _num(0, 200),
    "rules.lakes.name_min_area_m2": _num(0, 5e7),
    "rules.river_names.min_length_m": _num(0, 100000),
    "rules.coast.fill_creeks_m": _num(0, 60),
    "rules.coast.min_water_hole_m2": _num(0, 1e5),
    "rules.coast.simplify_m": _num(0, 60),
    "rules.coast.smoothing_passes": _int(0, 3),
    "rules.foreshore.min_area_m2": _num(0, 5e6),
    "rules.foreshore.simplify_m": _num(0, 200),
    "rules.roads.simplify_m": _num(0, 100),
    "rules.roads.named_road_min_m": _num(0, 20000),
    "rules.roundabouts.min_diameter_m": _num(0, 500),
    "rules.roundabouts.spacing_m": _num(0, 5000),
    "rules.disused_railways.gap_m": _num(0, 5000),
    "rules.disused_railways.min_extent_m": _num(0, 50000),
    "rules.cliffs.coast_reach_m": _num(0, 2000),
    "rules.cliffs.min_length_m": _num(0, 20000),
    "rules.cliffs.gap_m": _num(1, 5000),
    "rules.cliffs.simplify_m": _num(0, 200),
    "rules.power_stations.never_sources": Spec("words"),
    "rules.power_stations.min_output_mw": _num(0, 5000),
    "rules.power_stations.min_site_m2": _num(0, 1e7),
    "rules.bay_names.spacing_m": _num(0, 10000),
    "rules.bay_names.reach_m": _num(200, 10000),
    "rules.bay_names.max_overland_m": _num(0, 5000),
    "rules.bay_names.dry_share_tried": _nums(2, 0.0, 0.5),
    "rules.large_waters.min_extent_m": _num(1000, 100000),
    "rules.large_waters.min_width_m": _num(200, 20000),
    "rules.large_waters.name_share_of_line": _num(0.2, 1.0),
}


def _wrong(spec, v):
    """Why v does not fit spec, or "" if it does."""
    def number(x):
        return isinstance(x, (int, float)) and not isinstance(x, bool)
    span = f"from {spec.lo:g} to {spec.hi:g}"
    if spec.kind == "colour":
        ok = (isinstance(v, list) and len(v) == spec.n
              and all(isinstance(x, int) and not isinstance(x, bool) and 0 <= x <= 255
                      for x in v))
        return "" if ok else f"needs {spec.n} whole numbers from 0 to 255"
    if spec.kind in ("number", "whole"):
        if not number(v) or (spec.kind == "whole" and not isinstance(v, int)):
            return f"needs a {'whole ' if spec.kind == 'whole' else ''}number {span}"
        return "" if spec.lo <= v <= spec.hi else f"is out of range: it must be {span}"
    if spec.kind == "numbers":
        ok = (isinstance(v, list) and len(v) == spec.n
              and all(number(x) and spec.lo <= x <= spec.hi for x in v))
        return "" if ok else f"needs {spec.n} numbers {span}"
    ok = isinstance(v, list) and all(isinstance(x, str) for x in v)
    return "" if ok else "needs a list of words"


class _Strict(yaml.SafeLoader):
    """Refuses a name written twice, which plain YAML lets the second silently win."""


def _mapping(loader, node):
    seen = set()
    for key, _ in node.value:
        if key.value in seen:
            raise SettingsError(f"line {key.start_mark.line + 1}: '{key.value}' is "
                                "written twice")
        seen.add(key.value)
    return loader.construct_mapping(node)


_Strict.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)


def _flatten(tree, prefix=""):
    for k, v in tree.items():
        name = f"{prefix}{k}"
        if isinstance(v, dict):
            yield from _flatten(v, name + ".")
        else:
            yield name, v


def load(path=PATH):
    """{name: value} from the file, lists as tuples; SettingsError lists every fault."""
    try:
        tree = yaml.load(path.read_text(encoding="utf-8"), Loader=_Strict)
    except (OSError, yaml.YAMLError, SettingsError) as e:
        raise SettingsError(f"{path.name}: {e}") from e
    found = dict(_flatten(tree or {}))
    faults = [f"unknown setting '{n}'" for n in found if n not in DECLARED]
    faults += [f"missing setting '{n}'" for n in DECLARED if n not in found]
    faults += [f"'{n}' {why} (it is {found[n]!r})" for n, s in DECLARED.items()
               if n in found and (why := _wrong(s, found[n]))]
    if faults:
        raise SettingsError(f"{path.name}:\n  " + "\n  ".join(faults))
    return {n: tuple(v) if isinstance(v, list) else v for n, v in found.items()}


_values = None


def get(name):
    global _values
    if _values is None:
        _values = load()
    return _values[name]


def group(prefix):
    """{last part: value} of every setting directly under prefix, in declared order."""
    names = [n for n in DECLARED if n.startswith(prefix + ".")
             and "." not in n[len(prefix) + 1:]]
    if not names:
        raise KeyError(prefix)
    return {n[len(prefix) + 1:]: get(n) for n in names}
