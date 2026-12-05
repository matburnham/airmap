# Handover: where to pick up

Updated 2026-12-05, after round 5 was built. [PLAN.md](PLAN.md) is the full record; this file says what to do next.

## Where we are

- Phases 0–2 are done. Phase 3 (cartography): **round 5 is built and awaits the organiser's review** (PLAN 7.5 lists the changes).
- Tests: 101 pass. A4 sheets and QGIS projects are in `build/chart/`.
- Colwell Bay is still dropped by the renderer on the IoW square (Thorness Bay now shows).

## How to run

```
bin/airmap aero-build                                      # build/aero/aero.gpkg + report.md (about 17 s)
bin/airmap compare-build --cand D --cand L --skip-terrain  # base map, roundabouts, names, landmarks (after aero-build)
bin/airmap --sh "python3 -m airmap.render.chart_sheet"     # build/chart/review_<square>.pdf and <square>.qgs
bin/airmap --sh "python3 -m pytest -q tests"
```

Base-map data per square is already built in `build/compare/<square>/`. Rebuild it with `bin/airmap compare-build` (about 4 minutes).

Key files:
- [airmap/aero/bands.py](airmap/aero/bands.py): banding geometry. Widths are in `WIDE_MM`, `NARROW_MM` and `PRD_MM`.
- [airmap/render/aero_style.py](airmap/render/aero_style.py): aeronautical style. Colours are in `AC`, `BAND` and `TEXT`.
- [airmap/render/style.py](airmap/render/style.py): base-map style.
- [airmap/render/chart_sheet.py](airmap/render/chart_sheet.py): the review sheet. The page size comes from `compare_sheet.PAGE_W`/`PAGE_H`, and the notes text is in `NOTES`.
- [airmap/aero/build.py](airmap/aero/build.py): `cas_label`, `_upper_plus`.
- [airmap/aero/vrp_place.py](airmap/aero/vrp_place.py): VRP box positions and weights.
- [airmap/build/candidates.py](airmap/build/candidates.py): base-map recipes (villages, named roads, disused rail, water names).
- A change to the OSM filter needs the extract re-filtered from `data/cache/osm/` (done for railways on 2026-12-04; `bin/airmap fetch --only osm` does it too).

## To do next

1. **Organiser review of round 5.**
2. **Airspace regions with no name on a sheet.** Names are now on shaded edges only, so a region whose shaded edges are all off the sheet gets none: Cardiff CTA 3000' and 4000' (north of Bristol CTR, 4000' covering about 140 km2 of the Bristol square). Bristol CTA 2000' also has too little line in view there. Proposed: a horizontal label inside any region a sheet would otherwise leave unnamed (needs sheet-aware placement). Not agreed.
3. **QGIS formatting differs from the PDF** (organiser, 2026-12-05). Cause not confirmed. The saved copy `build/chart/iow_west-tmp.qgs.qgz` (theirs: keep) was written by 3.32.3; they also have 4.4. This build machine has no QGIS Desktop and no Fira fonts installed, so find out where they run QGIS and whether the fonts are installed there. Compare **Project > Layouts > review sheet** with the PDF; ask for a screenshot. 4.4 is untested.
4. **Coast** to be judged: if still tighter than the chart, options are moving the black line to the low water edge (floats far out on the Severn mudflats) or a seaward offset.
5. **Clutter seen in round 5:** Avonmouth heliport name under obstacle figures (Bristol); obstacle figures may overlap other text.

## Still open from earlier rounds

- **Rowridge masts** (1080 and 960) are unlit in the NATS data; the 2023 chart shows lights. Organiser to check a current chart; report to NATS if wrong.
- **Large water names** beyond The Solent: which ones (Bristol Channel, Southampton Water, ...)? Not yet answered. `reference/waters.yaml`.
- **Label placement:** Colwell Bay; VRP boxes cut off at sheet edges; some bay names a little away from their bay.
- **Village names** (Shalcombe, Mottistone, Yafford unnamed).
- **Frequencies** on airspace and aerodrome labels (AIXM ATC services link to airspaces): agree the choosing rule; find the source of squawk codes.
- **Reading changes back from QGIS**; consider a `style.yaml`.
- **Railway and road order** against the chart.
- **New review squares** (TMZ, major wind farm, cable, microlight site) from Mapwarper maps 52827 and 52830.
- **Close Phase 3:** go through PLAN 6.1 with the organiser.
- **Later:** ICAO codes; QML export; README.md, LICENSE.md, CONTRIBUTING.md (to discuss).

## Style: Python kept in sync with a QGIS project (decided 2026-12-04)

The organiser wants to adjust the style by eye in QGIS Desktop, not describe every change in words. Python stays the source while the rules are changing, and a QGIS project is kept in step with it.

Plan:
1. **Python to QGIS (done).** `chart_sheet.py` writes `build/chart/<square>.qgs` (plain XML, relative paths) with our layers named ("aero cas_band", "D road") and the chart scan switched off. Open it from the repository folder.
2. **The organiser edits it** in QGIS Desktop (colours, widths, dot sizes and spacing, dash patterns, label sizes) and saves.
3. **QGIS back to Python.** A small script reads the saved project and reports what changed per layer and rule, e.g. "aero airspace / ATZ: marker size 0.55 -> 0.9, interval 1.1 -> 2.0". The values are then copied into Python by hand or by the script.
   - Easiest if the adjustable values move out of code into one file (e.g. `airmap/render/style.yaml`: colours, widths, sizes, intervals). The script then updates that file.
   - The organiser can also edit that file directly and re-render.
4. **Option:** QGIS project colours and variables (`project_color('atz')`) for shared colours, so one change in QGIS updates every symbol that uses it (PLAN 5.1).

Instructions for the organiser: [docs/QGIS.md](docs/QGIS.md). The data paths in it must resolve: open from the repository root, or write relative paths.

Later (end of Phase 3): decide whether the QML/QGIS files become the source and the Python only assembles them.

## Things to know

- **QGIS labels.** A feature that matches no renderer rule is not labelled. A feature whose label text is NULL is not a label obstacle. Both are handled with an invisible symbol rule and a blocking label rule (PLAN 7.5).
- **PDF.** Keep it vector: colour alpha only (no layer opacity, blend modes or effects); `pdfimages -list` should list only the chart scan on review sheets.
- **Working agreements.** Commit each coherent step without being asked, staging specific files only. Never commit `data/`, `build/`, `one-off-data/` or `.env`.
- **Waiting on the organiser:** the PLAN 7.3 chart checks, and printing the Phase 0 check lines on the Brother printer (A3 then; A4 now matters more).
