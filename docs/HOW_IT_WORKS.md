# What airmap does and how it works

Describes the code as it stands on 2026-12-08 (Phase 3, round 14; Phase 4 started; fourth safety review done). [PLAN.md](../PLAN.md) is the
record of requirements and decisions; this page is the overview.

## 1. Where it stands

**You can now:**

- download all the source data and build the aeronautical data for the whole of Great Britain;
- make an A4 or A3 sheet at 1:250,000 centred anywhere in it (`airmap sheet`), as a vector PDF with
  a QGIS project;
- make A4 review sheets (CAA chart beside ours, 26 km squares);
- make web tiles of a region with a viewer (`airmap tiles`), deployed on Dokploy for the Solent.

**Not yet,** before a sheet is fit to hand out:

| Missing | Note |
|---|---|
| A safety review that finds nothing serious | Four runs done and the fourth fix plan built ([SAFETY_FIXES_4.md](archive/SAFETY_FIXES_4.md)); the fifth run ([TASK_B_RUN5.md](TASK_B_RUN5.md)) is next. The deployed web map shows airspace: do not announce it yet |
| Review by the organiser of the label placer and the full sheets | Built, partly looked at |
| Printed check | The 100 mm lines were the right size on the first Solent sheet; later sheets not re-measured |
| National web map | `airmap tiles` covers one region ([deploy/README.md](../deploy/README.md)) |
| Rebuild on a new AIRAC cycle | Not yet tried (next: 2026-12-24) |
| Task overlay, 1:200,000 | After version 1 |

## 2. The pipeline

```
 fetch            downloads from NATS, OS and OpenStreetMap into data/
   │
   ├─ aero-build      airspace, MATZ, sites, aerodromes, obstacles, VRPs (all GB, under 1 min)
   │                  → build/aero/aero.gpkg, report.md
   │
   ├─ compare-build   ground map, relief, names, landmarks (one square at a time)
   │                  → build/compare/<square>/*.gpkg        (needs aero-build first)
   │
   ├─ chart_sheet     review squares: styles both and lays out the page
   │                  → build/chart/review_<square>.pdf and <square>.qgs
   │
   ├─ sheet           a full sheet: ground map for the area, placer, QGIS layout
   │                  → build/sheet/<name>.pdf, <name>.qgs, <name>_edges.gpkg, <name>_labels.json
   │
   └─ tiles           the same style as web tiles of a region, placed in blocks
                      → build/web/<name>/publish/ (PMTiles, info file, viewer)
```

Sheets and tiles stop if `aero-build` was not run on the data last fetched.

Everything runs in a Docker container (QGIS 4.4, GDAL, fixed fonts), so a build does not depend
on what is installed on the computer.

| Step | Command |
|---|---|
| Download | `bin/airmap fetch` |
| Get the CAA chart squares for comparison | `bin/airmap reference` |
| Aeronautical build | `bin/airmap aero-build` |
| A full sheet (after the aeronautical build; a few minutes) | `bin/airmap sheet --centre 50.85,-1.45 --paper a4 --name solent` (`--portrait`, `--title`) |
| Ground map | `bin/airmap compare-build --cand D --cand L` (add `--skip-terrain` if relief is unchanged) |
| Web tiles of a region, and their viewer | `bin/airmap tiles --bbox=-2.2,50.5,-0.7,51.2 --name solent` |
| Review sheets | `bin/airmap --sh "python3 -m airmap.render.chart_sheet"` |
| Tests | `bin/airmap --sh "python3 -m pytest -q tests"` |

The names `compare-build`, "D" and "L" are left over from choosing the ground map: D is the mix
you picked, L is the landmarks. Only A (the base D is built on) and D remain in
`build/candidates.py`; B and C were removed. Renaming these is on the tidy list (section 10).

## 3. Where the data comes from

| Source | Supplies | Updated |
|---|---|---|
| NATS AIP dataset (AIXM) | Airspace, licensed aerodromes and runways | 28-day AIRAC cycle |
| NATS obstacle dataset | Obstacles of 328 ft AGL and above | AIRAC |
| NATS VRP dataset | Visual reference points | Its own dates |
| NATS aerosite list (CSV) | Unlicensed, military and disused sites, heliports | Its own date |
| AIP pages ENR 2.2 and 5.5 | MATZs; glider, microlight, parachute and hang-glider sites | AIRAC |
| OS Open Zoomstack | Land, foreshore, water, woodland, roads, railways, stations, power lines | OS releases |
| OS VectorMap District | Built-up areas (from buildings), spot heights | OS releases |
| OS Terrain 50 | Relief tints and contours | OS releases |
| OS Open Roads, Open Rivers, Open Names | Roundabouts, junction numbers, extra village roads, river, lake and bay names | OS releases |
| OS 1:250k raster gazetteer | Which town and village names to print | OS releases |
| OpenStreetMap | Lighthouses, windmills, hill figures, power stations, motorway services, runways, airfield outlines, disused railways | Continuous; we take a dated copy |

The CAA chart scan and legend are used to compare by eye only. Nothing is traced or copied, and
the scan appears only on your local review sheets.

Downloads are checked against published checksums where there are any, and recorded in
`data/manifest.json`. The data takes about 26 GB.

## 4. The aeronautical build

This is the safety-relevant part. Its guiding rule is to **warn rather than stop** (your
decision, round 6): when a new cycle holds something the code has not seen before, the build
carries on, does the most cautious thing it can, and says so. Warnings are printed in red with the
notes at the foot of a full sheet (the map is shortened to make room). A sheet prints only the warnings that concern its area, with what does not fit on the pages after the map (as many as the warnings need), and the review sheets print theirs too. "INCOMPLETE SHEET" (and the viewer's "INCOMPLETE MAP") is said when any effect says NOT DRAWN, NOT PRINTED, MAY BE MISSING, MAY BE HIDDEN, HARD TO READ or WRONG, in capitals (`airmap/issues.py` `ALARMS`, `incomplete`). A sheet merges more than 20 warnings of one problem and effect that concern it into one line that names the first 10 ("24 obstacles items: UK0230A002F, … and 14 more"); the header and the viewer count items, not lines. They are also listed first in `build/aero/report.md` and shown on the screen. **Read them before
printing: a sheet can now be made with an item missing or the wrong shape.**

| Unfamiliar thing | What happens |
|---|---|
| A new kind of airspace | Drawn, dashed, with a "?" before its name |
| An unknown height unit, or a controlled-airspace class the chart does not draw (G, B, none) | Drawn as an unknown area (dashed, "?"), over the airspace below it. It never stands in for the surface, so it hides no ATZ and replaces no region |
| An item (airspace, obstacle, aerodrome, site, VRP, MATZ) outside 16 W to 8 E, 48 to 63 N | **Not drawn** |
| Limits that make no sense (base at or above the top, a top or a base under 500 ft that is not at or above the surface: a flight level written in feet, a flight level over FL660) | Drawn as an unknown area (dashed, "?") and warned; never dropped as "above the chart" |
| An obstacle lighting flag other than YES or NO | Drawn **lit** (a pilot looks for the light), warned |
| An obstacle with a missing unit, or a height over its elevation | No unit: **not drawn**. Height over elevation: drawn as published, warned |
| A site name matching more than one kind pattern | Drawn as the first kind, warned. "HANG GLIDER SITE" matches only the hang-glider pattern |
| Geometry that cannot be read | That item is **not drawn** |
| An arc that does not join up | Drawn as published; "shape may be wrong" |
| A changed non-standard MATZ remark | The old exception is applied; check it |
| A new non-standard MATZ | Drawn with the standard shape |
| A sporting site of a kind not known | Drawn as a magenta ring with a "?" and its name |
| A launch marker not known, e.g. "(WINCH)" or "(W/T)" | Drawn as a winch site, with its cable altitude, and warned; other bracketed text (place names) is left alone |
| A bad obstacle record, or a MATZ or site table row that cannot be read | **Not drawn**, and named |
| A "follow the coast" boundary that cannot be traced | Straight line kept, "SHAPE WRONG" |
| A coast boundary that crosses sea or is much longer than the straight line | Drawn along the coast, warned until `reference/coast_checked.yaml` records someone comparing it with the chart |
| An airspace name the placer could not place, or that QGIS did not draw on the stretch the placer chose (`labels/qgis_check.py` renders the placer's layers and asks) | The placer names the airspace inside if there is room (150 mm² or more shown) when it could not place an edge name; a label not placed, a name QGIS did not draw, a limit not printed, and a figure cut by the frame are each a sheet warning ("NOT PRINTED"); a label printed over a symbol says which ("MAY BE HIDDEN"), and two labels that overlap "MAY BE HARD TO READ". All of them make the sheet INCOMPLETE |
| An unknown site kind | Drawn as a magenta ring and "?", with its name; warned. With a winch marker it is drawn "with its cable altitude"; without one the warning says a cable altitude MAY BE MISSING (a hang-glider site is always a winch site), and the sheet is INCOMPLETE |
| A height above ground | Printed as "700' AGL" |
| A MATZ centre | Compared with the aerodrome of the same name, from another source: over 2 km apart is warned "POSITION MAY BE WRONG" (on 2026-11-26 the furthest is Leuchars, 1.5 km; a centre wrong by under 2 km passes). A MATZ with no aerodrome of its name is warned "centre not checked". Nothing else checks it |
| A VRP position | Compared with its aerodrome (over 60 km is warned) and with `reference/vrp_positions.json` (over 100 m from the position recorded for that name is warned). A VRP whose name is not in that file is checked only against its aerodrome, so a new VRP wrong by under 60 km passes |
| An obstacle of 1,077 ft or more written in metres | **Passes.** The unit checks catch a bulk fault and a single height under 328 ft, but a tall mast written in metres (five on 2026-11-26) prints at about 30% of its height with no warning. Not checked on purpose: the AIP is regulated data and comparing with an earlier cycle would warn on every real change ([SAFETY_FIXES_4.md](archive/SAFETY_FIXES_4.md)) |

It still **stops** when a whole source is unusable: a missing file or failed download check; a source
that parses to nothing, or to under half the count found on 2026-11-26 (a changed namespace or format);
or one with over 1% of its items (and more than one) outside the box above (swapped latitude and longitude, including the VRPs and MATZ centres); or obstacles with over 1% under 300 ft above ground (heights in metres), a median height outside 300 to 600 ft, or over 1% higher above ground than their elevation plus 50 ft (columns exchanged). The build also stops when `reference/airspace_areas.json` or `reference/vrp_positions.json` is missing, unreadable, empty or in an older form (an area entry without one of `type`, `name`, `lower`, `upper`, `ident`, `km2`, `bbox`; a VRP entry that is not a `[lon, lat]` pair): a check that is off silently is worse than none. Re-record with `python3 -m airmap.aero.shapes record`. A sheet or the tiles also stop when the aeronautical build is not of the data fetched (`build/aero/report.json` `sources` against `data/manifest.json`): run `bin/airmap aero-build`. Any other
difference from the 2026-11-26 counts is a warning on every sheet, until `airmap/aero/sanity.py`
(`EXPECTED`) is updated for the new cycle. Every rule-drawn layer also has an ELSE rule that draws a
value the style does not know in the "unknown" colour, because QGIS would otherwise draw nothing.

A changed *shape* warns too (`airmap/aero/shapes.py`): an outline repaired by dropping 0.05 km² or more;
an area that differs from the cycle checked on 2026-11-26 by over 2% and 0.5 km², or an edge of its bounds that
moved more than 250 m (`reference/airspace_areas.json`: each airspace is found by its identifier, else by type,
name, base and designator; one in neither is warned "not in the cycle checked", and a recorded one no longer
drawn "MAY BE MISSING"); and a different number of arcs sweeping over 180° (an arc's direction
comes only from how its angles are written). What it does not see: a change inside the bounds that keeps the area within 2%. The areas file is re-recorded, like `EXPECTED`, when a new
cycle has been checked: `python3 -m airmap.aero.shapes record`. Until then a cycle's real changes warn on
every sheet that reaches them.

| Item | What the code does |
|---|---|
| Airspace choice | A fixed table says, for each kind in the data, drawn or not drawn and why. Drawn if the base is 5000 ft or below, or FL55 unless a higher minimum altitude applies. Drone zones are never drawn |
| Shapes | Arcs, circles and lines of latitude are computed from the AIXM |
| Coast boundaries | Where the data has a straight line but means "along the coast", the OS coastline replaces it. One general method, which follows the side the data names ("along the east coast") and crosses between islands at the narrowest point. Unusually long results are listed to check |
| ATZs | Hidden when controlled airspace covers it all the way from the ground to its top, volumes stacked without a gap. Zones that adjoin keep the line between them; the dots are placed so that none overlap |
| Labels | "D SFC-FL105"; "+" instead of the upper limit from FL195; danger areas by identifier and upper limit, with OCNL form; broken boundary if active only by NOTAM |
| MATZ | Built from the ENR 2.2 table; exceptions in `reference/matz_overrides.yaml` |
| Sites | From ENR 5.5, with winch cable altitude |
| Aerodromes | AIP and aerosite list merged; category (civil, military, heliport, disused); runway shapes from the AIP, otherwise hard runways from OpenStreetMap |
| Obstacles | Cranes left out. Neighbouring masts merged into one symbol at the highest. Wind farms formed from turbines close together. Cable spans **inferred** from points, because the data does not say which join |
| Great Britain only | Northern Ireland, Isle of Man and Channel Islands removed, but not airspace that reaches onto a GB sheet |

Every run writes `build/aero/report.md`: warnings, counts checked against the sources, and lists of every
judgement call (multi-class airspace, coast fixes, hidden ATZs, merged obstacles and aerodromes,
inferred cables). It is the thing to skim after a new AIRAC cycle.

It also works out some **chart geometry**: the tint bands inside controlled airspace, the hatching
on danger areas, where airspace names run, and where each VRP name box goes.

## 5. The ground map

OS data is too detailed or too raw for 1:250,000, so each layer is generalised: creeks too
narrow to draw filled and the coastline smoothed, nearby buildings merged into built-up areas, small woods and lakes dropped, lines simplified and smoothed. Names
are thinned, bay names moved onto water, river names added, and large waters (The Solent, Lyme
Bay) lettered along their length.

## 6. Which choices are ours

Where the chart's rule is not published, we chose one. These are the ones most likely to explain
a difference from the CAA chart. Those marked *settings* are values in
[settings.yaml](../settings.yaml) under the section shown: edit, rebuild and look.

| Subject | Our rule now | Where |
|---|---|---|
| Spot heights (trial) | Surveyed OS points on summits standing 150 ft or more above the saddle to higher ground; 2 km apart | *settings* `rules.spot_heights` |
| Coastline | Creeks under 60 m wide filled, simplified at 25 m, corners rounded; all islands and rocks kept | *settings* `rules.coast` |
| Relief | Contours every 200 ft; tint boundaries from the 1:250k key; colours measured from the chart scan | `build/terrain.py`; colours *settings* `ground` |
| Town and village names | Those on the OS 1:250k map. All towns; a village needs 25 buildings within 500 m and 2.5 km clearance | *settings* `rules.places` |
| Built-up areas | Gaps to 160 m closed; down to 0.025 km² with 12 buildings; small ones widened | *settings* `rules.built_up` |
| Woods and lakes | Dropped below 0.08 km² and 0.04 km² | *settings* `rules.woods`, `rules.lakes` |
| Roads | Zoomstack classes, plus named local roads of 900 m or more outside towns, and private roads of that length anywhere (docks, works) | *settings* `rules.roads` |
| Roundabouts | Motorway, A and B roads; closer than 350 m, only the largest | *settings* `rules.roundabouts` |
| Disused railways | Groups under 2 km dropped | *settings* `rules.disused_railways` |
| Coastal cliffs | OpenStreetMap cliffs within 150 m of the coast, 500 m or more in total | *settings* `rules.cliffs` |
| Bay names | Nearest clear water within 2.5 km, otherwise dropped | *settings* `rules.bay_names` |
| Large water names | Waters 8 km or more across, spread along their length | *settings* `rules.large_waters` |
| Power stations | 100 MW or more, or a 0.1 km² site if no figure; no solar, wind, hydro or biogas | *settings* `rules.power_stations` |
| Obstacle merging | Masts within 1.5 km of the tallest (turbines and cables excluded) | `aero/obstacle_groups.py` |
| Wind farms | 3 or more turbines within 1 km of each other; major from 10 | `aero/obstacle_groups.py` |
| Cables | Pylon points up to 2.5 km apart are joined | `aero/obstacle_groups.py` |
| Aerodrome merging | Same site if within 500 m and sharing a name word | `aero/aerodromes.py` |
| Untagged runways | Assumed hard if 1000 m or more at military, disused or licensed fields | `aero/aerodromes.py` |
| Airspace bands | 3.0 mm wide, 1.2 mm at level changes, on the side with the lower base | `aero/bands.py` |
| Hatching | Prohibited and restricted areas of 50 km² or less hatched all over; otherwise a band | `aero/bands.py` |
| Airspace names | As published, except that the London TMA prints as LTMA (your choice) | `aero/bands.py` |
| Site circles | 1 NM radius (measured from the chart) | `render/aero_style.py` |
| Symbols, colours, line widths, type sizes | Our own drawings, adjusted over your reviews | *settings* `ground`, `air`, `sheet`; drawings in `render/symbols/` |

**Hand-made content.** The one place left where something about a particular feature is typed in
is `reference/matz_overrides.yaml`. These do not come from your review comments: the AIP
describes a few MATZs only in free-text remarks (Warton's rectangle, Mildenhall's wider stub),
which have to be read by a person. If a remark changes, the build warns. What came from your
comments is now a general rule: coast boundaries and large water names. LTMA stays as the one
airspace abbreviation, by your choice; VRP boxes shorten "RAILWAY STATION" to "RLWY STN".

## 7. Drawing the chart

QGIS draws the map, controlled by Python code, and writes a vector PDF with embedded fonts. Each
sheet uses its own projection centred on it, so true north is up.

Two things matter when judging or changing the look:

- **Colours, widths, sizes and clutter rules are in [settings.yaml](../settings.yaml).** Which
  feature gets which style stays in Python (`render/style.py`, `render/aero_style.py`). You can
  experiment in QGIS Desktop ([QGIS.md](QGIS.md)), but changes are copied back by hand; the next
  build overwrites the project.
- **Labels are placed in two ways.** On a sheet the build's placer (`airmap/labels/`, design in
  [LABELS.md](LABELS.md)) fixes VRP boxes, towns, villages, aerodromes, airspace names, sites,
  obstacles, landmark words, water names and spot heights, and QGIS only draws them where told.
  QGIS still places road numbers, river names and contour figures each time it draws (and every
  label on review squares and web tiles), and may drop a label that does not fit. A name the
  placer could not fit is listed in `build/sheet/<name>_labels.json` and the layer `label dropped`
  of the saved project. This is why a name can be in the data but not on the sheet.

## 8. The code

About 11,000 lines of Python in `airmap/` and 3,500 of tests (`tests/`). Docstrings at the top of
each file say what it is for.

**Command line.** `bin/airmap` runs `python3 -m airmap` inside the container; `airmap/__main__.py`
holds the commands `fetch`, `reference`, `aero-build`, `compare-build`, `sheet` and `tiles`.

| Folder or file in `airmap/` | Role |
|---|---|
| `fetch/` | Downloads: `nats.py`, `os_open.py`, `osm.py`; checksums, manifest and disk-space guard in `common.py` |
| `airac.py`, `paths.py`, `dimensions.py` | AIRAC cycle dates; folder names; paper sizes shared by build and drawing |
| `settings.py` | Loads and checks `settings.yaml`; the declared list of settings (a setting not read in code fails a test) |
| `issues.py` | Collects the warnings about unfamiliar source data; which effects make a sheet INCOMPLETE |
| **`aero/`** | **The aeronautical build** (section 4) |
| `aero/build.py` | Runs the rest, writes `build/aero/aero.gpkg`, `report.md` and `report.json` |
| `aero/aixm.py`, `select.py`, `coast.py` | Read airspace; choose what is drawn; fix "along the coast" boundaries |
| `aero/enr22.py`, `enr55.py` | Read MATZs and sporting sites from the AIP pages |
| `aero/aerodromes.py`, `obstacle_groups.py`, `gb.py` | Aerodrome merging; obstacle grouping, wind farms, cables; the GB filter |
| `aero/sanity.py`, `shapes.py` | Whole-source checks (counts, boxes, units); airspace shapes against `reference/airspace_areas.json` |
| `aero/bands.py`, `vrp_place.py` | Airspace bands, hatching and label lines; VRP name wrapping and trial positions |
| **`build/`** | **The ground map** (section 5) |
| `build/compare.py`, `area.py`, `gio.py` | Per-square and per-area build; sheet projection; file reading and writing |
| `build/candidates.py`, `generalise.py`, `waters.py` | Ground map recipes (largest file; names describe phases); generalising; water names |
| `build/terrain.py`, `landmarks.py`, `obstacles.py` | Relief and spot heights; OpenStreetMap features; obstacle reader |
| **`labels/`** | **The label placer** (design: [LABELS.md](LABELS.md)) |
| `labels/run.py` | Runs the placer for a page; names airspace inside where no edge carries it |
| `labels/kinds.py`, `candidates.py`, `formats.py` | The labels of each kind, the positions each may take, every text format |
| `labels/scene.py`, `costmap.py`, `graticule.py`, `page.py`, `model.py` | What a label must keep off; the page in millimetres; the data structures |
| `labels/solve.py`, `measure.py` | Choosing positions; measuring text with QGIS |
| `labels/write.py`, `draw.py` | Writing the choice as layers QGIS draws, and their styles |
| `labels/audit.py`, `qgis_check.py`, `check_pdf.py` | Checks after drawing: what QGIS dropped, did not draw, or printed outside its box |
| **`render/`** | **Drawing** (section 7) |
| `render/sheet.py` | Full sheet: graticule, notes, warnings, combined scale and check lines |
| `render/sheet_edges.py` | What a sheet's edges cut: puts VRP boxes inside the frame, asks the placer for the sheet's names |
| `render/chart_sheet.py`, `panels.py` | Review sheet and QGIS project; layers and page items the sheets share |
| `render/style.py`, `aero_style.py`, `symbols/` | Styles for the ground map and for airspace; our symbol drawings (SVG) |
| `web/` | Web tiles by latitude (`tiles.py`, `tilemath.py`); the viewer itself is in `deploy/web/` |
| `reference/mapwarper.py` | Fetches and aligns the CAA chart squares |

Outside `airmap/`:

| Folder or file | What it is |
|---|---|
| `settings.yaml` | Colours, widths, sizes and clutter rules |
| `reference/` | Hand-kept data: MATZ exceptions, coast boundaries checked, the airspace areas and VRP positions the build compares with, the review squares' list |
| `tests/` | The automated tests |
| `docker/`, `fonts/`, `bin/` | The toolchain image, bundled fonts, the launcher |
| `deploy/` | The web map's server (Dokploy compose file, viewer) |
| `docs/` | This page, DECISIONS, LABELS, WEB, QGIS, KNOWN_ISSUES; `docs/archive/` holds finished plans; the task B findings and the current fix plan |
| `PLAN.md`, `HANDOVER.md` | The record of requirements and decisions (PLAN); where the last session stopped (HANDOVER) |
| `spike/` | The first trial, kept for reference |
| `data/`, `build/`, `one-off-data/` | Downloads and outputs; never committed. `build/README` does not exist yet: the current outputs are listed in HANDOVER |

## 9. What is tested

367 automated tests, all passing (`bin/airmap --sh "QT_QPA_PLATFORM=offscreen python3 -m pytest -q tests"`).

| Well covered | Thin or not covered |
|---|---|
| Reading airspace, including the five ways the data can mislead | The appearance of anything: judged only by your reviews |
| MATZ shapes and exceptions; ENR 5.5 sites and winch altitudes | Relief tints and contours: no tests (spot height selection has some) |
| Coast boundary walking; vertical limits and labels; warnings on bad data | The full builds from download to PDF: run by hand |
| Airspace banding and label lines; the placer's kinds, solver and warnings; tiles and tile blocks | Positions on the printed page (checked by `check_pdf` and by eye) |
| Aerodrome merging, obstacle grouping, wind farms, cables | Printing at true size on your printer (still to be measured) |
| Choosing the right AIRAC download; every safety check has a test, and damaged copies of the data were built by hand in four review runs | Rebuilding on a new AIRAC cycle (not yet tried) |

Many tests use the real 2026-11-26 data and expect its counts and features, so some may need
updating when the cycle changes.

## 10. Weaknesses and debts

- **The full sheet is new.** The ground map is rebuilt for each sheet (a few minutes for A4),
  and only the Solent and Farnborough have been looked at. A national build has not been timed.
- **Review history shows in the code:** some names describe phases rather than purpose (`candidate_a` and `candidate_d` in `build/candidates.py`, `ROUND` in `chart_sheet.py`, `compare-build`). Worth tidying before the whole-codebase review.
- **Generalisation is simple.** No displacement of roads from railways or coast, as a
  cartographer would do.
- **OpenStreetMap is uneven**, so landmarks, cliffs, runways, airfield outlines and disused
  railways may be missing or odd in places.
- **Known data gaps:** obstacles below 328 ft AGL; things on the CAA chart that are in none of
  our sources (Clutton Hill, Strensham heliport, the demolished Portishead power station);
  unlit Rowridge masts as the data has them.
- **Not shown at all:** magnetic variation, danger area prefixes and frequencies, kite, HIRTA,
  gas and laser sites, navaids, rock ledges, inland cliffs, marsh and sand. Full list in
  [PLAN.md](../PLAN.md) 6.2.

## 11. Open questions

[DECISIONS.md](DECISIONS.md): whether the split of rules between the settings file and the code is
right.
