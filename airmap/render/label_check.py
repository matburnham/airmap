"""Read back which airspace names QGIS actually placed on a sheet (SAFETY_FIXES 8).

The build assumes an airspace is named where a label line or a name point lies in it, but
QGIS may still decline to place that label. The sheet is drawn once to find out, and any
airspace left without a name is named inside it, or reported.
"""
from qgis.core import Qgis, QgsMapRendererSequentialJob, QgsMapSettings, QgsRectangle
from qgis.PyQt.QtCore import QSize

from airmap.build.area import SCALE

NAME_LAYERS = ("aero cas_label_line", "aero cas_label_point", "airspace names inside")
DPI = 150


def placed_names(project, layers, crs, half_w, half_h):
    """[(label, geometry)] for every airspace-name label placed when the map (the given
    layers, top first, centred on 0, 0 with half-extents in metres) is drawn at 1:250,000;
    label is the airspace's label text, geometry the label's outline in map metres."""
    ms = QgsMapSettings()
    ms.setLayers(layers)
    ms.setDestinationCrs(crs)
    ms.setExtent(QgsRectangle(-half_w, -half_h, half_w, half_h))
    px = DPI / 25.4 / (SCALE / 1000)          # pixels in a metre of ground
    ms.setOutputSize(QSize(round(2 * half_w * px), round(2 * half_h * px)))
    ms.setOutputDpi(DPI)
    ms.setLabelingEngineSettings(project.labelingEngineSettings())
    ms.setFlag(Qgis.MapSettingsFlag.DrawLabeling, True)
    job = QgsMapRendererSequentialJob(ms)
    job.start()
    job.waitForFinished()
    results = job.takeLabelingResults()
    by_id = {l.id(): l for l in layers if l.name() in NAME_LAYERS}
    out = []
    for pos in results.allLabels():
        lyr = by_id.get(pos.layerID)
        if lyr is None or pos.isUnplaced:
            continue
        f = lyr.getFeature(pos.featureId)
        if not f.isValid():
            continue
        out.append((f["label"], _shape(pos.labelGeometry)))
    return out


def _shape(geometry):
    from shapely import wkb
    return wkb.loads(bytes(geometry.asWkb()))
