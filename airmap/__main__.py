"""Command line: python3 -m airmap <command> (run inside the toolchain; see bin/airmap)."""
import argparse
import sys
from datetime import date

from airmap.fetch.common import FetchError


def cmd_fetch(a):
    from airmap.fetch import nats, os_open, osm
    srcs = a.only or ["nats", "os", "osm"]
    on = date.fromisoformat(a.date) if a.date else date.today()
    airac = date.fromisoformat(a.airac) if a.airac else None
    if "nats" in srcs:
        nats.fetch(on, a.cache, airac)
    if "os" in srcs:
        os_open.fetch(a.cache, a.os_products)
    if "osm" in srcs:
        osm.fetch(a.cache, keep_full=not a.drop_osm_full)


def cmd_reference(a):
    from airmap.reference import mapwarper
    for p in mapwarper.fetch(a.squares, force=a.force):
        print(p)


def cmd_compare_build(a):
    from airmap.build import compare
    compare.build(a.squares, a.cand, a.skip_terrain)


def cmd_aero_build(a):
    from airmap.aero import build
    build.run()


def cmd_sheet(a):
    from airmap.build import compare
    from airmap.build.area import sheet_area
    from airmap.render import sheet
    area = sheet_area(a.name, a.centre, a.paper, a.portrait, a.title)
    compare.build_area(area, ["D", "L"], a.skip_terrain)
    print(sheet.render(area, a.paper, a.portrait))


def cmd_tiles(a):
    from airmap.web import tiles
    print(tiles.make(a.name, a.bbox, a.skip_build, a.skip_terrain))


def bbox(text):
    w, s, e, n = (float(v) for v in text.split(","))
    if not (-8.7 <= w < e <= 1.9 and 49.8 <= s < n <= 61.0):
        raise argparse.ArgumentTypeError(f"{text}: not a box in Great Britain (west,south,east,north)")
    return w, s, e, n


def centre(text):
    lat, lon = (float(v) for v in text.split(","))
    if not (49.8 <= lat <= 61.0 and -8.7 <= lon <= 1.9):
        raise argparse.ArgumentTypeError(f"{text}: not in Great Britain (latitude,longitude)")
    return lat, lon


def main(argv=None):
    p = argparse.ArgumentParser(prog="airmap")
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch", help="download sources and record data/manifest.json")
    f.add_argument("--airac", help="AIRAC date to fetch (default: effective on --date)")
    f.add_argument("--date", help="build date (default today)")
    f.add_argument("--cache", action="append", help="directory of local copies (repeatable)")
    f.add_argument("--only", action="append", choices=["nats", "os", "osm"])
    f.add_argument("--os-products", nargs="+", help="subset of OS products")
    f.add_argument("--drop-osm-full", action="store_true",
                   help="delete the full OSM extract after filtering")
    f.set_defaults(func=cmd_fetch)
    r = sub.add_parser("reference", help="fetch CAA chart reference squares (local only)")
    r.add_argument("squares", nargs="*", help="square ids (default all)")
    r.add_argument("--force", action="store_true")
    r.set_defaults(func=cmd_reference)
    cb = sub.add_parser("compare-build", help="Phase 1: build candidate base maps for squares")
    cb.add_argument("squares", nargs="*")
    cb.add_argument("--cand", action="append", help="A or D (default all), or L for the landmarks")
    cb.add_argument("--skip-terrain", action="store_true")
    cb.set_defaults(func=cmd_compare_build)
    ab = sub.add_parser("aero-build", help="Phase 2: build/aero/aero.gpkg and report.md")
    ab.set_defaults(func=cmd_aero_build)
    sh = sub.add_parser("sheet", help="a full sheet at 1:250,000 (after aero-build)")
    sh.add_argument("--centre", required=True, type=centre, help="latitude,longitude")
    sh.add_argument("--paper", choices=["a4", "a3"], default="a4")
    sh.add_argument("--portrait", action="store_true")
    sh.add_argument("--name", default="sheet", help="file name (build/sheet/<name>.pdf)")
    sh.add_argument("--title", help="printed title (default the name)")
    sh.add_argument("--skip-terrain", action="store_true",
                    help="reuse the relief of an earlier run with the same name and area")
    sh.set_defaults(func=cmd_sheet)
    tl = sub.add_parser("tiles", help="web tiles and viewer of an area (after aero-build)")
    tl.add_argument("--bbox", required=True, type=bbox,
                    help="west,south,east,north in degrees (write --bbox=-2.2,...)")
    tl.add_argument("--name", default="area", help="folder name (build/web/<name>/)")
    tl.add_argument("--skip-build", action="store_true",
                    help="redraw from the ground map of an earlier run with this name and area")
    tl.add_argument("--skip-terrain", action="store_true",
                    help="reuse the relief of an earlier run with the same name and area")
    tl.set_defaults(func=cmd_tiles)
    a = p.parse_args(argv)
    try:
        a.func(a)
    except FetchError as e:
        print(f"fetch failed: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
