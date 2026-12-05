# What airmap does and how it works

Describes the code as it stands on 2026-12-05 (Phase 3, round 5). [PLAN.md](../PLAN.md) is the
record of requirements and decisions; this page is the overview.

## 1. Where it stands

**You can now:** download all the source data, build the aeronautical data for the whole of
Great Britain, build the ground map for chosen squares, and produce A4 review sheets (CAA chart
beside ours, 26 km squares at 1:250,000) and a QGIS project for each.

**You cannot yet:** produce a flyable sheet. In particular:

| Missing | Note |
|---|---|
| A sheet for an area and paper size of your choosing | No `airmap sheet` command. Areas are the six squares in `reference/squares.yaml` |
| Marginalia | No scale bar, check lines, "actual size" note, AIRAC date, data versions, attributions, "not for navigation", or list of hazards not shown |
| Latitude/longitude graticule | Tried in the first spike only |
| Warning when data has expired | |
| Task overlay, web version, 1:200,000 | After version 1 |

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
   └─ chart_sheet     styles both and lays out the page
                      → build/chart/review_<square>.pdf and <square>.qgs
```

Everything runs in a Docker container (QGIS 3.44, GDAL, fixed fonts), so a build does not depend
on what is installed on the computer.

| Step | Command |
|---|---|
| Download | `bin/airmap fetch` |
| Get the CAA chart squares for comparison | `bin/airmap reference` |
| Aeronautical build | `bin/airmap aero-build` |
| Ground map | `bin/airmap compare-build --cand D --cand L` (add `--skip-terrain` if relief is unchanged) |
| Review sheets | `bin/airmap --sh "python3 -m airmap.render.chart_sheet"` |
| Tests | `bin/airmap --sh "python3 -m pytest -q tests"` |

The names `compare-build`, "D" and "L" are left over from choosing the ground map: D is the mix
you picked, L is the landmarks. A, B and C are the rejected candidates and the code for them is
still there (D is built on top of A).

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

This is the safety-relevant part. Its guiding rule is to **stop rather than guess**: a kind of
airspace it has not seen before, an unknown unit or geometry, a changed "non-standard" MATZ
remark, or a height-above-ground limit that would print as an altitude all fail the build.

| Item | What the code does |
|---|---|
| Airspace choice | A fixed table says, for each kind in the data, drawn or not drawn and why. Drawn if the base is 5000 ft or below, or FL55 unless a higher minimum altitude applies. Drone zones are never drawn |
| Shapes | Arcs, circles and lines of latitude are computed from the AIXM |
| Coast boundaries | Where the data has a straight line but means "along the coast", the OS coastline replaces it. Two (Raasay, Cape Wrath) are routes set by hand in `coast.py` |
| ATZs | Hidden when wholly inside controlled airspace that reaches the ground |
| Labels | "D SFC-FL105"; "+" instead of the upper limit from FL195; danger areas by identifier and upper limit, with OCNL form; broken boundary if active only by NOTAM |
| MATZ | Built from the ENR 2.2 table; exceptions in `reference/matz_overrides.yaml` |
| Sites | From ENR 5.5, with winch cable altitude |
| Aerodromes | AIP and aerosite list merged; category (civil, military, heliport, disused); runway shapes from the AIP, otherwise hard runways from OpenStreetMap |
| Obstacles | Cranes left out. Neighbouring masts merged into one symbol at the highest. Wind farms formed from turbines close together. Cable spans **inferred** from points, because the data does not say which join |
| Great Britain only | Northern Ireland, Isle of Man and Channel Islands removed, but not airspace that reaches onto a GB sheet |

Every run writes `build/aero/report.md`: counts checked against the sources, and lists of every
judgement call (multi-class airspace, coast fixes, hidden ATZs, merged obstacles and aerodromes,
inferred cables). It is the thing to skim after a new AIRAC cycle.

It also works out some **chart geometry**: the tint bands inside controlled airspace, the hatching
on danger areas, where airspace names run, and where each VRP name box goes.

## 5. The ground map

OS data is too detailed or too raw for 1:250,000, so each layer is generalised: nearby buildings
merged into built-up areas, small woods and lakes dropped, lines simplified and smoothed. Names
are thinned, bay names moved onto water, and river and large-water names added.

## 6. Which choices are ours

Where the chart's rule is not published, we chose one. These are the ones most likely to explain
a difference from the CAA chart, and all can be changed.

| Subject | Our rule now | Where |
|---|---|---|
| Spot heights | Surveyed OS points; only the highest within 5 km | `build/terrain.py` |
| Relief | Contours every 200 ft; tint boundaries from the 1:250k key; colours chosen by eye | `build/terrain.py`, `render/style.py` |
| Town and village names | Those on the OS 1:250k map. All towns; a village needs 25 buildings within 500 m and 2.5 km clearance | `build/candidates.py` |
| Built-up areas | Gaps to 160 m closed; down to 0.025 km² with 12 buildings; small ones widened | `build/candidates.py` |
| Woods and lakes | Dropped below 0.08 km² and 0.04 km² | `build/candidates.py` |
| Roads | Zoomstack classes, plus named local roads of 900 m or more outside towns | `build/candidates.py` |
| Roundabouts | Motorway, A and B roads; closer than 350 m, only the largest | `build/candidates.py` |
| Disused railways | Groups under 2 km dropped | `build/candidates.py` |
| Bay names | Nearest clear water within 2.5 km, otherwise dropped | `build/candidates.py` |
| Obstacle merging | Masts within 500 m (turbines and cables excluded) | `aero/obstacle_groups.py` |
| Wind farms | 3 or more turbines within 1 km of each other; major from 10 | `aero/obstacle_groups.py` |
| Cables | Pylon points up to 2.5 km apart are joined | `aero/obstacle_groups.py` |
| Aerodrome merging | Same site if within 500 m and sharing a name word | `aero/aerodromes.py` |
| Untagged runways | Assumed hard if 1000 m or more at military, disused or licensed fields | `aero/aerodromes.py` |
| Airspace bands | 3.0 mm wide, 1.2 mm at level changes, on the side with the lower base | `aero/bands.py` |
| Site circles | 1 NM radius (measured from the chart) | `render/aero_style.py` |
| Symbols, colours, type sizes | Our own drawings, adjusted over your five reviews | `render/` |

**Hand-made content** (small, and the only places where something is typed in rather than derived):
the MATZ exceptions, the line along which "THE SOLENT" is written, the two coast routes, and one
chart abbreviation (LTMA).

## 7. Drawing the chart

QGIS draws the map, controlled by Python code, and writes a vector PDF with embedded fonts. Each
sheet uses its own projection centred on it, so true north is up.

Two things matter when judging or changing the look:

- **Style lives in Python**, mainly `render/style.py` (ground) and `render/aero_style.py` (air).
  You can experiment in QGIS Desktop ([QGIS.md](QGIS.md)), but changes are copied back by hand;
  the next build overwrites the project.
- **Labels are placed in two ways.** The build fixes VRP boxes, bay names and the lines airspace
  names follow. QGIS places everything else each time it draws, and may drop a label that does
  not fit. This is why a name can be in the data but not on the sheet, and why QGIS on screen can
  differ from the PDF.

## 8. The code

About 6,100 lines of Python and 1,000 of tests.

| Folder or file in `airmap/` | Role |
|---|---|
| `fetch/` | Downloads: `nats.py`, `os_open.py`, `osm.py`; checksums and disk-space guard in `common.py` |
| `airac.py` | AIRAC cycle dates |
| `aero/aixm.py`, `select.py`, `coast.py` | Read airspace, choose what is drawn, fix coast boundaries |
| `aero/enr22.py`, `enr55.py` | Read MATZs and sporting sites from the AIP pages |
| `aero/aerodromes.py`, `obstacle_groups.py`, `gb.py` | Aerodrome merging; obstacle grouping, wind farms, cables; GB filter |
| `aero/bands.py`, `vrp_place.py` | Airspace bands and label lines; VRP box placement |
| `aero/build.py` | Runs the above and writes the report |
| `build/candidates.py`, `generalise.py` | Ground map recipes, names |
| `build/terrain.py`, `landmarks.py`, `obstacles.py` | Relief and spot heights; OpenStreetMap features; obstacle reader |
| `build/compare.py`, `area.py`, `gio.py` | Per-square build; sheet projection; file reading and writing |
| `render/chart_sheet.py` | Current review sheet and QGIS project |
| `render/style.py`, `aero_style.py`, `symbols/` | Styles and our symbol drawings |
| `render/compare_sheet.py`, `aero_sheet.py` | Earlier review sheets; `chart_sheet.py` still borrows from them |
| `reference/mapwarper.py` | Fetches and aligns the CAA chart squares |

Outside it: `reference/` (the hand-made settings), `docker/`, `fonts/`, `spike/` (first trial,
kept for reference).

## 9. What is tested

101 automated tests, all passing.

| Well covered | Thin or not covered |
|---|---|
| Reading airspace, including the five ways the data can mislead | The appearance of anything: judged only by your reviews |
| MATZ shapes and exceptions; ENR 5.5 sites and winch altitudes | Relief tints, contours and spot heights: no tests |
| Coast boundary fixes; vertical limits and labels | The full builds from download to PDF: run by hand |
| Airspace banding and label lines | Positions on the printed page (checked once, in the first trial) |
| Aerodrome merging, obstacle grouping, wind farms, cables | Printing at true size on your printer (still to be measured) |
| Choosing the right AIRAC download | Rebuilding on a new AIRAC cycle (not yet tried) |

Many tests use the real 2026-11-26 data and expect its counts and features, so some may need
updating when the cycle changes.

## 10. Weaknesses and debts

- **Only the six review squares have a ground map.** Phase 4 must build it for any sheet.
- **Style values are scattered** through the Python, some in the build and some in the drawing,
  so a change of symbol size can need two files to agree (VRP and obstacle sizes do).
- **Label placement is split** (section 7), so clutter is hard to fix generally. A label the
  build knows nothing about can land on one it placed.
- **Review history shows in the code:** unused candidates A to C, two older sheet programs, file
  names that describe phases rather than purpose. Worth tidying before Phase 4.
- **Generalisation is simple.** No displacement of roads from railways or coast, as a
  cartographer would do.
- **OpenStreetMap is uneven**, so landmarks, runways, airfield outlines and disused railways may
  be missing or odd in places.
- **Known data gaps:** obstacles below 328 ft AGL; things on the CAA chart that are in none of
  our sources (Burghfield mast, Clutton Hill, Strensham heliport); unlit Rowridge masts as the
  data has them.
- **Not shown at all:** magnetic variation, danger area prefixes and frequencies, kite, HIRTA,
  gas and laser sites, navaids, cliffs, marsh and sand. Full list in [PLAN.md](../PLAN.md) 6.2.
- **No README or licence file.** Attributions must be on a sheet before one is given to anyone.

## 11. Questions to judge it by

1. Is a command that makes a sheet for any point in GB the right next milestone after round 6?
2. Should style move into a single file you can edit, or into QGIS style files, or stay as it is?
3. Is it right that the build stops on anything unfamiliar in a new AIRAC cycle, needing a code
   change before you can print?
4. Are the rules in section 6 ones you want to be able to change yourself?
