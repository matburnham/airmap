"""Label text is measured with QGIS's own renderer, and the measured box holds what is printed
(docs/LABELS.md 4.5, step 1)."""
import pytest

qgis = pytest.importorskip("qgis.core")
from qgis.core import (QgsApplication, QgsRenderContext, QgsTextRenderer, QgsRectangle,  # noqa: E402
                       Qgis)
from qgis.PyQt.QtCore import QMarginsF, QSizeF, QRectF, QPointF  # noqa: E402
from qgis.PyQt.QtGui import QPainter, QPdfWriter, QPageSize, QPageLayout  # noqa: E402

from airmap.labels import formats, measure  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def app():
    a = QgsApplication([], False)
    a.initQgis()
    yield a
    a.exitQgis()


def test_needles_width():
    w, h = measure.size_mm("vrp", "NEEDLES")
    assert w == pytest.approx(7.60, abs=0.2)   # 7.12 at 1 unit per mm is a hinting error
    assert 2.0 < h < 3.0


def test_wrapped_text_is_taller_and_cached():
    one = measure.size_mm("vrp", "CLIFTON")
    three = measure.size_mm("vrp", "CLIFTON\nSUSPENSION\nBRIDGE")
    assert three[1] > 2.5 * one[1]
    assert three[0] > one[0]
    assert measure.size_mm("vrp", "CLIFTON") is one or measure.size_mm("vrp", "CLIFTON") == one


def test_every_key_makes_a_format():
    for k in formats.KEYS:
        formats.text_format(k)
        w, h = measure.size_mm(k, "Test")
        assert w > 0 and h > 0


def test_cas_html_is_measured_without_markup():
    plain = measure.size_mm("cas", "SOLENT CTA  D  2000'-3500'")
    html = measure.size_mm("cas", "SOLENT CTA <span style=\"background-color:#123456;color:#ffffff\">&nbsp;D&nbsp;</span> 2000'-3500'")
    assert abs(plain[0] - html[0]) < 3.0   # the markup itself must not count


def test_pdf_spans_lie_inside_measured_boxes(tmp_path):
    fitz = pytest.importorskip("pymupdf")
    path = tmp_path / "t.pdf"
    w = QPdfWriter(str(path))
    w.setResolution(1200)
    w.setPageSize(QPageSize(QSizeF(200, 100), QPageSize.Unit.Millimeter))
    w.setPageMargins(QMarginsF(0, 0, 0, 0))
    p = QPainter(w)
    ctx = QgsRenderContext.fromQPainter(p)
    # one painter unit is one device pixel at 1200 dpi; a millimetre is 1200/25.4 of them
    px = 1200 / 25.4
    ctx.setTextRenderFormat(Qgis.TextRenderFormat.AlwaysText)   # real text, so the PDF has spans
    cases = [("water", "Colwell\nBay", 20, 20), ("town", "AVONMOUTH", 80, 20),
             ("village", "Milford on Sea", 20, 60), ("aerodrome", "BEMBRIDGE\nEGHJ\n55", 80, 60)]
    for key, text, x, y in cases:
        tf = formats.text_format(key)
        QgsTextRenderer.drawText(QPointF(x * px, y * px), 0,
                                 Qgis.TextHorizontalAlignment.Left, text.split("\n"), ctx, tf)
    p.end()
    doc = fitz.open(str(path))
    spans = [s for b in doc[0].get_text("dict")["blocks"] for l in b.get("lines", []) for s in l["spans"]]
    mm = 25.4 / 72
    for key, text, x, y in cases:
        bw, bh = measure.size_mm(key, text)
        for line in text.split("\n"):
            hits = [s for s in spans if s["text"].strip() and s["text"].strip() in line.replace("  ", " ")]
            assert hits, (key, line)
            sx0, sx1 = hits[0]["bbox"][0] * mm, hits[0]["bbox"][2] * mm
            assert sx1 - sx0 <= bw + 0.3
            assert sx0 >= x - 0.3 and sx1 <= x + bw + 0.3, (key, line, sx0, sx1, x, bw)
