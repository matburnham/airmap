"""CAS tint banding on the snapped union (PLAN 2.4)."""
from itertools import combinations

from shapely.geometry import box

from airmap.aero import bands as B


def vol(label, geom, lower="1500", lower_ft=1500, name="TEST CTA 1"):
    cls = label.split(" ")[0]
    return ({"label": label, "classes": cls, "lower": lower, "lower_ft": lower_ft,
             "name": name}, geom)


W = B.WIDE_MM * B.M_PER_MM


def test_mismatched_shared_edge_is_not_a_level_change():
    """Neighbours whose shared edge differs by 8 m (separate densification) and have
    the same label: one region, no narrow band, no sliver."""
    cas = [vol("D 1500'+", box(0, 0, 10000, 10000)),
           vol("D 1500'+", box(10008, 0, 20000, 10000), name="TEST CTA 2")]
    union, regions = B.cas_regions(cas)
    assert len(B._polys(union)) == 1
    assert len(regions) == 1
    bands, level = B.cas_bands(union, regions)
    assert level.is_empty
    assert {a["kind"] for a, _ in bands} == {"wide"}


def test_level_change_band_lies_on_the_lower_side():
    """Organiser, 2026-12-04: the narrow band hints that the side it is on is lower."""
    cas = [vol("D 1500'+", box(0, 0, 10000, 10000)),
           vol("A 2500'+", box(9995, 0, 20000, 10000), lower="2500", lower_ft=2500)]
    union, regions = B.cas_regions(cas)
    assert len(regions) == 2
    bands, level = B.cas_bands(union, regions)
    assert abs(level.length - 10000) < 300
    narrow = {a["cls"]: g for a, g in bands if a["kind"] == "narrow"}
    assert set(narrow) == {"D"}
    nw = B.NARROW_MM * B.M_PER_MM
    assert abs(narrow["D"].bounds[0] - (10000 - nw)) < 30
    assert abs(narrow["D"].bounds[2] - 10000) < 30


def test_equal_bases_split_the_band():
    cas = [vol("D 1500'-3500'", box(0, 0, 10000, 10000)),
           vol("D 1500'+", box(10000, 0, 20000, 10000), name="TEST CTA 2")]
    union, regions = B.cas_regions(cas)
    bands, _ = B.cas_bands(union, regions)
    narrow = [g for a, g in bands if a["kind"] == "narrow"]
    assert len(narrow) == 2


def test_bands_are_disjoint_and_wide_band_follows_extremity():
    cas = [vol("D SFC-2000'", box(0, 0, 10000, 10000), lower="SFC", lower_ft=0),
           vol("D 2000'+", box(10000, 0, 20000, 10000), lower="2000", lower_ft=2000)]
    union, regions = B.cas_regions(cas)
    bands, _ = B.cas_bands(union, regions)
    for (_, a), (_, b) in combinations(bands, 2):
        assert a.intersection(b).area < 1.0
    wide = [g for a, g in bands if a["kind"] == "wide"]
    total = sum(g.area for g in wide)
    expect = 20000 * 10000 - (20000 - 2 * W) * (10000 - 2 * W)
    assert abs(total - expect) / expect < 0.01


def test_overlap_is_governed_by_the_lowest_base():
    """A CTA over part of a CTR: the CTR region keeps its whole footprint."""
    ctr = box(0, 0, 10000, 10000)
    cas = [vol("D 1500'+", box(5000, 0, 20000, 10000)),
           vol("D SFC+", ctr, lower="SFC", lower_ft=0, name="TEST CTR")]
    _, regions = B.cas_regions(cas)
    by = {a["label"]: r for a, r in regions}
    assert abs(by["D SFC+"].area - ctr.area) < 1e3
    assert abs(by["D 1500'+"].area - 10000 * 10000) < 1e3


def test_same_label_far_apart_keeps_each_name():
    cas = [vol("D 1500'+", box(0, 0, 10000, 10000), name="ALPHA CTA 1"),
           vol("D 1500'+", box(50000, 0, 60000, 10000), name="BRAVO CTA 2")]
    _, regions = B.cas_regions(cas)
    assert sorted(B.short_name(a["name"]) for a, _ in regions) == ["ALPHA CTA", "BRAVO CTA"]


def test_label_line_runs_along_the_wide_band():
    cas = [vol("D 1500'+", box(0, 0, 20000, 20000))]
    union, regions = B.cas_regions(cas)
    lines, points = B.cas_label_lines(union, regions)
    assert len(lines) == 4 and not points          # one per side of the square
    line = lines[0][1]
    assert abs(union.exterior.distance(line.interpolate(0.3, normalized=True))
               - B.LABEL_INSET_MM * B.M_PER_MM) < 50


def test_short_names():
    assert B.short_name("SOLENT CTA 2") == "SOLENT CTA"
    assert B.short_name("LONDON TMA 14") == "LTMA"
    assert B.short_name("MANCHESTER TMA 1") == "MANCHESTER TMA"
    assert B.short_name("SCOTTISH TMA") == "SCOTTISH TMA"
    assert B.short_name("CHANNEL ISLANDS TMA NORTH") == "CHANNEL ISLANDS TMA NORTH"
    assert B.short_name("BRISTOL CTR") == "BRISTOL CTR"


def test_prd_hatching_not_doubled_where_areas_meet():
    from shapely.geometry import Point
    from shapely.ops import unary_union
    a, b = box(0, 0, 10000, 10000), box(10000, 0, 20000, 10000)
    band = unary_union([g for _, g in B.prd_bands([a, b])])
    assert not band.intersects(Point(10000, 5000).buffer(100))   # shared edge: none
    assert band.intersects(Point(100, 5000))                     # outer edge kept


def test_prd_nested_area_keeps_its_band():
    from shapely.geometry import Point
    from shapely.ops import unary_union
    big, small = box(0, 0, 20000, 20000), box(5000, 5000, 9000, 9000)
    band = unary_union([g for _, g in B.prd_bands([big, small])])
    assert band.intersects(Point(5100, 7000))


def test_label_lines_split_at_corners():
    from shapely.geometry import LineString
    ring = LineString([(0, 0), (20000, 0), (20000, 20000), (0, 20000), (0, 0)])
    parts = B.split_at_corners(LineString([(x, y) for x, y in
                                           ring.segmentize(500).coords]))
    assert len(parts) == 4 and all(abs(p.length - 20000) < 700 for p in parts)


def test_labels_only_on_the_shaded_side_of_a_level_change():
    """Organiser, round 4: names are on the inside edge only."""
    cas = [vol("D 1500'+", box(0, 0, 20000, 20000)),
           vol("A 2500'+", box(20000, 0, 40000, 20000), lower="2500", lower_ft=2500)]
    union, regions = B.cas_regions(cas)
    lines, _ = B.cas_label_lines(union, regions)
    by = {}
    for a, l in lines:
        by.setdefault(a["cls"], []).append(l)
    along = lambda ls, x: [l for l in ls if abs(l.centroid.x - x) < 1500]
    assert along(by["D"], 20000)            # lower base: shaded, so labelled
    assert not along(by["A"], 20000)        # the other side of the same line is not
    assert len(by["D"]) == 4 and len(by["A"]) == 3


def test_equal_bases_label_both_sides():
    cas = [vol("D 1500'-3500'", box(0, 0, 20000, 20000)),
           vol("D 1500'+", box(20000, 0, 40000, 20000), name="TEST CTA 2")]
    union, regions = B.cas_regions(cas)
    lines, _ = B.cas_label_lines(union, regions)
    assert len([l for _, l in lines if abs(l.centroid.x - 20000) < 1500]) == 2


def test_label_lines_read_left_to_right_and_down_steep_lines():
    from shapely.geometry import LineString
    east, = B.orient(LineString([(20000, 0), (0, 0)]))
    assert east.coords[0][0] < east.coords[-1][0]
    for pts in ([(0, 0), (500, 20000)], [(500, 0), (0, 20000)], [(0, 20000), (500, 0)]):
        down, = B.orient(LineString(pts))
        assert down.coords[0][1] > down.coords[-1][1]


def test_a_circle_is_cut_into_two_reading_directions():
    from shapely.geometry import Point
    ring = Point(0, 0).buffer(10000, quad_segs=90).exterior
    parts = B.orient(ring)
    assert len(parts) == 2
    assert abs(sum(p.length for p in parts) - ring.length) < 100


def test_solid_areas_are_hatched_all_over():
    from shapely.geometry import box
    from shapely.ops import unary_union
    small = box(0, 0, 4000, 4000)
    band = unary_union([g for _, g in B.prd_bands([], [small])])
    assert abs(band.area - small.area) < 1e4


def test_adjoining_atzs_keep_the_line_between_them_dotted_once():
    """Lee-on-Solent and Fleetlands: the straight line between them stays, and no two
    dots overlap (organiser, after round 7)."""
    areas = [box(0, 0, 5000, 5000), box(5008, 0, 10000, 5000)]     # edges 8 m apart
    pieces = B.outline_pieces(areas)
    assert abs(sum(p.length for p in pieces) - 35000) < 200        # shared side once
    dots = B.dot_positions(pieces, 725.0, 540.0)
    middle = [d for d in dots if 4900 < d.x < 5100]
    assert len(middle) >= 7                                          # the line is there
    assert min(p.distance(q) for p, q in combinations(dots, 2)) >= 540.0


def test_overlapping_atzs_keep_both_outlines_without_overlapping_dots():
    areas = [box(0, 0, 5000, 5000), box(3000, 2000, 8000, 7000)]
    dots = B.dot_positions(B.outline_pieces(areas), 725.0, 540.0)
    assert any(abs(d.x - 3000) < 1 and 2500 < d.y < 4500 for d in dots)  # inside the first
    assert any(abs(d.x - 5000) < 1 and 2500 < d.y < 4500 for d in dots)
    assert min(p.distance(q) for p, q in combinations(dots, 2)) >= 540.0
    assert B.dot_positions(B.outline_pieces([]), 725.0, 540.0) == []


def test_a_shared_boundary_is_drawn_once_in_the_stricter_class():
    cas = [vol("D 1500'+", box(0, 0, 10000, 10000)),
           vol("A 2500'+", box(10000, 0, 20000, 10000), lower="2500", lower_ft=2500)]
    _, regions = B.cas_regions(cas)
    length = {}
    for cls, line in B.cas_edges(regions):
        length[cls] = length.get(cls, 0) + line.length
    assert abs(length["A"] - 40000) < 500
    assert abs(length["D"] - 30000) < 500
