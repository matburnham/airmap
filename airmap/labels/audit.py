"""Ask QGIS which labels of a saved project it placed and which it dropped, by layer.

    bin/airmap --sh "python3 -m airmap.labels.audit build/chart/bristol.qgs [out.json]"

The map item of the project's first layout is rendered with ``CollectUnplacedLabels`` on.
The result is printed and, when a second path is given, written as JSON
(docs/LABELS.md 7.2).
"""
import json
import os
import sys
from collections import Counter


def audit(qgs, dpi=300):
    """Return {layer name: {"placed": n, "dropped": n, "dropped_text": [...]}} for a project."""
    from qgis.core import (QgsApplication, QgsProject, QgsMapRendererSequentialJob,
                           QgsLabelingEngineSettings, QgsLayoutItemMap, QgsMapSettings)
    from qgis.PyQt.QtCore import QSizeF
    QgsApplication.setPrefixPath("/usr", True)
    app = QgsApplication([], False)
    app.initQgis()
    p = QgsProject.instance()
    if not p.read(qgs):
        raise SystemExit(f"cannot read {qgs}")
    layout = p.layoutManager().layouts()[0]
    mp = next(i for i in layout.items() if isinstance(i, QgsLayoutItemMap) and i.layers())
    px = QSizeF(mp.rect().width() * dpi / 25.4, mp.rect().height() * dpi / 25.4)
    ms = mp.mapSettings(mp.extent(), px, dpi, True)
    ms.setFlag(QgsMapSettings.Flag.DrawLabeling, True)
    eng = ms.labelingEngineSettings()
    eng.setFlag(QgsLabelingEngineSettings.Flag.CollectUnplacedLabels, True)
    ms.setLabelingEngineSettings(eng)
    job = QgsMapRendererSequentialJob(ms)
    job.start()
    job.waitForFinished()
    res = job.takeLabelingResults()
    names = {lay.id(): lay.name() for lay in p.mapLayers().values()}
    placed, dropped, text = Counter(), Counter(), {}
    for lp in res.allLabels():
        n = names.get(lp.layerID, lp.layerID)
        if lp.isUnplaced:
            dropped[n] += 1
            text.setdefault(n, []).append(lp.labelText.replace("\n", " "))
        else:
            placed[n] += 1
    return {n: {"placed": placed[n], "dropped": dropped[n], "dropped_text": sorted(text.get(n, []))}
            for n in sorted(set(placed) | set(dropped))}


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    out = audit(argv[0])
    for n, v in out.items():
        print(f"{n:28} placed {v['placed']:4}  dropped {v['dropped']:4}  {v['dropped_text'][:6]}")
    if len(argv) > 1:
        with open(argv[1], "w") as f:
            json.dump(out, f, indent=1, ensure_ascii=False)
    sys.stdout.flush()
    os._exit(0)   # QGIS segfaults on shutdown after printing; harmless (docs/LABELS.md 7.2)


if __name__ == "__main__":
    main(sys.argv[1:])
