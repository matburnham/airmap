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
