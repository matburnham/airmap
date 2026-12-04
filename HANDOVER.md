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
3. **Bands.** Make them half as wide again: wide 3.75 mm, narrow 1.5 mm. Keep each band wholly inside its airspace, put a darker line on the boundary itself, and keep the label text inside. **Ask the organiser first:** at a level change, does the narrow band go on one side (which one?) or does each side get its own? Today it is centred, half on each side.
4. **Class C.** Remove the C colour; there is no class C below FL195 in the UK. Make the build report or fail on any C.
5. **"LTMA"** for London TMA labels, as a special case in `bands.short_name`.
6. **Dots and lines.**
   - ATZ and MATZ: fewer, larger dots.
   - ATZ dots and restricted-area boundaries in #912958.
   - Danger-area dashes thicker and longer.
   - "Cleverer way" (the organiser's question): one option is to space the dots evenly around each circle. Dots per circle = round(circumference / interval), using a marker line with interval data-defined from `$length`, so the dots never bunch at the seam. Also consider `QgsMarkerLineSymbolLayer` placement `Interval` with offset along the line set to half the interval.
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

## Python versus QGIS for the style (organiser's question 7)

The style can live in two places:

- **Python** (now): code builds every symbol and label setting.
  - Good: every change is a diff in git; colours and widths are defined once; rules computed from data (class colours, label expressions) are easy; a rebuild is one command, so a round of edits is quick.
  - Bad: you cannot see a change until you re-render, and you cannot drag a slider.
- **QGIS Desktop** (QML style files): open the project, change a symbol, see it at once.
  - Good: much faster for trying how a symbol looks.
  - Bad: QML files are long XML and their diffs are hard to read; the same colour gets copied across many files unless project variables are used throughout; generated rules (one per class) must be kept in step by hand.

Recommendation: to try out how a symbol looks, open the generated project in QGIS Desktop and experiment. Then write the chosen values back into Python while the rules are still changing. Once the style settles at the end of Phase 3, decide whether to export QML (`layer.saveNamedStyle`) as the source. A small step that makes this easy: have `chart_sheet.py` save its project (`QgsProject.write("build/chart/<square>.qgz")`) so it can be opened in QGIS Desktop. That needs QGIS installed on the host or a container with a display.

## Things to know

- **QGIS labels.** A feature that matches no renderer rule is not labelled. A feature whose label text is NULL is not a label obstacle. Both are handled with an invisible symbol rule and a blocking label rule (PLAN 7.5).
- **PDF.** Keep it vector: colour alpha only (no layer opacity, blend modes or effects); `pdfimages -list` should list only the chart scan on review sheets.
- **Working agreements.** Commit each coherent step without being asked, staging specific files only. Never commit `data/`, `build/`, `one-off-data/` or `.env`.
- **Waiting on the organiser:** the PLAN 7.3 chart checks, and printing the Phase 0 check lines on the Brother printer (A3 then; A4 now matters more).
