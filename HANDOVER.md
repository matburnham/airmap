# Handover: where to pick up

Updated 2026-12-04, end of the Phase 3 round 1 session. [PLAN.md](PLAN.md) is the full record; this file says what to do next.

## Where we are

- Phases 0–2 are done. Phase 3 (cartography) has had one review round.
- Round 1 built the CAA-style aeronautical layer: controlled-airspace tint banding, airspace labels, ATZ, MATZ, P/R/D, TMZ/RMZ, aerodromes with runway patterns, sites, wind farms (PLAN 7.5).
- The organiser reviewed round 1. Their changes are listed below and in PLAN 7.5 under "Round 1 review". **None of them is implemented yet.**
- All work is committed; the last commits are `91492fe`, `71e37d5` and `a109e4c`. Tests: 76 pass.

## How to run

```
bin/airmap aero-build                                      # build/aero/aero.gpkg + report.md (about 17 s)
bin/airmap --sh "python3 -m airmap.render.chart_sheet"     # build/chart/review_<square>.pdf (about 12 s)
bin/airmap --sh "python3 -m pytest -q tests"
```

Base-map data per square is already built in `build/compare/<square>/`. Rebuild it with `bin/airmap compare-build` (about 4 minutes).

Key files:
- [airmap/aero/bands.py](airmap/aero/bands.py): banding geometry. Widths are in `WIDE_MM`, `NARROW_MM` and `PRD_MM`.
- [airmap/render/aero_style.py](airmap/render/aero_style.py): aeronautical style. Colours are in `AC`, `BAND` and `TEXT`.
- [airmap/render/style.py](airmap/render/style.py): base-map style.
- [airmap/render/chart_sheet.py](airmap/render/chart_sheet.py): the review sheet. The page size comes from `compare_sheet.PAGE_W`/`PAGE_H`, and the notes text is in `NOTES`.
- [airmap/aero/build.py](airmap/aero/build.py): `cas_label`, `_upper_plus`.

## Round 2: to do, roughly in order

1. **A4 review sheets.** Give `chart_sheet.py` its own A4 page: one square per page, chart beside ours or chart above ours. A 26 km square is 104 mm, so two side by side fit across A4 landscape (297 mm).
2. **Revert the "+" rule.** Print "+" only when the upper limit is FL195 or above; otherwise print both limits ("SFC-FL105", "1500'-FL105"; LTMA "2500'+"). Fix `_upper_plus` in `build.py`, PLAN 2.4 and the tests. Commit `c117f12` had this rule before `a11ebf9` changed it.
3. **Bands.** Make them half as wide again: wide 3.75 mm, narrow 1.5 mm.
   - Draw each band wholly inside its airspace, with a darker line on the boundary itself.
   - **Decided:** at a level change, the narrow band lies wholly on the side with the **lower base**; it hints that the airspace on that side is lower. (Today it is centred, half on each side.) In `cas_bands`, for each level-change line find the two regions it separates and buffer only into the lower-based one: (line buffered by the full narrow width) ∩ that region.
   - Labels always sit inside the airspace they describe: the label lines already run inside each region; check this after the band change.
4. **Class C.** Remove the C colour; there is no class C below FL195 in the UK. Make the build report or fail on any C.
5. **"LTMA"** for London TMA labels, as a special case in `bands.short_name`.
6. **Dots and lines.**
   - ATZ and MATZ: fewer, larger dots.
   - ATZ dots and restricted-area boundaries in #912958.
   - Danger-area dashes thicker and longer.
   - The dots do not bunch; that was not a problem. The organiser's "cleverer way" question was about giving style feedback without describing every change in words: see the style section below.
7. **P/R/D hatching.** Hatch only along the outside of the union of adjoining areas, so D123, D125 and D128 near Netheravon do not double up. Do this in `bands.py`: band = union minus the union buffered inwards, coloured per area. Keep each area's own boundary line.
8. **Road labels.**
   - Draw road numbers in the road's colour.
   - Drop labels where cluttered. Options: stop allowing overlap; lower the priority; set "label every part" off.
9. **Layer order.**
   - Railways and roads: check against the chart which goes over which. Zoomstack has no bridge or tunnel levels, so this may be a cartographic choice rather than data.
   - Power lines on top of the features they cross.
10. **Roundabouts.** Open Roads `form_of_way` = 'Roundabout' (56,912 links) can mark them, e.g. a small ring symbol at roundabout clusters. Roads currently come from Zoomstack, so join by position or take the roundabouts from Open Roads.
11. **Motorway services "S" diamond.** No OS source. Use OSM `highway=services`: add it to the OSM tag filter in `airmap/fetch/osm.py`, then classify it in `landmarks.py`.
12. **New review squares** for TMZ, major wind farm, cable crossing and microlight site. Use the northern sheets, Mapwarper maps 52827 and 52830. `reference/squares.yaml` takes a `map` id per square; check that `airmap/reference/mapwarper.py` fetches the control points for a new map id.
13. **Later:** ICAO codes and frequencies on aerodrome labels (wanted, not urgent); QML export (below).

Then re-render, commit, record the round in PLAN 7.5 and hand the sheets to the organiser.

## Style: Python kept in sync with a QGIS project (decided 2026-12-04)

The organiser wants to adjust the style by eye in QGIS Desktop, not describe every change in words. Python stays the source while the rules are changing, and a QGIS project is kept in step with it.

Plan:
1. **Python to QGIS.** `chart_sheet.py` also writes `build/chart/<square>.qgz` with every layer styled; the layers carry clear names ("aero cas_band", "D road").
2. **The organiser edits it** in QGIS Desktop (colours, widths, dot sizes and spacing, dash patterns, label sizes) and saves.
3. **QGIS back to Python.** A small script reads the saved project and reports what changed per layer and rule, e.g. "aero airspace / ATZ: marker size 0.55 -> 0.9, interval 1.1 -> 2.0". The values are then copied into Python by hand or by the script.
   - Easiest if the adjustable values move out of code into one file (e.g. `airmap/render/style.yaml`: colours, widths, sizes, intervals). The script then updates that file.
   - The organiser can also edit that file directly and re-render.
4. **Option:** QGIS project colours and variables (`project_color('atz')`) for shared colours, so one change in QGIS updates every symbol that uses it (PLAN 5.1).

The organiser needs QGIS Desktop on their machine to open the `.qgz`. The data paths in it must resolve: open from the repository root, or write relative paths.

Later (end of Phase 3): decide whether the QML/QGIS files become the source and the Python only assembles them.

## Things to know

- **QGIS labels.** A feature that matches no renderer rule is not labelled. A feature whose label text is NULL is not a label obstacle. Both are handled with an invisible symbol rule and a blocking label rule (PLAN 7.5).
- **PDF.** Keep it vector: colour alpha only (no layer opacity, blend modes or effects); `pdfimages -list` should list only the chart scan on review sheets.
- **Working agreements.** Commit each coherent step without being asked, staging specific files only. Never commit `data/`, `build/`, `one-off-data/` or `.env`.
- **Waiting on the organiser:** the PLAN 7.3 chart checks, and printing the Phase 0 check lines on the Brother printer (A3 then; A4 now matters more).
