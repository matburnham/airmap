"""NATS AIS: AIXM AIP dataset, obstacles, VRPs, aerosite CSV, AIP HTML pages (PLAN 4.1).

Links are discovered from the index pages. For each dataset the file effective on
the build date is chosen (latest date not after it; highest _CORRn of that date).
"""
import re
from datetime import date, datetime
from urllib.parse import urljoin

from airmap import airac
from airmap.paths import CACHE, SRC
from airmap.fetch.common import (FetchError, download, find_in_cache, get_text,
                                 link_or_copy, log, record, session, unzip,
                                 verify_sha256_files)

BASE = "https://nats-uk.ead-it.com"
INDEX = f"{BASE}/cms-nats/opencms/en/Publications/digital-datasets/"
RESOURCES = f"{BASE}/cms-nats/opencms/en/Charts/vfr-charts/Resources/"
AIP_HTML = "https://www.aurora.nats.co.uk/htmlAIP/Publications/{d}-AIRAC/html/eAIP/EG-{page}-en-GB.html"
AIP_PAGES = ["ENR-2.2", "ENR-5.5", "ENR-5.1"]

DATASETS = {
    "nats_aip": r"EG_AIP_DS_(\d{8})_XML(?:_CORR(\d+))?\.zip",
    "nats_obstacles": r"EG_OBS_DS_AREA1_FULL_(\d{8})_XML(?:_CORR(\d+))?\.zip",
    "nats_vrp": r"EG_VRP_DS_AREA1_FULL_(\d{8})_CSV(?:_CORR(\d+))?\.zip",
}
AEROSITE = r"VFR-Database-Unlicensed-Military-and-Foreign-Aerosites-(\d{1,2}-[A-Za-z]{3}-\d{4})\.csv"


def links(page_html, base):
    return {urljoin(base, h) for h in re.findall(r'href="([^"]+)"', page_html)}


def choose(urls, pattern, on):
    """Pick the dataset effective on `on`. Returns (url, effective date, corr) or None."""
    cands = []
    for u in urls:
        m = re.search(pattern + "$", u)
        if m:
            d = datetime.strptime(m.group(1), "%Y%m%d").date()
            cands.append((d, int(m.group(2) or 0), u))
    current = [c for c in cands if c[0] <= on]
    if not current:
        return None, sorted(cands)
    d, corr, u = max(current)
    return (u, d, corr), sorted(cands)


def fetch_dataset(key, urls, on, cache_dirs, s):
    chosen, cands = choose(urls, DATASETS[key], on)
    if not chosen:
        raise FetchError(f"{key}: no dataset effective on {on}; listed: {cands}")
    url, eff, corr = chosen
    name = url.rsplit("/", 1)[1]
    later = [c[0].isoformat() for c in cands if c[0] > eff]
    log(f"{key}: {name} (effective {eff}{', next ' + later[0] if later else ''})")
    zpath = CACHE / "nats" / name
    cached = find_in_cache(cache_dirs, name)
    if cached and not zpath.exists():
        log(f"  using cached {cached}")
        link_or_copy(cached, zpath)
    download(url, zpath, s=s)
    out = SRC / "nats" / name[:-4]
    unzip(zpath, out)
    checked = verify_sha256_files(out)
    if not checked:
        raise FetchError(f"{name}: no .sha256 in archive")
    record(key, {"url": url, "file": str(zpath.relative_to(CACHE.parent)),
                 "unpacked": str(out.relative_to(SRC.parent)), "effective": eff.isoformat(),
                 "corr": corr, "sha256_verified": checked, "next_listed": later})


def fetch_aerosites(cache_dirs, s):
    page = get_text(RESOURCES, s)
    found = sorted({(datetime.strptime(m.group(1), "%d-%b-%Y").date(), u)
                    for u in links(page, RESOURCES) if (m := re.search(AEROSITE + "$", u))})
    if not found:
        raise FetchError("aerosite CSV link not found on the VFR resources page")
    d, url = found[-1]
    name = url.rsplit("/", 1)[1]
    log(f"nats_aerosites: {name}")
    dest = CACHE / "nats" / name
    download(url, dest, s=s)
    text = dest.read_text(encoding="utf-8-sig", errors="replace")
    if "Latitude" not in text.splitlines()[0] and "LAT" not in text.splitlines()[0].upper():
        raise FetchError(f"{name}: unexpected header {text.splitlines()[0][:80]!r}")
    record("nats_aerosites", {"url": url, "file": str(dest.relative_to(CACHE.parent)),
                              "dated": d.isoformat(), "rows": len(text.splitlines()) - 1})


def fetch_aip_html(cycle, s):
    folder = cycle.isoformat()
    files = {}
    for page in AIP_PAGES:
        url = AIP_HTML.format(d=folder, page=page)
        dest = CACHE / "nats" / "aip_html" / f"{folder}-AIRAC" / f"EG-{page}-en-GB.html"
        log(f"aip_html: {page} ({folder})")
        download(url, dest, s=s)
        html = dest.read_text(encoding="utf-8", errors="replace")
        if "TAIRSPACE" not in html and "AIRAC" not in html:
            raise FetchError(f"{page}: page does not look like an eAIP page")
        files[page] = str(dest.relative_to(CACHE.parent))
    record("nats_aip_html", {"airac_folder": f"{folder}-AIRAC", "files": files,
                             "url_template": AIP_HTML})


def fetch(on: date, cache_dirs=None, airac_date: date | None = None):
    s = session()
    cycle = airac_date or airac.effective(on)
    if not airac.is_airac_date(cycle):
        raise FetchError(f"{cycle} is not an AIRAC date")
    log(f"NATS: build date {on}, AIRAC {cycle}")
    urls = links(get_text(INDEX, s), INDEX)
    for key in DATASETS:
        fetch_dataset(key, urls, cycle if airac_date else on, cache_dirs, s)
    fetch_aerosites(cache_dirs, s)
    fetch_aip_html(cycle, s)
