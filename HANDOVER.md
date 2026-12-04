# Handover: where to pick up

Updated 2026-12-04, after the organiser's round 4 review. [PLAN.md](PLAN.md) is the full record; this file says what to do next.

## Where we are

- Phases 0–2 are done. Phase 3 (cartography): round 4 is built and committed (`c8f9d5b`) and **has been reviewed by the organiser. None of the review points below is started.** Next work is round 5.
- Tests: 96 pass. A4 sheets and QGIS projects are in `build/chart/`.
- At the end of round 4, Colwell and Thorness Bay were still dropped by the renderer on the IoW square.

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

## To do next: round 5 (organiser's round 4 review, 2026-12-04)

"Organiser" lines are their points. "Note" lines are pointers or interpretations from the last session, not yet tried unless stated.

### First: QGIS

1. **Organiser: "No airspace is showing?"**
   - Note: where they saw this is not stated; it follows the QGIS point, so probably QGIS. The round 4 PDFs do show airspace. In `iow_west.qgs` and `bristol.qgs`, loaded headless in 3.44, all `aero` layers are valid, populated and visible.
   - Note: the organiser's saved copy `build/chart/iow_west-tmp.qgs.qgz` (theirs: do not overwrite or delete) was written by **QGIS 3.32.3**, older than the 3.40 that docs/QGIS.md asks for and the 3.44 that builds. Its layer paths, layer ticks and symbol colours look right, so the cause is not found.
   - Note: other possible cause: `aero-build` deletes and rewrites `aero.gpkg`, so a project open during a build can lose its aero layers. Ask the organiser, and consider upgrading their QGIS (or testing 3.32).
2. **Organiser: docs/QGIS.md says the scale must be set; fix the proportions so that zooming in and out keeps roads from becoming very thin.**
   - Note: try a symbology reference scale of 1:250,000 on every renderer (`QgsFeatureRenderer.setReferenceScale`) before saving the project. Check that labels, SVG markers and dash patterns scale too, that it works in the organiser's QGIS version, and that the PDF is unchanged. Then update docs/QGIS.md.

### Base map

3. **Organiser: the coastline is too thick, and tighter on our map than on the CAA one. Is there a high and low water mark? CAA/OS may use low water.**
   - Note: the line is 0.22 mm (`coastline` in `style.py`). It follows the Zoomstack `land` polygon, which should be mean high water, simplified at 20 m. Zoomstack `foreshore` (already read, drawn in sea blue) should be the strip between high and low water, so the outer edge of land plus foreshore would give low water. Confirm from the OS specification and overlay both on the chart scan before choosing. The 1:250k key (PLAN 3.4) shows foreshore with both water marks.
4. **Organiser: replace the "Lt Ho" and "Windmill" text with the legend's symbols.**
   - Note: original artwork, not copied from the chart (PLAN 9). `landmark` in `style.py`. "Power Sta" and "Hill fig" were not mentioned.
5. **Organiser: railway stations are more orange, `#db8b4a`.** Note: `C["station"]`.

### Airspace

6. **Organiser: surface tint.** "Although Bristol CTR wasn't shaded, ATZs should be, as they were previously. MATZ also shaded as before."
   - Note: `sfc_tint` (surface CAS and visible ATZs, alpha 34) and `matz_union` fill (alpha 26) are still in the build and project. In the round 4 renders the tint is very faint or hard to see (e.g. Netheravon ATZ). Compare with the round 2 and 3 colours (`git log -p airmap/render/aero_style.py`), and check together with item 1. The wording on Bristol CTR is ambiguous: ask whether it should be shaded.
7. **Organiser: airspace names are always on the inside edge; we show them on both sides.**
   - Note, interpretation: label only along a region's banded edges (inside the extremity, and the lower-base side of a level change), not also on the unshaded side of the same line (e.g. Solent "3500'-5500'" west of the Calbourne to Brighstone line). Regions with no banded edge in view still need a rule. `cas_label_lines` in `bands.py`.
8. **Organiser: alongside near-vertical lines, prefer writing top to bottom.** Note: QGIS curved labels follow line direction and upright rules; try orienting the label lines southwards and setting the upside-down label handling.
9. **Organiser: the thick shaded edges about 20% narrower, darker shade, slightly more transparent.**
   - Note: `WIDE_MM` 3.75 to 3.0, `NARROW_MM` 1.5 to 1.2; colours in `BAND`. P/R/D hatching (`PRD_MM`) was not mentioned. Labels are about 4 mm high with a 2.3 mm inset (`LABEL_INSET_MM`), so they will overhang a 3.0 mm band.
10. **Organiser: danger area border lines 50% thicker.** Note: 0.4 to 0.6 mm solid, 0.5 to 0.75 mm NOTAM dashes; the style is shared by P, R and D.
11. **Organiser: ATZ/MATZ dots 10% smaller, gap about equal to the dot, so more dots.** Note: `DOTS`: ATZ (1.6, 3.2) to about (1.44, 2.9); MATZ (1.5, 3.4) to about (1.35, 2.7).

### Obstacles and aerodromes

12. **Organiser: obstacle height figures bigger, generally north of the symbol; they are sometimes offset.**
    - Note: now 5 pt (about 8 pt was suggested) with `OrderedPositionsAroundPoint`, which moves them. Anchor above the symbol top (symbols are 6.4 to 8.8 mm tall, anchored at the bottom), with other positions only as a last resort. VRP box placement and bay names may need to allow for the larger figures.
13. **Organiser: runways on a purple airfield area should be white.** Note: `runway` and `field` styles in `aero_style.py`; runways without a field outline presumably stay coloured.
14. **Organiser: airfield names 66% of current size.** Note: `LABEL_PT["aerodrome"]` 12 to about 7.9 pt; disused (6 pt) not mentioned.
15. **Organiser: where there is no runway, show a small circle (purple, transparent shaded centre).** Note: replaces the solid minor-aerodrome disc; government aerodromes are magenta elsewhere, so confirm whether theirs stays magenta.

## Still open from earlier rounds

- **Rowridge masts** (1080 and 960) are unlit in the NATS data; the 2023 chart shows lights. Organiser to check a current chart; report to NATS if wrong.
- **Large water names** beyond The Solent: which ones (Bristol Channel, Southampton Water, ...)? Not yet answered. `reference/waters.yaml`.
- **Label placement:** Colwell and Thorness Bay; VRP boxes cut off at sheet edges; some bay names a little away from their bay.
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
