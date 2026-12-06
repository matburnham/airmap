"""Measure label text with QGIS's own text renderer (docs/LABELS.md 4.5).

Sizes are paper millimetres: one painter unit is one millimetre, so the numbers are what is
printed. Results are cached by (key, text).
"""
from functools import lru_cache

from airmap.labels import formats


SCALE = 1200 / 25.4


@lru_cache(maxsize=None)
def _context():
    from qgis.core import QgsRenderContext
    ctx = QgsRenderContext()
    # Measured at the resolution a PDF is drawn at: at 1 unit per mm the font is hinted to
    # whole units and widths come out up to 10% wrong. Divide by SCALE to get millimetres.
    ctx.setScaleFactor(SCALE)
    return ctx


@lru_cache(maxsize=None)
def _tf(key):
    return formats.text_format(key)


@lru_cache(maxsize=None)
def size_mm(key, text):
    """(width, height) in mm of ``text`` (lines split on newline) in the format ``key``, halo included.

    HTML labels (key ``cas``) are measured from their document, so the markup is not counted.
    """
    from qgis.core import Qgis, QgsTextRenderer
    ctx, tf = _context(), _tf(key)
    lines = text.split("\n")
    w = QgsTextRenderer.textWidth(ctx, tf, lines) / SCALE
    h = QgsTextRenderer.textHeight(ctx, tf, lines, Qgis.TextLayoutMode.Point) / SCALE
    halo = tf.buffer().size() if tf.buffer().enabled() else 0.0
    return w + 2 * halo, h + 2 * halo
