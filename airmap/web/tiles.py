"""Raster web tiles of an area from the chart style, as MBTiles, PMTiles and a viewer.

Zoom 12 is drawn by QGIS in latitude bands (airmap.web.tilemath); lower zooms are
averaged from it, so they are the 1:250,000 design seen small. Output, in
build/web/<name>/:

  airmap.mbtiles             for QGIS and use without a connection
  publish/airmap.pmtiles, publish/airmap-info.json
                             the data the server holds (deploy/README.md); the viewer
                             is the web app in deploy/web/, updated on its own

Labels: the names of the whole area are placed by the
sheet placer (docs/LABELS.md) and drawn pinned, so no join between drawn blocks cuts one. An area
over `labels.web_block_mm` across at 1:250,000 is placed in blocks that hold the labels of the
earlier ones fixed (`sheet_edges.build_blocks`).
"""
import json
import shutil
import sqlite3
import subprocess
import time
from datetime import date, datetime, timedelta, timezone

import numpy as np
from osgeo import gdal
from pyproj import Transformer

from airmap.build.area import SCALE, Area, tm_proj
from airmap.dimensions import M_PER_MM
from airmap.fetch.common import log
from airmap.paths import BUILD
from airmap.web import tilemath as T

OUT = BUILD / "web"
NAME = "airmap"               # of the tile set: part of the published address
Z_MIN = 8
QUALITY = 90                  # WebP
MARGIN_PX = 384               # drawn beyond each block and cut off, for names near it
MOST_COLUMNS = 48             # tiles across one block: bounds the memory used


def area_for(name, bbox):
    """The Area (a box in a sheet-style projection) covering (W, S, E, N)."""
    w, s, e, n = bbox
    lat, lon = (s + n) / 2, (w + e) / 2
    t = Transformer.from_crs("EPSG:4326", tm_proj(lat, lon), always_xy=True)
    pts = [t.transform(x, y) for x in (w, lon, e) for y in (s, lat, n)]
    return Area(f"web_{name}", lat, lon, max(abs(x) for x, _ in pts),
                max(abs(y) for _, y in pts), name)


def halve(a):
    """An RGBA image at half the size: each pixel the mean of four, weighted by their
    opacity so that the empty ground outside the area does not darken the edge."""
    a = a.astype(np.uint32)
    h, w = a.shape[0] // 2, a.shape[1] // 2
    quads = a.reshape(h, 2, w, 2, 4)
    alpha = quads[..., 3:4]
    total = alpha.sum(axis=(1, 3))
    rgb = (quads[..., :3] * alpha).sum(axis=(1, 3))
    rgb = (rgb + total // 2) // np.maximum(total, 1)
    return np.concatenate([rgb, (total + 2) // 4], axis=2).astype(np.uint8)


def pyramid(level):
    """The tiles of the next zoom out from {(x, y): RGBA tile}."""
    out = {}
    for px, py in sorted({(x // 2, y // 2) for x, y in level}):
        big = np.zeros((2 * T.TILE, 2 * T.TILE, 4), np.uint8)
        for i in (0, 1):
            for j in (0, 1):
                tile = level.get((2 * px + i, 2 * py + j))
                if tile is not None:
                    big[j * T.TILE:(j + 1) * T.TILE, i * T.TILE:(i + 1) * T.TILE] = tile
        out[px, py] = halve(big)
    return out


def webp(a):
    """An RGBA array as WebP bytes; the alpha channel is dropped where it says nothing."""
    bands = 3 if (a[..., 3] == 255).all() else 4
    mem = gdal.GetDriverByName("MEM").Create("", a.shape[1], a.shape[0], bands, gdal.GDT_Byte)
    for i in range(bands):
        mem.GetRasterBand(i + 1).WriteArray(a[..., i])
    path = "/vsimem/tile.webp"
    gdal.GetDriverByName("WEBP").CreateCopy(path, mem, options=[f"QUALITY={QUALITY}"])
    size = gdal.VSIStatL(path).size
    f = gdal.VSIFOpenL(path, "rb")
    data = bytes(gdal.VSIFReadL(1, size, f))
    gdal.VSIFCloseL(f)
    gdal.Unlink(path)
    return data


class MBTiles:
    def __init__(self, path, meta):
        path.unlink(missing_ok=True)
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE metadata (name TEXT, value TEXT)")
        self.db.execute("CREATE TABLE tiles (zoom_level INTEGER, tile_column INTEGER, "
                        "tile_row INTEGER, tile_data BLOB)")
        self.db.execute("CREATE UNIQUE INDEX tile ON tiles (zoom_level, tile_column, tile_row)")
        self.db.executemany("INSERT INTO metadata VALUES (?, ?)", meta.items())
        self.count = 0

    def add(self, z, x, y, a):
        # MBTiles counts rows from the south.
        self.db.execute("INSERT INTO tiles VALUES (?, ?, ?, ?)",
                        (z, x, 2 ** z - 1 - y, webp(a)))
        self.count += 1

    def close(self):
        self.db.commit()
        self.db.close()


def block(project, layers, x0, y0, x1, y1, dpi):
    """The Z_MAX tiles x0..x1, y0..y1 drawn as one map: {(x, y): RGBA}."""
    from qgis.core import (QgsExpressionContext, QgsExpressionContextUtils,
                           QgsMapRendererCustomPainterJob, QgsMapSettings, QgsRectangle)
    from qgis.PyQt.QtCore import QSize
    from qgis.PyQt.QtGui import QImage, QPainter

    from airmap.render import style as S

    side = T.tile_size_m(T.Z_MAX)
    per_px = side / T.TILE
    w = (x1 - x0) * T.TILE + 2 * MARGIN_PX
    h = (y1 - y0) * T.TILE + 2 * MARGIN_PX
    left = -T.ORIGIN_M + x0 * side - MARGIN_PX * per_px
    top = T.ORIGIN_M - y0 * side + MARGIN_PX * per_px
    ms = QgsMapSettings()
    ms.setDestinationCrs(project.crs())
    ms.setTransformContext(project.transformContext())
    ms.setLayers(layers)
    ms.setOutputSize(QSize(w, h))
    ms.setOutputDpi(dpi)
    ms.setExtent(QgsRectangle(left, top - h * per_px, left + w * per_px, top))
    ms.setBackgroundColor(S.C["sea"])
    ms.setLabelingEngineSettings(project.labelingEngineSettings())
    ms.setFlag(QgsMapSettings.Flag.Antialiasing, True)
    context = QgsExpressionContext([QgsExpressionContextUtils.globalScope(),
                                    QgsExpressionContextUtils.projectScope(project),
                                    QgsExpressionContextUtils.mapSettingsScope(ms)])
    ms.setExpressionContext(context)
    image = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    image.setDotsPerMeterX(round(dpi / 0.0254))
    image.setDotsPerMeterY(round(dpi / 0.0254))
    image.fill(S.C["sea"])
    painter = QPainter(image)
    job = QgsMapRendererCustomPainterJob(ms, painter)
    job.renderSynchronously()
    painter.end()
    if job.errors():
        raise RuntimeError(f"tile render failed: {job.errors()[0].message}")
    image = image.convertToFormat(QImage.Format.Format_RGBA8888)
    bits = image.constBits()
    bits.setsize(image.sizeInBytes())
    a = np.frombuffer(bits, np.uint8).reshape(h, image.bytesPerLine() // 4, 4)
    out = {}
    for x in range(x0, x1):
        for y in range(y0, y1):
            px = MARGIN_PX + (x - x0) * T.TILE
            py = MARGIN_PX + (y - y0) * T.TILE
            out[x, y] = a[py:py + T.TILE, px:px + T.TILE].copy()
    return out


def draw(area, bbox):
    """All Z_MAX tiles of the snapped bbox, from the built data of `area`. QGIS must be
    running."""
    from qgis.core import QgsCoordinateReferenceSystem, QgsProject

    from airmap.render import chart_sheet as CH
    from airmap.render import panels as CS

    from airmap.render import sheet, sheet_edges
    from airmap.render import style as S
    from airmap.settings import get

    project = QgsProject.instance()
    project.setCrs(QgsCoordinateReferenceSystem("EPSG:3857"))
    P = CS.Panels(project, area)
    # The names of the whole area are placed as for a sheet, and drawn pinned: a join between
    # drawn blocks cannot cut one (docs/LABELS.md step 11)
    edges_file = P.d / "web_labels_edges.gpkg"
    edges_file.unlink(missing_ok=True)
    most, overlap = get("labels.web_block_mm"), get("labels.web_overlap_mm")
    if max(2 * area.half_w, 2 * area.half_h) / M_PER_MM <= most:
        edges = sheet_edges.build(area, area.half_h, [], CH.AERO, P.d / "D.gpkg", edges_file,
                                  graticule=False)
    else:
        edges = sheet_edges.build_blocks(area, CH.AERO, P.d / "D.gpkg", edges_file, most, overlap)
    layers = sheet.sheet_layers(P, edges_file)
    # What the placer found, and what QGIS would not draw (checked at the scale of a sheet, at a
    # resolution that keeps the picture small): the viewer must say so
    from qgis.core import QgsCoordinateReferenceSystem as Crs
    mw, mh = 2 * area.half_w / M_PER_MM, 2 * area.half_h / M_PER_MM
    problems = sheet.unnamed_airspace(edges) + sheet.qgis_problems(
        layers, edges, area, Crs.fromProj(area.proj), mw, mh, dpi=min(300, 6000 * 25.4 / mw))
    for f in problems:
        log(f"tiles: {f['item']}: {f['problem']}")
    for lyr in layers:
        # Sheets scale symbols with the map about 1:250,000. A tile is not at that scale
        # in Web Mercator metres; its paper sizes come from the band's resolution alone.
        if hasattr(lyr, "renderer") and hasattr(lyr.renderer(), "setReferenceScale"):
            lyr.renderer().setReferenceScale(-1)
    x0, y0, x1, y1 = T.tile_range(shrunk(bbox))
    out = {}
    for by0, by1 in T.bands(y0, y1):
        t0 = time.time()
        dpi = T.band_dpi(by0, by1)
        for cx0, cx1 in T.chunks(x0, x1, MOST_COLUMNS):
            out.update(block(project, sheet.printed(layers), cx0, by0, cx1, by1, dpi))
        log(f"tiles: rows {by0}-{by1 - 1} at {dpi:.1f} dpi ({time.time() - t0:.0f} s)")
    del layers
    project.clear()
    return out, problems


def shrunk(bbox, by=1e-9):
    """A snapped bbox pulled in a hair, so that its edges do not touch the next tiles."""
    w, s, e, n = bbox
    return w + by, s + by, e - by, n - by


def notices(bbox=None, extra=()):
    """What the viewer must say beside the map: the sheet's notices (PLAN 2.1). The
    warnings are those that concern the tiled area (bbox: W, S, E, N); `extra` are those the
    label placer found drawing it (airmap/render/sheet.py unnamed_airspace). `incomplete`:
    something may be missing or the wrong shape; `others`: how many more concern the rest of
    GB, as a sentence."""
    from airmap.render import chart_sheet as CH
    from airmap.render import sheet

    aip, dates = sheet.data_dates()
    padded = None
    if bbox is not None:
        w, s_, e, n = bbox
        d = CH.PAD_KM / 111.0
        padded = (w - d * 2, s_ - d, e + d * 2, n + d)
    found, others = CH.concerning(CH.warnings_found(), padded)
    found = found + list(extra)
    warnings = [f"{i['item']}: {i['problem']}. {i['effect']}" for i in found]
    from airmap.issues import count
    return {"incomplete": CH.incomplete(found), "items": count(found),
            "others": (f"{others} other warnings concern the rest of GB: see the build report."
                       if others else ""),
            "airac": aip.isoformat(), "replaced": (aip + timedelta(days=28)).isoformat(),
            "built": datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S"),
            "dates": f"{dates} Built {date.today()}.", "not_depicted": sheet.NOT_DEPICTED,
            "warnings": warnings}


ATTRIBUTION = ("NOT FOR NAVIGATION. Contains OS data © Crown copyright and database right "
               "2026 (OGL v3). © OpenStreetMap contributors (ODbL). Aeronautical data from "
               "NATS, transformed; for aviation use only.")


def description(info, bbox):
    """airmap-info.json: what the viewer needs to know about a set of tiles."""
    return {"bounds": [round(v, 6) for v in bbox], "minzoom": Z_MIN, "maxzoom": T.Z_MAX,
            "tiles": f"{NAME}/{{z}}/{{x}}/{{y}}.webp", "attribution": ATTRIBUTION, **info}


def replace_text(path, text):
    """Written beside the target and renamed, so that a half-written file is never there."""
    new = path.with_name(path.name + ".new")
    new.write_text(text, encoding="utf-8")
    new.replace(path)


def make(name, bbox, skip_build=False, skip_terrain=False):
    """Build the ground map of bbox (W, S, E, N) and draw its tiles; returns the folder
    to publish."""
    from airmap.build import compare

    from airmap.render import sheet
    sheet.data_dates()      # stops, before any work, if the aeronautical build is not of the data fetched
    bbox = T.snapped(bbox)
    area = area_for(name, bbox)
    if not skip_build:
        compare.build_area(area, ["D", "L"], skip_terrain)
    out = OUT / name
    publish = out / "publish"
    publish.mkdir(parents=True, exist_ok=True)
    from qgis.core import QgsApplication
    QgsApplication.setPrefixPath("/usr", True)
    app = QgsApplication([], False)
    app.initQgis()
    level, problems = draw(area, bbox)
    info = notices(bbox, extra=problems)
    t0 = time.time()
    mb = MBTiles(out / f"{NAME}.mbtiles", {
        "name": f"airmap (not for navigation), AIRAC {info['airac']}",
        "description": f"1:250,000 VFR chart. NOT FOR NAVIGATION. {info['dates']}",
        "attribution": ATTRIBUTION, "type": "baselayer", "version": info["airac"],
        "format": "webp", "bounds": ",".join(f"{v:.6f}" for v in bbox),
        "center": f"{area.lon:.5f},{area.lat:.5f},{T.Z_MAX - 2}",
        "minzoom": str(Z_MIN), "maxzoom": str(T.Z_MAX)})
    for z in range(T.Z_MAX, Z_MIN - 1, -1):
        for (x, y), a in sorted(level.items()):
            mb.add(z, x, y, a)
        if z > Z_MIN:
            level = pyramid(level)
    mb.close()
    app.exitQgis()          # not before the tiles are written: it unloads GDAL's drivers
    # Converted beside the target and renamed, so that a half-written file is never there.
    pm = publish / f"{NAME}.pmtiles"
    new = out / "new.pmtiles"
    new.unlink(missing_ok=True)
    if not shutil.which("pmtiles"):
        raise RuntimeError("pmtiles is not installed: rebuild the toolchain image")
    subprocess.run(["pmtiles", "convert", str(out / f"{NAME}.mbtiles"), str(new),
                    "--tmpdir", str(out)], check=True, capture_output=True)
    new.replace(pm)
    replace_text(publish / f"{NAME}-info.json",
                 json.dumps(description(info, bbox), ensure_ascii=False, indent=1))
    log(f"tiles: {mb.count} tiles, {pm.stat().st_size / 1e6:.1f} MB, zoom {Z_MIN}-{T.Z_MAX} "
        f"({time.time() - t0:.0f} s)")
    return publish
