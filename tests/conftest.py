"""One QGIS application for the whole test session (a second one in the same process crashes)."""
import pytest


@pytest.fixture(scope="session")
def qgis_app():
    pytest.importorskip("qgis.core")
    from qgis.core import QgsApplication
    app = QgsApplication([], False)
    app.initQgis()
    yield app
