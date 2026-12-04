"""Download helpers: resumable download, checksums, disk-space guard, manifest."""
import hashlib
import json
import os
import shutil
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import requests

from airmap.paths import DATA, MANIFEST

USER_AGENT = "airmap-fetch/0.1 (open-data chart builder)"
DISK_RESERVE = 5 * 1024**3  # keep at least this much free after any download or unpack


class FetchError(RuntimeError):
    pass


def log(msg):
    print(msg, file=sys.stderr, flush=True)


def session():
    s = requests.Session()
    s.headers["User-Agent"] = USER_AGENT
    return s


def get_text(url, s=None):
    r = (s or session()).get(url, timeout=60)
    r.raise_for_status()
    return r.text


def file_hash(path, algo="sha256"):
    h = hashlib.new(algo)
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_space(path, needed):
    """Refuse to start if `needed` bytes would leave less than DISK_RESERVE free."""
    path = Path(path)
    probe = path if path.exists() else next(p for p in path.parents if p.exists())
    free = shutil.disk_usage(probe).free
    if free - needed < DISK_RESERVE:
        raise FetchError(
            f"not enough disk: need {needed / 1e9:.1f} GB, free {free / 1e9:.1f} GB, "
            f"reserve {DISK_RESERVE / 1e9:.0f} GB")
    log(f"  disk: {free / 1e9:.1f} GB free, this step needs {needed / 1e9:.2f} GB")


def download(url, dest, size=None, md5=None, s=None):
    """Download url to dest (resumable via dest.part). Verify size and md5 when given.

    An existing dest with the expected md5 (or size, if no md5) is kept.
    """
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        if md5 and file_hash(dest, "md5") == md5:
            log(f"  have {dest.name} (md5 ok)")
            return dest
        if not md5 and (size is None or dest.stat().st_size == size):
            log(f"  have {dest.name}")
            return dest
        log(f"  {dest.name} differs from source; downloading again")
        dest.unlink()
    s = s or session()
    part = dest.with_name(dest.name + ".part")
    have = part.stat().st_size if part.exists() else 0
    if size:
        ensure_space(dest.parent, size - have)
    headers = {"Range": f"bytes={have}-"} if have else {}
    t0 = time.time()
    with s.get(url, headers=headers, stream=True, timeout=120) as r:
        if have and r.status_code != 206:
            have = 0  # server ignored the range: start again
        r.raise_for_status()
        total = size or int(r.headers.get("Content-Length", 0)) + have
        if not size and total:
            ensure_space(dest.parent, total - have)
        with open(part, "ab" if have else "wb") as fh:
            done, last = have, 0.0
            for chunk in r.iter_content(1 << 20):
                fh.write(chunk)
                done += len(chunk)
                if time.time() - last > 15:
                    last = time.time()
                    pct = f"{100 * done / total:.0f}%" if total else ""
                    log(f"  {dest.name}: {done / 1e6:.0f} MB {pct}")
    if size and part.stat().st_size != size:
        raise FetchError(f"{dest.name}: size {part.stat().st_size} != {size}")
    if md5 and file_hash(part, "md5") != md5:
        raise FetchError(f"{dest.name}: md5 mismatch")
    part.rename(dest)
    log(f"  got {dest.name} ({dest.stat().st_size / 1e6:.1f} MB, {time.time() - t0:.0f} s)")
    return dest


def unzip(zpath, outdir, members=None):
    """Unpack (selected members of) a zip, checking disk space first. Returns paths."""
    outdir = Path(outdir)
    with zipfile.ZipFile(zpath) as z:
        infos = [i for i in z.infolist() if not i.is_dir()
                 and (members is None or members(i.filename))]
        ensure_space(outdir if outdir.exists() else outdir.parent,
                     sum(i.file_size for i in infos))
        outdir.mkdir(parents=True, exist_ok=True)
        out = []
        for i in infos:
            target = (outdir / i.filename).resolve()
            if not str(target).startswith(str(outdir.resolve())):
                raise FetchError(f"unsafe path in zip: {i.filename}")
            # Write beside the target and rename: never truncate an existing file in
            # place, which would also rewrite any hard-linked cache copy of it.
            target.parent.mkdir(parents=True, exist_ok=True)
            part = target.with_name(target.name + ".part")
            with z.open(i) as src, open(part, "wb") as dst:
                shutil.copyfileobj(src, dst, 1 << 24)
            os.replace(part, target)
            out.append(target)
    return out


def verify_sha256_files(directory):
    """Check every <name>.sha256 in a directory against its <name>.* data file."""
    checked = []
    for sfile in Path(directory).rglob("*.sha256"):
        expected = sfile.read_text().split()[0].strip().lower()
        stem = sfile.name[: -len(".sha256")]
        cands = [p for p in sfile.parent.iterdir()
                 if p.name.startswith(stem + ".") and p.suffix != ".sha256"]
        if not cands:
            raise FetchError(f"{sfile.name}: no data file")
        match = [p for p in cands if file_hash(p) == expected]
        if not match:
            raise FetchError(f"{sfile.name}: checksum mismatch for {[c.name for c in cands]}")
        checked.append(match[0].name)
    return checked


def load_manifest():
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text())
    return {"sources": {}}


def record(key, entry):
    """Add or replace one source entry in data/manifest.json."""
    m = load_manifest()
    entry = dict(entry, recorded=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    m["sources"][key] = entry
    DATA.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(m, indent=2, sort_keys=True) + "\n")


def find_in_cache(cache_dirs, name):
    for d in cache_dirs or []:
        for p in Path(d).rglob(name):
            if p.is_file():
                return p
    return None


def link_or_copy(src, dest):
    """Hard-link a cached file into place (no extra disk); copy across filesystems."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        dest.unlink()
    try:
        dest.hardlink_to(src)
    except OSError:
        ensure_space(dest.parent, Path(src).stat().st_size)
        shutil.copy2(src, dest)
    return dest
