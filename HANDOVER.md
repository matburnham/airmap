# Handover: where to pick up

Written 2026-12-05, after round 6. [PLAN.md](PLAN.md) is the full record; this file says what to do next. Earlier handovers, with the organiser's round 5 points in full, are in git (`git log -p HANDOVER.md`).

## Where we are

- Phases 0–2 are done. Phase 3 (cartography): **round 6 is built, committed and awaiting the organiser's review.** Decisions and results are in PLAN 7.5.
- Tests: 127 pass. A4 sheets and QGIS projects are in `build/chart/`.
- Nothing has been pushed to `origin`.

## Round 6 against the organiser's round 5 points

| Point | State |
|---|---|
| 1 Cliffs | Coastal cliffs drawn from OSM |
| 2 Foreshore further out near Brook | **Open.** The chart there shows rock ledges offshore. Try OSM `reef` and `bare_rock` (needs the OSM filter widened and re-run) and VMD `foreshore`; neither checked |
| 3 More obstacle combining | Within 1.5 km of the tallest |
| 4 Move labels to reduce clutter | **Open.** Needs one placer (docs/OPUS_TASK.md, task A). PORTISHEAD, AVONMOUTH and the M5 AVON BRIDGE box (which covers the docks) are examples |
| 5 Roads near Portishead | Long private roads now count inside built-up areas. **Partly checked:** the dock area is mostly hidden by the VRP box, and unnamed dock roads are still left out |
| 6 "Power Station" at Portishead | Large stations only, labelled "Power Station". Portishead's is demolished and not in OSM, so nothing prints there |
| 7, 9 Smaller symbols and VRP crosshairs | Done |
| 8 Missing bay names | Partly: bay names now keep off landmark symbols. Colwell Bay still missing (competes with its neighbours); Herons Green and Villice Bays (Chew Valley Lake) have no place. Same cause as 4 |
| 10 Relief tints | Measured from the chart scans |
| 11 Spot heights | Prominence rule on trial (PLAN 7.5). Next: Terrain 50 summits where VectorMap has no point (Malvern 804) |
| 12 R101 and R104 | Hatched all over (P/R up to 50 km²) |
| 13 Runways | Thinner, edged |
| 14 Names inside unnamed airspace | With Phase 4 |

## Next

1. **Organiser's review of round 6**, and the choices in [docs/DECISIONS.md](docs/DECISIONS.md): where style lives, which rules the organiser tunes, code licence.
2. **QGIS 4.4** (below).
3. **Sheet command for any point in GB** (agreed next milestone): `airmap sheet --centre ... --paper ...`, building the ground map for the sheet's extent, with graticule and marginalia (scale, check lines, AIRAC date, data versions, attributions, "not for navigation", warnings). Part of PLAN 7 Phase 4.
4. Label placement: after docs/OPUS_TASK.md task A.
5. Tidy before or with Phase 4: remove candidates A to C and the two older sheet programs; names that describe purpose.

## QGIS 4.4

The organiser runs 4.4 on Windows. Official images `qgis/qgis:4.4.0` (and `-trixie`, `-resolute`) exist. A trial image is built with the same Dockerfile and only the `FROM` line changed (`build/scratch/Dockerfile.q4`, tag `airmap-toolchain:q4`; run with `AIRMAP_IMAGE=airmap-toolchain:q4 bin/airmap ...`). QGIS 4 uses Qt 6, so PyQt enum names and removed APIs in `airmap/render/` are the likely breakages. Run the tests and compare all six PDFs before switching, and pin by digest. The reference scale was checked in 3.44 only. `build/chart/iow_west-tmp.qgs.qgz` is the organiser's copy (3.32.3): do not overwrite or delete.

## Still open from earlier rounds

- **Rowridge masts** (1080 and 960) are unlit in the NATS data; the 2023 chart shows lights. Organiser to check a current chart; report to NATS if wrong.
- **VRP boxes cut off at sheet edges.**
- **Village names** (Shalcombe, Mottistone, Yafford unnamed).
- **Frequencies** on airspace and aerodrome labels: agree the choosing rule; find the source of squawk codes.
- **Railway and road order** against the chart.
- **New review squares** (TMZ, major wind farm, cable, microlight site) from Mapwarper maps 52827 and 52830.
- **Later:** ICAO codes; QML export; CONTRIBUTING.md.
- **Waiting on the organiser:** the PLAN 7.3 chart checks, and printing the Phase 0 check lines on the Brother printer.

## How to run

```
bin/airmap aero-build                                      # build/aero/aero.gpkg + report.md (about 1 min); read its warnings
bin/airmap compare-build --cand D --cand L --skip-terrain  # base map, names, landmarks (after aero-build)
bin/airmap --sh "python3 -m airmap.render.chart_sheet"     # build/chart/review_<square>.pdf and <square>.qgs
bin/airmap --sh "python3 -m pytest -q tests"
```

Base-map data per square is in `build/compare/<square>/`. Relief and spot height changes need `compare-build` without `--skip-terrain`. Ad-hoc scripts go in `build/scratch/` and run with `PYTHONPATH=/work`.

Key files:
- [airmap/issues.py](airmap/issues.py): warnings about unfamiliar source data.
- [airmap/dimensions.py](airmap/dimensions.py): sizes shared by build and drawing.
- [airmap/aero/bands.py](airmap/aero/bands.py): banding geometry, P/R/D hatching, airspace label lines.
- [airmap/render/aero_style.py](airmap/render/aero_style.py), [style.py](airmap/render/style.py): styles.
- [airmap/render/chart_sheet.py](airmap/render/chart_sheet.py): review sheet and QGIS project.
- [airmap/build/candidates.py](airmap/build/candidates.py), [waters.py](airmap/build/waters.py): base-map recipes and names.
- [airmap/build/terrain.py](airmap/build/terrain.py): relief and spot heights.
- A change to the OSM filter needs the extract re-filtered from `data/cache/osm/` (`bin/airmap fetch --only osm`).

## Things to know

- **QGIS labels.** A feature that matches no renderer rule is not labelled. A feature whose label text is NULL is not a label obstacle. Both are handled with an invisible symbol rule and a blocking label rule (PLAN 7.5). `FromSymbolBounds` placement ignores a marker's bottom anchor (see the obstacle label distance in `style.py`).
- **PDF.** Keep it vector: colour alpha only (no layer opacity, blend modes or effects); `pdfimages -list` should list only the chart scan on review sheets.
- **Style editing.** The organiser may adjust the style in QGIS Desktop ([docs/QGIS.md](docs/QGIS.md)); Python is still the source, and reading changes back is not written.
- **Working agreements.** PLAN 12.1. Never commit `data/`, `build/`, `one-off-data/` or `.env`.
