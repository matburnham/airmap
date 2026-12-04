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
    cb.add_argument("--cand", action="append", help="A, B or C (default all)")
    cb.add_argument("--skip-terrain", action="store_true")
    cb.set_defaults(func=cmd_compare_build)
    ab = sub.add_parser("aero-build", help="Phase 2: build/aero/aero.gpkg and report.md")
    ab.set_defaults(func=cmd_aero_build)
    a = p.parse_args(argv)
    try:
        a.func(a)
    except FetchError as e:
        print(f"fetch failed: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
