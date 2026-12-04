"""Ordnance Survey open products via the OS Downloads API (PLAN 4.2). No key needed.

Each product: download the GB zip (md5 checked against the listing), unpack, delete
the zip unless it is read in place (Terrain 50 is read through /vsizip/).

With --cache, a cached zip of the same name is used even when its md5 differs from
the current listing (e.g. an older release); the manifest marks it stale. Members
already unpacked beside the cached zip (same name and size) are hard-linked rather
than unpacked again.
"""
from pathlib import Path

from airmap.paths import CACHE, SRC
from airmap.fetch.common import (FetchError, download, file_hash, find_in_cache,
                                 link_or_copy, load_manifest, log, record, session,
                                 unzip)
import zipfile

API = "https://api.os.uk/downloads/v1/products/{p}/downloads"

# key -> (API product id, format, subformat or None, keep zip and read in place?)
PRODUCTS = {
    "OpenZoomstack": ("OpenZoomstack", "GeoPackage", None, False),
    "VectorMapDistrict": ("VectorMapDistrict", "GeoPackage", None, False),
    "OpenRoads": ("OpenRoads", "GeoPackage", None, False),
    "OpenRivers": ("OpenRivers", "GeoPackage", None, False),
    "OpenNames": ("OpenNames", "GeoPackage", None, False),
    "Terrain50": ("Terrain50", "ASCII Grid and GML (Grid)", None, True),
    "Terrain50Vector": ("Terrain50", "GeoPackage", None, False),  # contours, spot heights?
    "250kScaleColourRaster": ("250kScaleColourRaster", "TIFF-LZW", None, False),
}


def listing(key, s):
    product, fmt, sub, _ = PRODUCTS[key]
    r = s.get(API.format(p=product), timeout=60)
    r.raise_for_status()
    for d in r.json():
        if d["area"] == "GB" and d["format"] == fmt and d.get("subformat") in (sub, None, ""):
            return d
    raise FetchError(f"{product}: no GB {fmt} download listed")


def fetch_product(product, cache_dirs, s):
    item = listing(product, s)
    name, size, md5, url = item["fileName"], item["size"], item["md5"], item["url"]
    keep_zip = PRODUCTS[product][3]
    key = f"os_{product}"
    out = SRC / "os" / product
    zpath = CACHE / "os" / name
    prev = load_manifest()["sources"].get(key)
    if prev and prev.get("md5") == md5 and (zpath.exists() if keep_zip else out.exists()):
        log(f"{key}: up to date ({name})")
        return
    log(f"{key}: {name} ({size / 1e9:.2f} GB)")

    stale = False
    used_md5 = md5
    cached = find_in_cache(cache_dirs, name)
    if cached and not (zpath.exists() and zpath.stat().st_size == size):
        log(f"  checking cached {cached}")
        if cached.stat().st_size == size and file_hash(cached, "md5") == md5:
            link_or_copy(cached, zpath)
        else:
            log("  cached copy is a different release: downloading the current one")
            cached = None
    if not (zpath.exists() and zpath.stat().st_size == size):
        try:
            download(url, zpath, size=size, md5=md5, s=s)
        except Exception as e:
            fallback = find_in_cache(cache_dirs, name)
            if not fallback:
                raise
            log(f"  download failed ({e}): using older cached {fallback}, marked stale")
            used_md5, stale, cached = file_hash(fallback, "md5"), True, fallback
            link_or_copy(fallback, zpath)

    unpacked = []
    if not keep_zip:
        with zipfile.ZipFile(zpath) as z:
            members = [i for i in z.infolist() if not i.is_dir()]
        todo = []
        for i in members:
            sib = cached.parent / Path(i.filename).name if cached else None
            if sib and sib.exists() and sib.stat().st_size == i.file_size:
                log(f"  linking already-unpacked {sib.name}")
                unpacked.append(link_or_copy(sib, out / i.filename))
            else:
                todo.append(i.filename)
        if todo:
            want = set(todo)
            unpacked += unzip(zpath, out, members=lambda n: n in want)
        zpath.unlink()  # the hard link or download; the cache original stays
    record(key, {
        "url": url, "file_name": name, "md5": used_md5, "listing_md5": md5,
        "stale_cache": stale, "size": size,
        "zip": str(zpath.relative_to(CACHE.parent)) if keep_zip else None,
        "unpacked": str(out.relative_to(SRC.parent)) if not keep_zip else None,
        "files": [str(Path(p).relative_to(out.resolve())) for p in unpacked][:50],
    })


def fetch(cache_dirs=None, products=None):
    s = session()
    # Terrain50Vector is not fetched by default: VectorMap District supplies spot heights.
    for p in products or [k for k in PRODUCTS if k != "Terrain50Vector"]:
        fetch_product(p, cache_dirs, s)
