"""What QGIS leaves undrawn of the placer's labels is found (SAFETY_FIXES_2 fix 10b)."""
import pytest
from shapely.geometry import LineString, MultiLineString

from airmap.labels import kinds


def _layer(qgis_app, lines):
    from qgis.core import QgsCoordinateReferenceSystem, QgsFeature, QgsGeometry, QgsVectorLayer
    from airmap.labels import draw
    crs = QgsCoordinateReferenceSystem("EPSG:27700")
    lyr = QgsVectorLayer("MultiLineString?field=id:string&field=kind:string&field=label:string"
                         "&field=name:string&field=cls:string&field=limits:string&field=tier:int"
                         "&field=spacing:double", "label line", "memory")
    lyr.setCrs(crs)
    feats = []
    for i, line in lines:
        f = QgsFeature(lyr.fields())
        f.setGeometry(QgsGeometry.fromWkt(MultiLineString([line]).wkt))
        for k, v in (("id", i), ("kind", "cas_edge"), ("label", "E 4500'-5500'"), ("name", "CTA"),
                     ("cls", "E"), ("limits", "4500'-5500'"), ("tier", 1), ("spacing", 0.0)):
            f[k] = v
        feats.append(f)
    lyr.dataProvider().addFeatures(feats)
    draw.style_lines(lyr)
    return lyr, crs


def _unplaced(qgis_app, lines):
    from qgis.core import QgsRectangle
    from airmap.labels import qgis_check
    lyr, crs = _layer(qgis_app, lines)
    # 200 x 120 mm of 1:250,000
    return qgis_check.unplaced([lyr], QgsRectangle(0, 0, 50000, 30000),
                               (200 * 300 / 25.4, 120 * 300 / 25.4), 300, crs)


def test_a_name_on_a_line_far_too_short_is_found_and_one_that_fits_is_not(qgis_app):
    short = LineString([(5000, 5000), (5500, 5000)])          # 2 mm
    long = LineString([(5000, 20000), (20000, 20000)])        # 60 mm
    assert _unplaced(qgis_app, [("short", short), ("long", long)]) == {"short"}
    assert _unplaced(qgis_app, [("long", long)]) == set()


def test_a_sharp_kink_close_to_the_start_is_not_offered():
    # 0.28 mm spur turning 120 degrees: sampled every 1.5 mm it is missed, QGIS cannot draw it
    spur = LineString([(0, 0), (15, -68), (700, 600), (3000, 2700), (9000, 8100)])
    assert not kinds._bend_ok(spur)
    assert kinds._bend_ok(LineString([(15, -68), (700, 600), (3000, 2700), (9000, 8100)]))


# ---- check_pdf (fix 10c)

FIRA = "/usr/local/share/fonts/airmap/FiraSans-Regular.ttf"


def test_check_pdf_finds_a_name_set_with_a_ligature(tmp_path):
    pymupdf = pytest.importorskip("pymupdf")
    import os
    if not os.path.exists(FIRA):
        pytest.skip("Fira Sans not installed")
    from shapely.geometry import Point, box
    from airmap.build.gio import write
    from airmap.labels import check_pdf
    doc = pymupdf.open()
    mm = 72 / 25.4
    page = doc.new_page(width=297 * mm, height=210 * mm)
    page.insert_font("fira", FIRA)
    page.insert_text((100 * mm, 100 * mm), "Blackﬁeld", fontname="fira", fontfile=FIRA, fontsize=8)
    doc.save(tmp_path / "t.pdf")
    mw, mh = 285.0, 190.0
    ox, oy = 6 + mw / 2, 6 + mh / 2           # the page's mm of the map's centre
    to = lambda X, Y: ((X - ox) * 250.0, (oy - Y) * 250.0)
    (x0, y1), (x1, y0) = to(99, 92), to(125, 101.5)
    edges = tmp_path / "e.gpkg"
    attrs = {"id": "p0", "text": "Blackfield", "style": "village", "kind": "village",
             "name": "Blackfield", "limits": ""}
    schema = {"id": str, "text": str, "style": str, "kind": str, "name": str, "limits": str}
    write(edges, "label_point", "Point", 27700, [(attrs, Point(x0, y0))], schema)
    write(edges, "label_box", "Polygon", 27700, [({"id": "p0"}, box(x0, y0, x1, y1))], {"id": str})
    write(edges, "label_line", "Line", 27700, [], {"id": str, "kind": str})
    assert check_pdf.norm("Blackﬁeld") == "Blackfield"
    n, bad = check_pdf.check(tmp_path / "t.pdf", edges, mw, mh)
    assert (n, bad) == (1, [])
    attrs["text"] = attrs["name"] = "Byfleet"                 # a name the PDF does not hold
    write(edges, "label_point", "Point", 27700, [(attrs, Point(x0, y0))], schema)
    n, bad = check_pdf.check(tmp_path / "t.pdf", edges, mw, mh)
    assert len(bad) == 1 and "not printed" in bad[0][2]


# ---- an ELSE rule for a style key with no rule (SAFETY_FIXES_2 fix 13)

def test_a_style_key_with_no_rule_still_gets_a_labelling_rule(qgis_app):
    from qgis.core import QgsFeature, QgsGeometry, QgsPointXY, QgsRectangle, QgsVectorLayer
    from qgis.core import QgsCoordinateReferenceSystem
    from airmap.labels import draw, formats, qgis_check
    assert "brand_new" not in formats.KEYS
    lyr = QgsVectorLayer("Point?field=id:string&field=style:string&field=text:string&field=color:string"
                         "&field=angle:double&field=feature:string&field=name:string&field=cls:string"
                         "&field=limits:string&field=stacked:int", "label point", "memory")
    crs = QgsCoordinateReferenceSystem("EPSG:27700")
    lyr.setCrs(crs)
    f = QgsFeature(lyr.fields())
    f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(20000, 10000)))
    f["id"], f["style"], f["text"], f["color"], f["angle"] = "x", "brand_new", "NEWTHING", "0,0,0", 0.0
    lyr.dataProvider().addFeatures([f])
    draw.style_points(lyr)
    rules = lyr.labeling().rootRule().children()
    assert rules[-1].isElse()
    # drawn, not dropped: QGIS reports the feature as a label (placed)
    from qgis.core import QgsLabelingEngineSettings, QgsMapRendererSequentialJob, QgsMapSettings
    from qgis.PyQt.QtCore import QSize
    ms = QgsMapSettings()
    ms.setLayers([lyr]); ms.setDestinationCrs(crs); ms.setExtent(QgsRectangle(0, 0, 50000, 30000))
    ms.setOutputSize(QSize(800, 480)); ms.setOutputDpi(96)
    ms.setFlag(QgsMapSettings.Flag.DrawLabeling, True)
    job = QgsMapRendererSequentialJob(ms)
    job.start(); job.waitForFinished()
    assert [lp.labelText for lp in job.takeLabelingResults().allLabels()] == ["NEWTHING"]


# ---- check_pdf matches whole lines (SAFETY_FIXES_3 fix 21)

def _pdf(tmp_path, texts):
    import pymupdf
    doc = pymupdf.open()
    page = doc.new_page(width=300, height=200)
    for (x, y), t in texts:
        page.insert_text((x, y), t, fontsize=8)
    f = tmp_path / "t.pdf"
    doc.save(str(f))
    return f


def test_a_line_matches_only_a_span_equal_to_it_or_one_that_holds_it_as_words_near_its_box(tmp_path):
    from airmap.labels import check_pdf as CP
    far = _pdf(tmp_path, [((200, 150), "FARNBOROUGH CTA")])
    spans = CP._spans(far)
    box = (10, 10, 20, 14)                      # the label "CTA", far from the span
    assert CP.find("CTA", spans, box) == []     # not printed: the other label's span is far away
    near = _pdf(tmp_path, [((10, 20), "CTA")])
    assert len(CP.find("CTA", CP._spans(near), (3, 3, 13, 9))) == 1     # equal: matched
    two_lines = _pdf(tmp_path, [((10, 20), "FARNBOROUGH CTA")])
    spans = CP._spans(two_lines)
    b = spans[0][1]
    assert len(CP.find("CTA", spans, (b[0], b[1], b[2], b[3]))) == 1    # whole word, in its box


def test_a_number_does_not_match_a_longer_number(tmp_path):
    from airmap.labels import check_pdf as CP
    spans = CP._spans(_pdf(tmp_path, [((10, 20), "11576")]))
    b = spans[0][1]
    assert CP.find("1576", spans, b) == []
