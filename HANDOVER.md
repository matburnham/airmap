# Handover: where to pick up

Written 2026-12-05, after round 7. [PLAN.md](PLAN.md) is the full record (7.5); this file is the plan for the next session. Earlier handovers are in git (`git log -p HANDOVER.md`).

## Where we are

- Phases 0–2 done. Phase 3 round 6 reviewed as reasonable; round 7 built, **not yet reviewed**. Phase 4 started: `airmap sheet`.
- Round 7: ATZs inside stacked controlled airspace hidden; joined ATZs share an outline; coastline generalised; more map on the sheet; one settings file (`settings.yaml`); old outputs archived.
- 150 tests pass. QGIS 4.4.0 (`airmap-toolchain:2`). GPL-3.0-or-later.
- Nothing has been pushed to `origin`.

## For the organiser

1. Look at `build/chart/review_<square>.pdf` (eight squares; `southampton` and `bournemouth` are new) and `build/sheet/solent.pdf`.
2. Print a full sheet and measure both check lines. The upright one is now on the map, near its right edge.
3. Confirm the split of rules between `settings.yaml` and the code ([docs/DECISIONS.md](docs/DECISIONS.md)).

## Next work

- Full sheet: names inside airspace with no edge on the sheet; labels and VRP boxes cut at the edges; the warning box is taller than its text.
- Label placement design: [docs/OPUS_TASK.md](docs/OPUS_TASK.md) task A (task B, the safety review, sooner if sheets are to be shared). Not run.
- Seen in round 7, not changed: the Exbury Gardens narrow-gauge railway draws as a small black tangle (a rule dropping very small narrow-gauge systems would fix it).
- Open from round 5: rock ledges off Brook; unnamed dock roads at Portishead; Colwell Bay's name; Terrain 50 summits where VectorMap has no spot height.
- Tidy: remove candidates A to C and the two older sheet programs.
- From earlier rounds: Rowridge masts unlit in the NATS data (organiser to check a current chart); village names (Shalcombe, Mottistone, Yafford); frequencies and squawk codes; railway and road order; new review squares (TMZ, wind farm, cable, microlight site); ICAO codes; CONTRIBUTING.md; the PLAN 7.3 chart checks.

## How to run

```
bin/airmap aero-build                                      # about 1 min; read its warnings
bin/airmap compare-build --cand D --cand L --skip-terrain  # review squares' ground map (after aero-build)
bin/airmap --sh "python3 -m airmap.render.chart_sheet"     # build/chart/review_<square>.pdf and <square>.qgs
bin/airmap sheet --centre 50.85,-1.45 --paper a4 --name solent --title "Solent and Isle of Wight"   # about 3.5 min; --skip-terrain to repeat
bin/airmap --sh "python3 -m pytest -q tests"
```

Ad-hoc scripts go in `build/scratch/` and run with `PYTHONPATH=/work:$PYTHONPATH`. A change to the OSM filter needs the extract re-filtered (`bin/airmap fetch --only osm`).

To prove a change alters nothing: `build/scratch/full.sh <dir>` rebuilds everything and records data digests and sheet rasters; `build/scratch/diff.py <dir1> <dir2>` compares them. Builds repeat exactly.

## Things to know

- **Settings.** A new look or clutter value goes in `settings.yaml` and is declared in `airmap/settings.py`; read it with a literal name (`get("…")`, `group("…")`), or the every-setting-is-read test fails.
- **QGIS labels.** A feature that matches no renderer rule is not labelled. A feature whose label text is NULL is not a label obstacle. Both are handled with an invisible symbol rule and a blocking label rule (PLAN 7.5). `FromSymbolBounds` placement ignores a marker's bottom anchor (see the obstacle label distance in `style.py`; checked in 3.44).
- **PDF.** Keep it vector: colour alpha only. `pdfimages -list` lists nothing on a full sheet, and only the chart scan on a review sheet.
- **Style editing.** The organiser may experiment in QGIS Desktop ([docs/QGIS.md](docs/QGIS.md)); values are copied back into `settings.yaml`. `build/chart/iow_west-tmp.qgs.qgz` is the organiser's copy: do not overwrite or delete.
- **Working agreements.** PLAN 12.1. Never commit `data/`, `build/`, `one-off-data/` or `.env`.
