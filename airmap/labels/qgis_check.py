"""Ask QGIS which of the placer's labels it left unplaced (SAFETY_FIXES_2 fix 10b).

The placer chooses a stretch of line for an airspace name set along an edge (`label line`) and
a box for each pinned name (`label point`), but QGIS does the drawing, and draws nothing for a
curved name it cannot fit to the stretch. This renders only those layers with
``CollectUnplacedLabels`` on, as `labels/audit.py` does for a saved project, and returns the
`id` of each feature QGIS left unplaced, so the sheet can say so.
"""

NAMES = ("label point", "label line")


def unplaced(layers, extent, size_px, dpi, crs):
    """ids (the `id` field) of the features of the placer's label layers among `layers` that QGIS
    left unplaced. extent: QgsRectangle in `crs`; size_px: (width, height) of the picture, whose
    scale is extent width over (width in px / dpi) inches."""
    from qgis.core import QgsLabelingEngineSettings, QgsMapRendererSequentialJob, QgsMapSettings
    from qgis.PyQt.QtCore import QSize
    mine = [l for l in layers if l.name().replace("_", " ") in NAMES]
    if not mine:
        return set()
    ms = QgsMapSettings()
    ms.setLayers(mine)
    ms.setDestinationCrs(crs)
    ms.setExtent(extent)
    ms.setOutputSize(QSize(int(size_px[0]), int(size_px[1])))
    ms.setOutputDpi(dpi)
    ms.setFlag(QgsMapSettings.Flag.DrawLabeling, True)
    eng = ms.labelingEngineSettings()
    eng.setFlag(QgsLabelingEngineSettings.Flag.CollectUnplacedLabels, True)
    ms.setLabelingEngineSettings(eng)
    job = QgsMapRendererSequentialJob(ms)
    job.start()
    job.waitForFinished()
    res = job.takeLabelingResults()
    by_id = {l.id(): l for l in mine}
    out = set()
    for lp in res.allLabels():
        if lp.isUnplaced:
            lyr = by_id.get(lp.layerID)
            if lyr is not None:
                feat = lyr.getFeature(lp.featureId)
                if feat.isValid():
                    out.add(feat["id"])
    return out
