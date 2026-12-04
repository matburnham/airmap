"""OpenStreetMap: Geofabrik UK extract, filtered to landmark and runway tags (PLAN 4.3).

Geofabrik no longer publishes a Great Britain extract; the UK one is used and
clipped to GB in the build. The newest dated file (united-kingdom-YYMMDD) is taken,
for a reproducible version, and checked against its .md5.
"""
import re
import subprocess

from airmap.paths import CACHE, SRC
from airmap.fetch.common import (FetchError, download, get_text, log, record,
                                 session, ensure_space)

REGION = "https://download.geofabrik.de/europe/united-kingdom.html"
BASE = "https://download.geofabrik.de/europe/united-kingdom/"

# Candidate tags for 6.1 landmarks and 6.4 runways; refined in Phase 1 spot checks.
FILTERS = [
    "nwr/man_made=lighthouse,windmill,geoglyph,mineshaft",
    "nwr/historic=archaeological_site,hillfort,monument,windmill",
    "nwr/leisure=track", "nwr/sport=horse_racing", "nwr/landuse=racecourse",
    "nwr/power=plant",
    "nwr/aeroway=runway,aerodrome,airstrip",
    "nwr/natural=cliff",
    "nwr/highway=services",  # motorway service areas
    "w/railway=abandoned,disused,dismantled",
]


def fetch(cache_dirs=None, keep_full=True):
    s = session()
    names = sorted(set(re.findall(r"united-kingdom-(\d{6})\.osm\.pbf\b", get_text(REGION, s))))
    if not names:
        raise FetchError("no dated UK extract listed on Geofabrik")
    stamp = names[-1]
    name = f"united-kingdom-{stamp}.osm.pbf"
    md5 = get_text(BASE + name + ".md5", s).split()[0]
    log(f"osm: {name}")
    full = CACHE / "osm" / name
    download(BASE + name, full, md5=md5, s=s)
    out = SRC / "osm" / f"landmarks-{stamp}.osm.pbf"
    out.parent.mkdir(parents=True, exist_ok=True)
    ensure_space(out.parent, 500 * 1024**2)
    log(f"  filtering tags -> {out.name}")
    subprocess.run(["osmium", "tags-filter", "--overwrite", "-o", str(out), str(full), *FILTERS],
                   check=True)
    ts = subprocess.run(["osmium", "fileinfo", "-g", "header.option.osmosis_replication_timestamp",
                         str(full)], capture_output=True, text=True).stdout.strip()
    record("osm", {"url": BASE + name, "md5": md5, "data_timestamp": ts,
                   "extract": str(out.relative_to(SRC.parent)), "filters": FILTERS,
                   "full_kept": keep_full})
    if not keep_full:
        full.unlink()
