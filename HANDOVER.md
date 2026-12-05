# Handover: where to pick up

Written 2026-12-05, after the organiser saw the first full A4 sheet ("Solent sheet looks good"). [PLAN.md](PLAN.md) is the full record; this file is the plan for the next session. Earlier handovers, including the state of every round 5 point, are in git (`git log -p HANDOVER.md`).

## Where we are

- Phases 0–2 done. Phase 3 round 6 reviewed as reasonable. Phase 4 started: `airmap sheet` (`airmap/render/sheet.py`).
- 130 tests pass. The build is on QGIS 4.4.0 (`airmap-toolchain:2`), the organiser's version. Code is GPL-3.0-or-later.
- Nothing has been pushed to `origin`.
- **None of the work below is started.**

## Plan, in this order

The chart changes come first, so that the settings-file move can then be checked as changing nothing.

### 1. No ATZ marking where controlled airspace covers it (Southampton, Bournemouth)

- Organiser: "Airfields like Southampton and Bournemouth sitting inside their own CTR don't have ATZs marked." Read as: they should not be marked. The CAA scan shows no ATZ dots at either; our sheet draws them.
- Cause (checked): `airmap/aero/build.py` (about line 210) hides an ATZ only if **surface-based** CAS with a ceiling at or above the ATZ top covers it. These ATZ tops are 2038 and 2044 ft, the CTRs stop at 2000, and Solent CTA 2 (2000–5500) sits on top. Both ATZs are wholly inside that stacked column.
- Fix generally: hide an ATZ wholly inside controlled airspace that is continuous from the surface to the ATZ top (surface volume, plus volumes whose base is at or below the ceiling beneath). An ATZ under a CTA with a gap below it is still shown.
- Update the PLAN 2.4 wording; add tests (a stacked case and a gap case). The report lists hidden ATZs: check each newly hidden one against the chart. `sfc_tint` follows `atz_hidden` already.

### 2. One outline for ATZs that overlap or touch (Lee-on-Solent and Fleetlands)

- Organiser: "Where ATZs join like at Lee-on-Solent/Fleetlands don't show a mess of both sets of dots on the join. Merge them into a single coherent set."
- Add an `atz_union` layer in `airmap/aero/bands.py`, as `matz_union` does (visible ATZs only); draw the dots from it and drop the ATZ rule from the `airspace` renderer in `aero_style.py`. Keep any per-ATZ labels on the original rows. Check dot direction (`forceRHR`), dot spacing at the corners of the join, and the tint.
- The CAA scan seems to keep some dots inside this join; the organiser wants them merged regardless.

### 3. More map on the full sheet

- Organiser: "Maximise the use of the A4/A3 sheet. Compress the scale and wording into the bottom to allow more map."
- Now (`airmap/build/area.py`): margins 6 mm, a check-line column of 8 mm, a bottom strip of 32 mm (landscape) or 44 mm (portrait). The A4 landscape map is 277 × 166 mm on a 297 × 210 page.
- Aim: a strip of about 15 mm landscape (about 22 portrait) and no separate column. Ideas: notes in small type over the full width in two or three columns; one combined km/NM scale bar; the level check line sharing a row with the scale; the upright check line on or just inside the map frame (Phase 0 used a narrow white panel inside the map edge).
- Keep everything PLAN 2.1 requires, including both 100 mm check lines, with type no smaller than about 5 pt. Do not go inside the 6 mm printer margin without a print test.
- Check A4 and A3, both orientations, with a warning box present. Update `tests/test_sheet.py`. Report the map size gained.

### 4. One settings file

- Organiser: "Move to a single settings file", with the losses limited as set out in [docs/DECISIONS.md](docs/DECISIONS.md).
- File: `settings.yaml` at the repository root, commented, in sections by what is drawn.
- In it: colours, line widths, symbol and type sizes (from `render/style.py`, `render/aero_style.py`, `dimensions.py`, and the sheet layout), and the **appearance and clutter rules**: spot heights, town and village selection, built-up areas, woods and lakes, roads, roundabouts, disused railways, cliffs, power stations, bay and water names.
- Stays in code: which airspace is drawn, height limits, MATZ exceptions, wind farms and cables, obstacle and aerodrome merging, which features get which style, label wording and priorities, airspace geometry. **This split of rules was proposed to the organiser and not separately confirmed:** say so when reporting.
- Limiting the losses (all required):
  - one loader with a declared list of settings: name, type, allowed range;
  - the build **stops** on an unknown, missing, wrongly typed or out-of-range setting, naming it (this is our own file, so stop, not warn);
  - no defaults hidden in code: the file is the only source;
  - a test that every setting in the file is actually read;
  - each setting named for what it draws, with a comment, including the reason where a review set it ("organiser, round 3");
  - values worked out from other values stay in code.
- Method: render all six review sheets and the Solent sheet twice to confirm rendering repeats exactly; keep those as the baseline; move one section at a time and require no pixel differences.
- Then update HOW_IT_WORKS (sections 6, 8, 10), docs/QGIS.md (where tuned numbers go), docs/DECISIONS.md and PLAN 5.1 (which still says QML is the style source).

## Looking at results

- Latest CAA-versus-ours comparisons: `build/chart/review_<square>.pdf` for `iow_west`, `salisbury_plain`, `reading`, `bristol`, `malvern` and `portland`. The PDFs in `build/aero/` and `build/compare/` are from earlier phases.
- No comparison square covers Southampton, Lee-on-Solent or Bournemouth. Add squares to `reference/squares.yaml` (for example centred 50.87, -1.25 and 50.79, -1.84), run `bin/airmap reference <id>`, build and render them.

## After this

- Organiser to print a full sheet and measure both check lines.
- Full sheet: names inside airspace with no edge on the sheet; labels and VRP boxes cut at the edges; an A3 has never been rendered.
- Label placement design: [docs/OPUS_TASK.md](docs/OPUS_TASK.md) task A (task B, the safety review, sooner if sheets are to be shared).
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

Ad-hoc scripts go in `build/scratch/` and run with `PYTHONPATH=/work`. A change to the OSM filter needs the extract re-filtered (`bin/airmap fetch --only osm`).

## Things to know

- **QGIS labels.** A feature that matches no renderer rule is not labelled. A feature whose label text is NULL is not a label obstacle. Both are handled with an invisible symbol rule and a blocking label rule (PLAN 7.5). `FromSymbolBounds` placement ignores a marker's bottom anchor (see the obstacle label distance in `style.py`; checked in 3.44).
- **PDF.** Keep it vector: colour alpha only. `pdfimages -list` lists nothing on a full sheet, and only the chart scan on a review sheet.
- **Style editing.** The organiser may experiment in QGIS Desktop ([docs/QGIS.md](docs/QGIS.md)); changes are copied back by hand. `build/chart/iow_west-tmp.qgs.qgz` is the organiser's copy: do not overwrite or delete.
- **Working agreements.** PLAN 12.1. Never commit `data/`, `build/`, `one-off-data/` or `.env`.
