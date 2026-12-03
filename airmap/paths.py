"""Fixed locations inside the repository (mounted at /work in the toolchain container)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CACHE = DATA / "cache"        # downloads as fetched (zips, pages)
SRC = DATA / "src"            # unpacked sources, read in place by the build
MANIFEST = DATA / "manifest.json"
BUILD = ROOT / "build"
