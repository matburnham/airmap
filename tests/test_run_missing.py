"""A layer the sheet cannot be given is a sheet problem, not silence; regions found only on the
last pass are still reported (SAFETY_FIXES_2 fix 13)."""
from pathlib import Path
from types import SimpleNamespace as NS

from shapely.geometry import box

from airmap.build.area import sheet_area
from airmap.labels import run


class FakeScene:
    def __init__(self, *a):
        self.map = None

    def hard_boxes(self):
        return []

    def named_boxes(self):
        return []

    def weights(self):
        return {}


def test_a_missing_terrain_or_landmarks_file_is_a_sheet_problem(monkeypatch, tmp_path):
    monkeypatch.setattr(run, "Scene", FakeScene)
    monkeypatch.setattr(run.solve, "price", lambda *a, **k: None)
    monkeypatch.setattr(run.solve, "solve", lambda *a, **k: None)
    area = sheet_area("t", (50.85, -1.45), "a4", False, "t")
    placed = run.place_page(area, area.half_h, Path("none.gpkg"), tmp_path / "D.gpkg", [], [],
                            on=["spot", "landmark"], graticule_figures=False)
    assert [m["effect"] for m in placed.missing] == [
        "spot heights NOT PRINTED: no terrain built", "landmark names NOT PRINTED: no landmarks built"]
    from airmap.render.sheet_edges import Edges
    assert any("NOT PRINTED" in p["effect"] for p in Edges(placed).label_problems)


def test_a_region_found_unnamed_only_on_the_fifth_pass_is_reported(monkeypatch):
    regions = [({"label": f"R{i}", "name": f"R{i}", "cls": "D", "limits": "1000'-2000'", "layer": "cas"},
                box(10 * i, 0, 10 * i + 9, 9)) for i in range(5)]
    page = NS(frame=box(-200, -200, 400, 200), inside=None,
              rows=lambda aero, layer, crs: regions if layer == "cas_region" else [])
    calls = {"solve": 0}

    def solve(every):
        calls["solve"] += 1

    class Edge:           # one name along an edge, placed, which "names" regions
        kind, placed, overlap, extra, id = "cas_edge", True, False, [], "e0"
        weights = None

    monkeypatch.setattr(run.kinds, "edge_labels", lambda *a, **k: [Edge()])
    monkeypatch.setattr(run.kinds, "zone_labels", lambda *a, **k: [])
    monkeypatch.setattr(run.kinds, "area_label", lambda page, id, a, seen, tier, kind: NS(
        id=id, kind=kind, placed=False, overlap=False, extra=[], tier=tier, weights=None))
    monkeypatch.setattr(run.solve, "price", lambda *a, **k: None)
    monkeypatch.setattr(run.solve, "solve", solve)
    monkeypatch.setattr(run, "_shorten", lambda *a, **k: [])
    # one more region is found unnamed on each pass (those found earlier are named by then); the
    # last, region 4, is found on the fifth pass and the loop ends before it can be placed
    monkeypatch.setattr(run, "_named", lambda lab, regions: set(range(5)) - {calls["solve"] - 1})
    monkeypatch.setattr(run, "get", lambda key: 0.0 if key == "labels.frame_clear_mm" else 1.0)
    monkeypatch.setattr(run.kinds, "FLOOR_MM2", 10.0)
    monkeypatch.setattr(run.kinds, "SMALL_MM2", 1.0)
    labels, unnamed = run._airspace(page, FakeScene(), "aero", [], [])
    assert calls["solve"] == 5
    assert [a["label"] for a, _ in unnamed] == ["R4"]


# ---- SAFETY_FIXES_4 fix 2: each separate part of a region needs its own name

def _split_page(regions, frame):
    return NS(frame=frame, inside=None,
              rows=lambda aero, layer, crs: regions if layer == "cas_region" else [])


def _run_split(monkeypatch, regions, frame, edge_at):
    """_airspace on `regions`, with one placed edge label whose box is `edge_at` (named for real)."""
    class Edge:
        kind, placed, overlap, extra, id = "cas_edge", True, False, [], "e0"
        weights = None
        attrs = {"label": regions[0][0]["label"]}
        pick = NS(geom=box(*edge_at), box=edge_at, leader=None)
        chosen = None
    made = []
    monkeypatch.setattr(run.kinds, "edge_labels", lambda *a, **k: [Edge()])
    monkeypatch.setattr(run.kinds, "zone_labels", lambda *a, **k: [])
    monkeypatch.setattr(run.kinds, "area_label", lambda page, id, a, seen, tier, kind: made.append(id)
                        or NS(id=id, kind=kind, placed=room, overlap=False, extra=[], tier=tier,
                              weights=None, attrs=a, pick=NS(geom=seen, box=seen.bounds, leader=None), chosen=None))
    monkeypatch.setattr(run.solve, "price", lambda *a, **k: None)
    monkeypatch.setattr(run.solve, "solve", lambda every: [setattr(l, "chosen", l.pick) for l in every if hasattr(l, "pick")])
    monkeypatch.setattr(run, "_shorten", lambda *a, **k: [])
    monkeypatch.setattr(run, "get", lambda key: 0.0 if key == "labels.frame_clear_mm" else 1.0)
    monkeypatch.setattr(run.kinds, "FLOOR_MM2", 10.0)
    monkeypatch.setattr(run.kinds, "SMALL_MM2", 1.0)
    labels, unnamed = run._airspace(_split_page(regions, frame), FakeScene(), "aero", [], [])
    return made, unnamed


A = {"label": "A 2500'+", "name": "LONDON TMA 1", "cls": "A", "limits": "2500'+", "layer": "cas"}
room = True


def test_a_region_cut_by_the_frame_into_two_parts_names_the_part_with_no_edge_name(monkeypatch):
    # a U whose joining bar lies below the frame: two separate parts on the page, one edge name
    region = box(0, 0, 10, 30).union(box(40, 0, 50, 30)).union(box(0, 0, 50, 3))
    made, unnamed = _run_split(monkeypatch, [(A, region)], box(-5, 5, 60, 35), (1, 10, 9, 20))
    assert made == ["i0p1"]            # the second part is named inside; the first has its edge name
    assert unnamed == []


def test_a_part_with_no_room_for_a_name_is_one_warning(monkeypatch):
    global room
    room = False
    try:
        region = box(0, 0, 10, 30).union(box(40, 0, 50, 30)).union(box(0, 0, 50, 3))
        _, unnamed = _run_split(monkeypatch, [(A, region)], box(-5, 5, 60, 35), (1, 10, 9, 20))
        assert len(unnamed) == 1 and unnamed[0][0]["parts"] == 2
        from airmap.render import sheet
        w = sheet.unnamed_airspace(NS(label_problems=[], unnamed=unnamed))
        assert len(w) == 1 and "one of its 2 parts" in w[0]["problem"] and "NOT PRINTED" in w[0]["effect"]
    finally:
        room = True


def test_a_region_in_one_part_is_named_by_its_edge_name_as_before(monkeypatch):
    made, unnamed = _run_split(monkeypatch, [(A, box(0, 0, 20, 10))], box(-5, -5, 100, 35), (1, 1, 19, 9))
    assert made == [] and unnamed == []
