"""Every feature of a rule-drawn chart layer matches a real rule, not only the ELSE rule
that draws it as 'unknown' (SAFETY_FIXES 3): QGIS draws nothing for a value no rule covers."""
from pathlib import Path

import pytest

qgis = pytest.importorskip("qgis.core")
from qgis.core import (QgsApplication, QgsExpression, QgsExpressionContext,  # noqa: E402
                       QgsExpressionContextUtils, QgsVectorLayer)

from airmap.render import aero_style as A  # noqa: E402

GPKG = Path(__file__).parents[1] / "build" / "aero" / "aero.gpkg"


@pytest.fixture(scope="module", autouse=True)
def app():
    a = QgsApplication([], False)
    a.initQgis()
    yield a
    a.exitQgis()


def test_every_rule_layer_has_an_else_rule():
    for name in A.RULE_LAYERS:
        lyr = _layer(name, None)
        if lyr is None:
            continue
        rules = lyr.renderer().rootRule().children()
        assert rules[-1].isElse(), name


def _layer(name, path):
    if path is None:
        path = GPKG
    if not path.exists():
        pytest.skip("build/aero/aero.gpkg not built")
    lyr = QgsVectorLayer(f"{path}|layername={name}", name, "ogr")
    assert lyr.isValid(), name
    A.style(lyr, name)
    return lyr


@pytest.mark.parametrize("name", sorted(A.RULE_LAYERS))
def test_every_feature_matches_a_rule(name):
    lyr = _layer(name, GPKG)
    rules = [r for r in lyr.renderer().rootRule().children() if not r.isElse()]
    exprs = [QgsExpression(r.filterExpression()) for r in rules]
    ctx = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(lyr))
    unmatched = set()
    for f in lyr.getFeatures():
        ctx.setFeature(f)
        if not any(e.evaluate(ctx) for e in exprs):
            unmatched.add(f["name"] if "name" in lyr.fields().names() else f.id())
    assert not unmatched, f"{name}: drawn only by the ELSE rule: {sorted(map(str, unmatched))[:10]}"
