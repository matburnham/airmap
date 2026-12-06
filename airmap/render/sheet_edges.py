"""What a sheet needs from the placer: its labels, written beside the sheet (PLAN 7.5).

The aero build places nothing for a sheet: `labels.run.place_page` chooses where each name
goes for the sheet's own frame, and this writes the layers QGIS draws (docs/LABELS.md).
"""
from pyproj import Transformer
from shapely.ops import transform

from airmap.aero import bands
from airmap.build.gio import read, write
from airmap.labels import run
from airmap.labels.write import report, write_json, write_layers
from airmap.settings import get

# The kinds a sheet cannot be built without: the old placement code is gone (LABELS.md step 10)
REQUIRED = ("vrp", "town", "airspace")

VRP_SCHEMA = {"name": str, "aerodrome": str, "named": bool, "label": str, "dx": float,
              "top": float, "w": float, "h": float}


def build(area, half_h, keep_clear, aero, places, out, graticule=True):
    """Place the labels of a sheet and write them, the VRPs and keep_clear to the GeoPackage
    `out`. half_h: half the height of the map shown, metres; keep_clear: polygons on the map
    (sheet metres) that names and boxes must not go under; places: the ground map's GeoPackage;
    graticule: whether the layout prints graticule figures that labels must keep off."""
    on = get("labels.placed_by_build")
    missing = [k for k in REQUIRED if k not in on]
    if missing:
        raise RuntimeError(f"settings labels.placed_by_build must hold {', '.join(REQUIRED)}: "
                           f"a sheet's {', '.join(missing)} are placed by the build only")
    to_ll = Transformer.from_crs(area.proj, "EPSG:4326", always_xy=True).transform
    rows_ll = list(read(aero, "vrp", area.bounds(4326, pad=10000)))
    placed = run.place_page(area, half_h, aero, places, keep_clear, rows_ll,
                            graticule_figures=graticule)
    write(out, "vrp", "Point", 4326, placed.vrps, VRP_SCHEMA)
    write(out, "vrp_leader", "Line", 4326, placed.leaders, {"name": str})
    write_layers(placed.page, placed.labels, out, placed.colours)
    write_json(str(out).replace("_edges.gpkg", "_labels.json"),
               {**report(placed.labels), "map_mm": [2 * placed.page.half_w, 2 * placed.page.half_h]})
    write(out, "keep_clear", "Polygon", 4326,
          [({}, transform(to_ll, k.segmentize(5000))) for k in keep_clear], {})
    return Edges(placed)


def tier1_problems(labels):
    """Sheet warnings (docs/LABELS.md step 8) for the tier 1 labels the placer could not keep clear
    of others or could not place. Airspace names are reported by `unnamed`."""
    skip = ("cas_edge", "cas_inner", "cas_stacked")
    out = []
    for lab in labels:
        if lab.tier != 1 or lab.kind in skip:
            continue
        text = lab.text.replace("\n", " ").strip()
        if not lab.placed:
            problem, effect = "its label could not be placed", f"'{text}' is not printed on this sheet"
        elif lab.overlap:
            problem, effect = "its label overlaps another", f"'{text}' may be hard to read"
        else:
            continue
        out.append({"source": "sheet", "item": text or lab.id, "problem": problem,
                    "effect": effect, "bbox": None})
    return out


class Edges:
    """What `build` placed: the airspace left without a name and the tier 1 problems."""

    def __init__(self, placed):
        self.unnamed = placed.unnamed
        self.label_problems = tier1_problems(placed.labels)
