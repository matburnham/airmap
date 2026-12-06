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


@lru_cache(maxsize=None)
def html_mm(key, html):
    """(width, height) in mm of an HTML label (the airspace names: a class letter reversed out
    of a box), `<br>` starting a new line, halo included."""
    from qgis.core import Qgis, QgsTextDocument, QgsTextDocumentMetrics
    tf = _tf(key)
    doc = QgsTextDocument.fromHtml([html])
    m = QgsTextDocumentMetrics.calculateMetrics(doc, tf, _context())
    s = m.documentSize(Qgis.TextLayoutMode.Point, Qgis.TextOrientation.Horizontal)
    halo = tf.buffer().size() if tf.buffer().enabled() else 0.0
    return s.width() / SCALE + 2 * halo, s.height() / SCALE + 2 * halo


@lru_cache(maxsize=None)
def sea_width_mm(text, spacing_pt):
    """Width in mm of the lettering of a large water: capitals with `spacing_pt` of extra space
    between letters and twice that between words (as the renderer sets it)."""
    from qgis.core import QgsTextRenderer
    from qgis.PyQt.QtGui import QFont
    tf = formats.text_format("sea")
    f = tf.font()
    f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing_pt)
    f.setWordSpacing(spacing_pt * 2)
    tf.setFont(f)
    return QgsTextRenderer.textWidth(_context(), tf, [text.upper()]) / SCALE
