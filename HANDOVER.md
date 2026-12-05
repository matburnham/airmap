# Handover: where to pick up

Written 2026-12-05, after the organiser's round 5 review. [PLAN.md](PLAN.md) is the full record; this file says what to do next. Earlier handovers are in git (`git log -p HANDOVER.md`).

## Where we are

- Phases 0–2 are done. Phase 3 (cartography): round 5 is built, committed (`a4aa5cb`) and **reviewed. None of the review points below is started.**
- Tests: 101 pass. A4 sheets and QGIS projects are in `build/chart/`.

## Suggested order

1. ~~Documentation of the code (item A)~~ written: [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md). **Awaiting the organiser's reading**; its section 11 asks four questions that may change what follows.
2. QGIS 4.4 (item B): do before more style tuning, so tuning happens in the version the organiser sees.
3. Round 6 changes (items 1–13).
4. Close Phase 3: walk through PLAN 6.1 with the organiser.
5. Phase 4, the sheet product: full A4/A3 sheets at 1:250,000 with marginalia, `airmap sheet --centre ... --paper ...`, rebuild on a new AIRAC cycle (PLAN 7). The organiser will print full A4 sheets, not the small review squares, so consider bringing a first full A4 sheet forward.

"Organiser" lines are their points. "Note" lines are pointers or interpretations, not tried unless stated.

## A. Documentation (written 2026-12-05, awaiting review)

**Organiser: "I'd like some documentation on what the code does and how it works so that I can see if we're where I want to be on that front."**

- [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md), written for the organiser. Update it when the pipeline, sources or our own rules (its section 6) change.
- Related open decisions: Python or QGIS/QML as the style source (PLAN 5.1, 7.5), a `style.yaml`, reading QGIS edits back, README/LICENSE/CONTRIBUTING.

## B. QGIS 4.4

**Organiser: runs QGIS 4.4 on Windows. "Some of the discrepancies will be fonts but there are others. Should the build use 4.4?"**

- Note, recommendation: yes if a usable 4.4 image exists, so that the PDF and the organiser's screen come from the same version. The build is on 3.44.16 (`docker/Dockerfile`, pinned by digest). Not checked: whether an official `qgis/qgis` 4.4 image exists; what breaks (QGIS 4 uses Qt 6, so PyQt enum names and removed APIs in `airmap/render/` are the likely places). Try it as a second image tag, run the tests, and compare all six PDFs before switching. Check disk space first.
- Ask for a screenshot showing the other differences, with the fonts installed (docs/QGIS.md has Windows steps), and **Project > Layouts > review sheet** beside the PDF. This machine has no QGIS Desktop.
- The reference scale (symbols and labels scale with zoom) was checked in 3.44 only.
- `build/chart/iow_west-tmp.qgs.qgz` is the organiser's copy (3.32.3): do not overwrite or delete.

## Round 6 changes (organiser's round 5 review, 2026-12-05)

### Coast

1. **Organiser: "Coast seems reasonable. The OS/CAA chart includes some depiction of cliffs (e.g. IoW near Brook). Do we have data to do that too?"**
   - Note: OSM `natural=cliff` is already extracted and classified (127 pieces on the IoW square) but not drawn (PLAN 6.2: patchy and plentiful inland; needs a selection rule). Try coastal cliffs only (near the coastline, minimum length). OS sources for cliffs not checked. Moving cliffs into v1 changes PLAN 6.1/6.2.
2. **Organiser: near Brook the coastline is better, but the CAA chart's foreshore still extends further out.**
   - Note: ours is the Zoomstack `foreshore` polygon. The chart there appears to show rock ledges (legend: "flat rock"). Compare VMD `foreshore`, and OSM reef/bare rock; neither checked.

### Labels and clutter

3. **Organiser: combine more obstacle heights into multiple obstacles showing only the highest.**
   - Note: now within 500 m (`obstacle_groups.combine`); turbines and cables are excluded. Avonmouth (Bristol square) is the example. Agree a larger distance or an overlap-on-paper rule; the tallest must always be the one printed.
4. **Organiser: move labels to reduce clutter, "all labels", so long as they stay near enough.** Examples: AVONMOUTH towards the water; PORTISHEAD west over the sea.
   - Note: QGIS places most labels; VRP boxes and bay names are placed by the build. A general solution probably means build-side placement for aerodrome and town names too (candidate positions with costs, preferring water, as `vrp_place.py`). Obstacle figures currently may overlap other text.
5. **Organiser: some roads are missing near the power station at Portishead.**
   - Note: Zoomstack `Minor` plus named Open Roads links of 900 m or more outside towns (`candidates.named_roads`). Find the missing links in Open Roads and see why they are excluded.
6. **Organiser: tiny text "power station" would be useful** (at Portishead).
   - Note: the chart prints "Power Station" with a small square there. We print "Power Sta" (4.5 pt, purple, diamond) from OSM `power=plant`; check whether Portishead's is in the data at all.
7. **Organiser: windmill and lighthouse symbols smaller and thinner.** Note: `LANDMARK_MM` 3.2 in `style.py`; stroke widths in `symbols/lighthouse.svg` and `windmill.svg`.
8. **Organiser: can accept choosing among bay names if the data gives nothing to select by. But there is spare space on the Bristol chart for a bay name and nothing shows.**
   - Note: find which Open Names bays fall in that square and why each is rejected (`candidates.place_over_water`: 2.5 km reach, land fraction, VRP and obstacle boxes, airspace strips; or dropped by QGIS). Obstacle boxes were added as obstructions in round 5. Colwell Bay (IoW) is also still missing.
9. **Organiser: VRP crosshairs about 50% of their size.** Note: `MARKER_MM` 3.2 in `vrp_place.py` (to 1.6); box positions follow from it.

### Relief and spot heights (Malvern sheet)

10. **Organiser: "The ground height reference is off between the CAA chart and ours. Have we got the same scheme?"**
    - Note: band boundaries are 200, 400, 600, 800, 1000, 1400 ft and 200 ft contours, as transcribed from the 1:250k key (PLAN 3.4; `terrain.BANDS`). The colours were chosen by eye, and on the round 5 sheet ours look much paler than the chart, especially the higher bands. Re-read the key's tint boxes (including whether 200–400 is visibly tinted), sample the chart scan, and compare the same hills.
11. **Organiser: some spot heights differ; is it the dataset or a calculation?** 1394 agrees; chart 672, ours 673; chart 1114, ours 1109; chart 937 missing from ours; our 466 not on the chart.
    - **Organiser (after "we show only the highest point within 5 km"): "I wonder if there's something about smaller heights having less credence. We don't need to replicate CAA/OS charts exactly, but having similar features is a good starting point."**
    - Checked: heights are surveyed OS VectorMap District points in **whole metres**, converted to feet: 205 m = 672.6 (673), 338 m = 1108.9 (1109), 142 m = 465.9 (466). Rounding explains up to about 2 ft, not 1109 against 1114.
    - Checked: the 5 km rule (`terrain.vmd_spots`) drops 937 (VMD 932 ft, 2.5 km from 1109) and keeps 466.
    - Analysed (Malvern only; script in `build/scratch/spot/analyse.py`, not committed): the chart prints six heights, 1394, 1114, 937, 804, 672, 602. Prominence (height above the saddle to higher ground, from Terrain 50) is at least 198 ft for all six; 466 and our other low extras are under 100 ft.
    - **804 has no VMD point** (nearest is 3.7 km away, 443 ft); Terrain 50's summit there is exactly 804 ft. The earlier note that the 5 km rule dropped it was wrong (that was another 804 ft point elsewhere).
    - **Proposal (not implemented, not yet agreed):** keep VMD points with prominence of 150 ft or more, highest first, at least 2 km apart. On Malvern: 11 shown (as now), all five chart heights that VMD holds (now four), shown: 1394 1171 1109 932 804 692 673 669 627 600 322 (this 804 is the other point). Then consider adding a Terrain 50 summit where a prominent hill has no VMD point (chart 804). Fitted to one square: check on others, including low ground (Isle of Wight), where 150 ft may leave too few.

### Airspace and aerodromes

12. **Organiser: R101 and R104 on the Reading chart should be hatched completely, not just at the edges.**
    - Note: now an inside band of 2.5 mm (`bands.prd_bands`, `PRD_MM`). Check on the chart which areas are fully hatched (all restricted and prohibited, or by size) and what danger areas do, then confirm the rule.
13. **Organiser: white runways are a little too prominent: thinner, with a magenta or blue edge as appropriate.** Note: 0.8 mm white, rule "on field" in the `runway` style in `aero_style.py`; needs `category` for the edge colour.

### Agreed, lower priority

14. **Airspace areas with no name on a sheet:** add a label inside them. Organiser: yes, but full A4 sheets make it less necessary. Do with Phase 4, where the sheet extent is known.
    - Seen on the Bristol square: Cardiff CTA 3000' and 4000', and Bristol CTA 2000'.

## Still open from earlier rounds

- **Rowridge masts** (1080 and 960) are unlit in the NATS data; the 2023 chart shows lights. Organiser to check a current chart; report to NATS if wrong.
- **Large water names** beyond The Solent: which ones (Bristol Channel, Southampton Water, ...)? `reference/waters.yaml`.
- **VRP boxes cut off at sheet edges.**
- **Village names** (Shalcombe, Mottistone, Yafford unnamed).
- **Frequencies** on airspace and aerodrome labels: agree the choosing rule; find the source of squawk codes.
- **Railway and road order** against the chart.
- **New review squares** (TMZ, major wind farm, cable, microlight site) from Mapwarper maps 52827 and 52830.
- **Later:** ICAO codes; QML export; README.md, LICENSE.md, CONTRIBUTING.md (to discuss).
- **Waiting on the organiser:** the PLAN 7.3 chart checks, and printing the Phase 0 check lines on the Brother printer.

## How to run

```
bin/airmap aero-build                                      # build/aero/aero.gpkg + report.md (under 1 min)
bin/airmap compare-build --cand D --cand L --skip-terrain  # base map, names, landmarks (after aero-build)
bin/airmap --sh "python3 -m airmap.render.chart_sheet"     # build/chart/review_<square>.pdf and <square>.qgs
bin/airmap --sh "python3 -m pytest -q tests"
```

Base-map data per square is in `build/compare/<square>/`. Relief and spot height changes need `compare-build` without `--skip-terrain` (about 4 minutes).

Key files:
- [airmap/aero/bands.py](airmap/aero/bands.py): banding geometry, P/R/D hatching, airspace label lines.
- [airmap/render/aero_style.py](airmap/render/aero_style.py): aeronautical style.
- [airmap/render/style.py](airmap/render/style.py): base-map style, VRPs, obstacles, landmarks.
- [airmap/render/chart_sheet.py](airmap/render/chart_sheet.py): review sheet and QGIS project.
- [airmap/build/candidates.py](airmap/build/candidates.py): base-map recipes and bay names.
- [airmap/build/terrain.py](airmap/build/terrain.py): relief and spot heights.
- [airmap/aero/vrp_place.py](airmap/aero/vrp_place.py): VRP boxes; obstacle symbol and figure sizes.
- A change to the OSM filter needs the extract re-filtered from `data/cache/osm/` (`bin/airmap fetch --only osm`).

## Things to know

- **QGIS labels.** A feature that matches no renderer rule is not labelled. A feature whose label text is NULL is not a label obstacle. Both are handled with an invisible symbol rule and a blocking label rule (PLAN 7.5). `FromSymbolBounds` placement ignores a marker's bottom anchor (see the obstacle label distance in `style.py`).
- **PDF.** Keep it vector: colour alpha only (no layer opacity, blend modes or effects); `pdfimages -list` should list only the chart scan on review sheets.
- **Style editing.** The organiser may adjust the style in QGIS Desktop ([docs/QGIS.md](docs/QGIS.md)); Python is still the source, and reading changes back is not written.
- **Working agreements.** Commit each coherent step without being asked, staging specific files only. Never commit `data/`, `build/`, `one-off-data/` or `.env`.
