"""A changed shape warns (SAFETY_FIXES_2, fix 2): arcs written another way, repaired rings,
areas against the cycle that was checked."""
import copy
import json

import pytest

from airmap.aero import aixm, sanity, shapes
from airmap.aero import build as B
from airmap.issues import Issues, incomplete


def _get(name):
    return next(a for a in aixm.parse() if a.name.strip() == name)


@pytest.fixture(scope="module")
def lee():
    return _get("LEE-ON-SOLENT ATZ")


@pytest.fixture(scope="module")
def solent():
    return _get("SOLENT CTA 2")


def _with(a, **changes):
    return aixm.Airspace(**{**a.__dict__, **changes})


def _layer(monkeypatch, *airspaces, reference=None):
    monkeypatch.setattr(aixm, "parse", lambda *a, **k: iter(airspaces))
    issues, report = Issues(), {}
    if reference is None:       # the record, kept to the airspace drawn here
        reference = shapes.load()
        reference = {**reference, "areas": {a.uuid: reference["areas"][a.uuid]
                                            for a in airspaces if a.uuid in reference["areas"]}}
    rows = B.airspace_layer(report, issues, reference=reference)
    return rows, issues, report


def _only(*airspaces):
    ref = shapes.load()
    return {**ref, "areas": {a.uuid: ref["areas"][a.uuid] for a in airspaces}}


def _wrong(issues, name):
    return [i for i in issues.items if i.item == name and "SHAPE MAY BE WRONG" in i.effect]


def test_an_arc_written_another_way_round_warns(monkeypatch, lee):
    segs = copy.deepcopy(lee.segments)
    arc = next(s for s in segs if s.kind == "arc" and s.end < 0)
    arc.end %= 360                       # 20.6 to -247.1 becomes 20.6 to 112.9: another shape
    rows, issues, _ = _layer(monkeypatch, _with(lee, segments=segs))
    assert _wrong(issues, "LEE-ON-SOLENT ATZ")


def test_the_same_airspace_untouched_does_not(monkeypatch, lee):
    rows, issues, _ = _layer(monkeypatch, lee)
    assert not issues.items


def test_a_ring_that_crosses_itself_warns_of_the_part_left_out(monkeypatch, solent):
    segs = copy.deepcopy(solent.segments)
    g = next(s for s in segs if s.kind == "geodesic" and len(s.vertices) >= 5)
    g.vertices[1], g.vertices[3] = g.vertices[3], g.vertices[1]
    _, issues, _ = _layer(monkeypatch, _with(solent, segments=segs))
    assert any("outline crosses itself" in i.problem and "SHAPE MAY BE WRONG" in i.effect
               for i in issues.items)


def test_a_tiny_repair_does_not_warn(monkeypatch):
    sho = [a for a in aixm.parse() if a.name.strip() == "SHOEBURYNESS"]
    _, issues, report = _layer(monkeypatch, *sho)
    assert report["airspace"]["repaired_polygons"]
    assert not any("crosses itself" in i.problem for i in issues.items)


def test_an_area_against_the_checked_cycle(monkeypatch, lee):
    ref = {"checked": "2020-01-01", "areas": {lee.uuid: {"name": "x", "km2": 10.0,
                                                          "bbox": [-5, 50, -4, 51]}}}
    _, issues, _ = _layer(monkeypatch, lee, reference=ref)
    (i,) = _wrong(issues, "LEE-ON-SOLENT ATZ")
    assert "in the cycle checked on 2020-01-01" in i.problem
    assert i.bbox[0] == -5 and i.bbox[3] == 51          # the old bounds are in its place


def test_the_recorded_file_matches_the_data():
    ref = shapes.load()
    assert ref["checked"] == sanity.CHECKED and len(ref["areas"]) > 500


def test_long_arcs_are_counted_and_a_difference_warns_but_does_not_stop(monkeypatch, lee):
    _, _, report = _layer(monkeypatch, lee)
    assert report["long_arcs"] == 1                       # the -247.1° arc
    issues = Issues()
    sanity.counts({sanity.LONG_ARCS: 41}, issues)
    assert len(issues) == 1
    sanity.counts({sanity.LONG_ARCS: 0}, Issues())        # never raises


def test_no_record_of_the_checked_cycle_stops_the_build():
    from airmap.aero import sanity
    from airmap.issues import Issues
    with pytest.raises(sanity.SourceError, match="airspace_areas.json"):
        B.airspace_layer({}, Issues(), reference={})


def test_a_missing_file_stops_the_build(monkeypatch):
    from airmap.aero import sanity, shapes
    from airmap.issues import Issues
    monkeypatch.setattr(shapes, "load", lambda: None)
    with pytest.raises(sanity.SourceError):
        B.airspace_layer({}, Issues())


def _ref_with_bbox_moved(lee, dlon):
    ref = copy.deepcopy(shapes.load())
    ref["areas"] = {lee.uuid: ref["areas"][lee.uuid]}
    b = ref["areas"][lee.uuid]["bbox"]
    ref["areas"][lee.uuid]["bbox"] = [b[0] + dlon, b[1], b[2] + dlon, b[3]]
    return ref


def test_an_airspace_moved_whole_warns_with_both_places(monkeypatch, lee):
    _, issues, _ = _layer(monkeypatch, lee, reference=_ref_with_bbox_moved(lee, -0.03))   # ~2 km
    (i,) = _wrong(issues, "LEE-ON-SOLENT ATZ")
    assert "outline moved" in i.problem and "m from the cycle checked" in i.problem
    now = next(p for _, p in _layer(monkeypatch, lee)[0]).bounds
    assert i.bbox[0] < now[0] - 0.02 and i.bbox[2] >= now[2]       # covers both places


def test_a_small_move_or_none_does_not_warn(monkeypatch, lee):
    _, issues, _ = _layer(monkeypatch, lee, reference=_ref_with_bbox_moved(lee, 0.0028))   # ~200 m
    assert not issues.items
    _, issues, _ = _layer(monkeypatch, lee)
    assert not issues.items


# ---- by name, and airspace no longer drawn (SAFETY_FIXES_3 fix 11)

def _renamed_uuid(a):
    return _with(a, uuid="00000000-new-uuid")


def test_a_new_uuid_with_the_shape_untouched_is_matched_by_name(monkeypatch, lee):
    _, issues, _ = _layer(monkeypatch, _renamed_uuid(lee),
                          reference=_only(lee))
    (i,) = issues.items
    assert i.problem.startswith("1 airspaces matched by name") and i.bbox is None
    assert i.effect == "checked by name" and not incomplete(i.effect)


def test_a_new_uuid_with_an_arc_reversed_is_named_for_its_area(monkeypatch, lee):
    segs = copy.deepcopy(lee.segments)
    arc = next(s for s in segs if s.kind == "arc" and s.end < 0)
    arc.end %= 360
    _, issues, _ = _layer(monkeypatch, _with(_renamed_uuid(lee), segments=segs),
                          reference=_only(lee))
    assert _wrong(issues, "LEE-ON-SOLENT ATZ")


def test_a_new_name_and_uuid_is_not_in_the_cycle_and_incomplete(monkeypatch, lee):
    _, issues, _ = _layer(monkeypatch, _with(_renamed_uuid(lee), name="BRAND NEW ATZ"),
                          reference=_only(lee))
    (new,) = [i for i in issues.items if i.item == "BRAND NEW ATZ"]
    assert "not in the cycle checked on" in new.problem and incomplete(new.effect)
    (gone,) = [i for i in issues.items if i.item == "LEE-ON-SOLENT ATZ"]
    assert "not drawn now" in gone.problem and "MAY BE MISSING" in gone.effect
    assert gone.bbox == tuple(shapes.load()["areas"][lee.uuid]["bbox"])


def test_a_recorded_airspace_removed_from_the_parse_is_named(monkeypatch, lee, solent):
    ref = {**shapes.load(), "areas": {u: shapes.load()["areas"][u] for u in (lee.uuid, solent.uuid)}}
    _, issues, _ = _layer(monkeypatch, lee, reference=ref)
    (i,) = issues.items
    assert i.item == "SOLENT CTA 2" and "not drawn now" in i.problem and incomplete(i.effect)


# ---- limits against the record (SAFETY_FIXES_3 fix 13)

def test_a_limit_changed_since_the_checked_cycle_is_named(monkeypatch, solent):
    _, issues, _ = _layer(monkeypatch, _with(solent, lower=aixm.Limit(2500, "FT", "MSL")),
                          reference=_only(solent))
    (i,) = [i for i in issues.items if "SOLENT CTA 2" in i.item]
    assert "limits 2500-" in i.problem and "LIMITS MAY BE WRONG" in i.effect and incomplete(i.effect)


def test_an_airspace_with_its_recorded_limits_is_not_named(monkeypatch, solent):
    _, issues, _ = _layer(monkeypatch, solent)
    assert not issues.items


def test_a_flight_level_in_feet_gets_both_warnings_in_one_item(monkeypatch):
    cta = next(a for a in aixm.parse() if a.name.strip() == "PORTSMOUTH CTA 6")
    _, issues, _ = _layer(monkeypatch, _with(cta, lower=aixm.Limit(55, "FT", "MSL")))
    (i,) = issues.items
    assert "flight level written in feet" in i.problem and "limits 55-" in i.problem


# ---- SAFETY_FIXES_4 fix 6: a record that is missing, unreadable or old stops the build

@pytest.mark.parametrize("loader,attr", [("load", "FILE"), ("load_vrps", "VRP_FILE")])
def test_a_missing_or_unreadable_record_stops(monkeypatch, tmp_path, loader, attr):
    from airmap.aero import sanity
    f = tmp_path / "r.json"
    monkeypatch.setattr(shapes, attr, f)
    with pytest.raises(sanity.SourceError, match="missing or unreadable"):
        getattr(shapes, loader)()
    f.write_text("{not json")
    with pytest.raises(sanity.SourceError, match="missing or unreadable"):
        getattr(shapes, loader)()


def test_areas_in_the_older_form_stop(monkeypatch, tmp_path):
    from airmap.aero import sanity
    good = json.loads(shapes.FILE.read_text())
    for key in shapes.AREA_KEYS:
        d = copy.deepcopy(good)
        del d["areas"][next(iter(d["areas"]))][key]
        f = tmp_path / f"{key}.json"
        f.write_text(json.dumps(d))
        monkeypatch.setattr(shapes, "FILE", f)
        with pytest.raises(sanity.SourceError, match="older form"):
            shapes.load()


def test_a_vrp_record_with_a_bad_position_stops(monkeypatch, tmp_path):
    from airmap.aero import sanity
    f = tmp_path / "v.json"
    f.write_text(json.dumps({"checked": "x", "positions": {"A": [1.0]}}))
    monkeypatch.setattr(shapes, "VRP_FILE", f)
    with pytest.raises(sanity.SourceError, match="older form"):
        shapes.load_vrps()


@pytest.mark.parametrize("loader,attr,top", [("load", "FILE", "areas"),
                                             ("load_vrps", "VRP_FILE", "positions")])
def test_an_empty_record_stops(monkeypatch, tmp_path, loader, attr, top):
    """Task B run 5, finding 2: an empty VRP record turned the position check off silently."""
    from airmap.aero import sanity
    f = tmp_path / "r.json"
    f.write_text(json.dumps({"checked": "2026-09-03", top: {}}))
    monkeypatch.setattr(shapes, attr, f)
    with pytest.raises(sanity.SourceError, match="is empty"):
        getattr(shapes, loader)()


def test_the_committed_records_load():
    assert shapes.load()["areas"] and shapes.load_vrps()["positions"]
