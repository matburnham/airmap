# airmap: Build Plan and Handover

**Date:** 2026-12-05 · **Status:** Phase 0 done (printed sheet checked, 7.5). Phase 1 closed (7.2): base map D. Phase 2 (aeronautical data) complete (7.3); second review of the airspace code done (7.4). Phase 3 (cartography): round 8 reviewed in part (7.5). Web map: tiles, viewer and Dokploy compose file built for a region, not yet deployed or reviewed (7.5; [deploy/README.md](deploy/README.md)). Changes after the first print built and awaiting review (7.5). Phase 4 (full sheet) started (7.5; [HANDOVER.md](HANDOVER.md)). Review findings ([PLAN_REVIEW.md](PLAN_REVIEW.md)) are incorporated below.
**Supersedes** [PROBLEM_DEFN.md](PROBLEM_DEFN.md) wherever they differ. This document is intended to be sufficient on its own.

## 1. Purpose

Microlight competition pilots fly pre-plotted tracks at low level, using 1:250,000 CAA VFR charts for track-keeping, timing, photo-spotting and airfield awareness. Organisers currently photocopy sections of the official chart.

Build a reproducible pipeline from open and official data that produces **scale-accurate printable charts**, visually comparable to the CAA 1:250,000 chart. Organisers print them and issue them to competitors free of charge for temporary use, and may also distribute them electronically. A slippy map is secondary and comes after v1. The aim is to improve on current practice; overlaying the task on the sheet is a future feature.

**Use in flight:** a task is expected to fit on one sheet (A4 or A3, chosen to suit it); sets of joined sheets are not needed. Microlights fly at under about 80 mph; photo-spotting is typically flown at about 60 mph (the organiser's Skyranger). At 1:250,000, 60 mph is about 1.6 km or 6.4 mm on the sheet per minute, which sets the pace at which features must be found and read.

## 2. Requirements

### 2.1 Printed chart (primary, v1)

| Item | Requirement |
|---|---|
| Output | PDF, vector (no embedded raster images; see 5.7) |
| Printers | Any colour A4 or A3 printer; no printer-specific output. A Brother MFC-J5620DW is available for testing |
| Paper | A4 and A3, portrait or landscape, chosen to suit the task. No strip maps |
| Scale | 1:250,000. 1:200,000 is a future phase |
| Orientation | True north up, always |
| Projection | Transverse Mercator centred on the sheet (see 5.2) |
| Graticule | Latitude/longitude |
| Marginalia | Scale, scale bar, 100 mm check lines **in both axes**, "print at actual size, do not fit to page", AIRAC date, data versions, OS and OpenStreetMap attribution, notices, "not for navigation" disclaimer, "obstacles below 328 ft AGL may not be shown", "true north up; magnetic variation not shown", maximum meridian convergence at the sheet edge, list of hazard categories not depicted |
| Interface | Command line in v1. Web frame picker later |

### 2.2 Slippy map and other outputs (after v1)

Raster tiles in `EPSG:3857` from the same style, with a minimal viewer, hosted as static files; also usable from QGIS. The style is designed for one scale (symbols in paper millimetres), so tiles are rendered at **one native zoom** (about z11, roughly 1:170,000 at 51°N) and the viewer over- and under-zooms; no scale-dependent restyling. Tiles stop at zoom 12 (accepted limitation, organiser, 2026-12-05). No MapLibre vector style. Integration into the airfield maps website is out of scope for v1; the organiser wants it later as a basemap there (it uses react-map-gl), and possibly our own interface for picking PDF areas and plotting routes (2026-12-05; options in [docs/WEB.md](docs/WEB.md)).

Further output, also after v1: georeferenced GeoTIFF (a national image at 300 dpi is about 33k × 47k px; build by region).

### 2.3 Scope

- **Great Britain.** Northern Ireland, Isle of Man and Channel Islands are deferred (OS products do not cover them; the cached Zoomstack has no features in an Isle of Man test window). Source data that covers them (AIXM, ENR 5.5, aerosites) is filtered to GB.
- England South, especially the Isle of Wight and Salisbury Plain, is the first comparison area.
- The data build is GB-wide; sheets can be produced anywhere in GB.
- Rebuildable on each 28-day AIRAC cycle, with outputs stamped with source versions. This is part of v1.

### 2.4 Airspace and obstacle rules

Rules below are checked against the legend text (3.1) and the 2026-11-26 data.

- **Vertical limit** (legend, verbatim intent): the chart's limit is 5000 ft ALT. Airspace with a base of FL55 is also shown, **except where a minimum ALT above 5000 ft applies**. The minimum comes from AIXM `minimumLimit` (8 volumes carry it: e.g. Moray CTA 9, FL55 minimum 5200 ft, is **not** shown; Strangford CTA 12, FL55 minimum 5000 ft, **is** shown). A 5500 ft altitude base is excluded.
- **Controlled airspace labels** (organiser, 2026-12-04; "+" rule corrected after Phase 3 round 1): class letter, base and upper limit. Where the upper limit is **FL195 or above**, the base is followed by "+" instead (legend: "AIRSPACE WHICH HAVE AN UPPER LIMIT OF FL195 ARE SHOWN WITH A PLUS"): LTMA "A 2500'+". Otherwise both limits are printed: Bristol CTR "D SFC-FL105", Solent CTA 2 "D 2000'-5500'" (as on the chart). Limits in feet carry an apostrophe; SFC and flight levels do not. A volume above FL195 given as `A,C` or `D,C` is labelled with the class below FL195 (the C is UK upper airspace): Manchester TMA 1 "A 3500'+", Scottish TMA 1 and 5 "D 4500'+", "D 3500'+". **ATZs and TMZs carry no class letter.** The build writes the label as the `label` attribute of CAS rows (`cas_label` in `build.py`); the renderer prints it as is.
- **Boundary lines** (organiser, 2026-12-05, after the first print): class D (and C, drawn as D) dashed, class A solid; E solid (not asked). A stretch two regions share is drawn once, in the stricter class.
- **Tint banding:** wide band on the inside of the extremity of the **union of displayed controlled airspace**; narrow band at level changes within it. Neighbouring sectors are densified separately and do not coincide exactly, so snap (e.g. 10 m) before the union to avoid slivers appearing as false level changes.
- **ATZs** lying wholly within controlled airspace are not shown. Defined as: covered laterally, at every height from the surface to the ATZ top, by controlled airspace (a surface-based volume, with any volumes stacked on it leaving no gap). Southampton and Bournemouth (CTR to 2000 ft, Solent CTA above) are hidden on this rule (organiser, 2026-12-05). An ATZ under a CTA with a gap below it is shown. Visible ATZs keep their own outlines, including the line between adjoining zones; a shared stretch is dotted once and no two dots overlap (organiser, after round 7).
- **ATZ source:** AIP dataset (`type` `RAS`, `localType` `ATZ`), not the drone Flight Restriction Zones.
- **Prohibited, restricted and danger areas:** AIXM `type` `P`, `R`, `D` **with empty `localType`** (2026-11-26: P 2, R 47, D 219). `R`/`RPZ` (504) and `R`/`FRZ` (308) are drone-only zones and are never drawn. Labels: identifier and upper limit (thousands of ft AMSL or FL); broken boundary where the area is activated by NOTAM. Prefixes (`*` `†` `§` `¶`), the upward arrow and the SUACS/SUAAIS frequency table are **deferred** (6.2) and named on the sheet as not depicted.
- **Obstacles:** land obstacles 328 ft (100 m) AGL and above. The official chart also shows permanent offshore obstacles of any height; the dataset starts at 328 ft, so lower offshore ones are a **known gap**. Label with elevation AMSL (italic) and height AGL (in brackets). Cranes (`CRANE`, 577 records, largely temporary) are **not shown**, as on the official chart.
- **Hang/para gliding winch sites:** maximum cable altitude AMSL = site elevation + max(2000 ft, notified upper limit AGL), shown as `/n.n` thousands, rounded up. All 12 AIXM hang-glider sites are treated as winch sites until checked against the chart (the `(W)` name marker is unreliable: only North Luffenham has it, yet Limerstone Down is charted). Non-winch sites are not shown.
- **Glider launching sites:** from ENR 5.5. Maximum winch altitude AMSL = site elevation + notified upper limit AGL. How to show primary and additional activity (legend a/b/c) is settled during Phases 2–3 by reviewing rendered sites against the chart; start with `(AD)` in the ENR 5.5 name meaning additional activity at an aerodrome.
- **Aerodromes:** see 6.4. A curated list will be supplied later; the design must accept it as an extra input.

### 2.5 Out of scope for v1

NOTAMs and temporary airspace; strip maps; task track and turnpoint overlay; scoring, timing marks and photo marking; magnetic variation; black-and-white or greyscale output; end-user web UI; slippy map, viewer and GeoTIFF (2.2); 1:200,000 scale; sets of joined sheets; danger-area prefixes and frequency table; Northern Ireland. See 6.2 for chart features and section 7 for future work.

## 3. Reference material

### 3.1 Air information legend

<https://nats-uk.ead-it.com/cms-nats/export/sites/default/en/Charts/vfr-charts/1250k-chart-amendments/QUARTERLEGENDA4_2025.pdf>

One A4 vector page, 136 KB, © CAA. `pdftotext -layout` (poppler, run in a container) gives the full text. It covers **air information only**. Topographic references are in 3.3 and 3.4. Points worth knowing without re-reading:

- Danger-area prefixes: `*` byelaws prohibit entry (ENR 1.1); `†` Special Use Airspace Crossing Service (SUACS); `§` Special Use Airspace Activity Information Service (SUAAIS); `¶` pre-flight information by telephone. DACS and DAAIS are no longer used. Unit frequencies are listed on each chart.
- Winch cable altitude uses a minimum cable height of 2000 ft AGL plus site elevation.
- Parachute drop zones: circle of 1.5 or 2 NM up to FL150.

### 3.2 Chart reference squares

Mapwarper map `52803` (CAA 1:250k Sheet 8, England South). WMS template:

`https://mapwarper.net/maps/wms/52803?FORMAT=image%2Fpng&STATUS=unwarped&SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&STYLES=&SRS=EPSG%3A4326&BBOX=<x0>,<y0>,<x1>,<y1>&WIDTH=256&HEIGHT=256`

With `STATUS=unwarped` the BBOX is in scan pixels (13040 × 10046, y measured upwards, about 25 m per pixel). Sizes of 512 × 512 and 1024 × 768 work; one 768 × 768 request came back cropped, so check returned dimensions.

| Square | BBOX (pixels) | Approx. bounds W, S, E, N | Visible features |
|---|---|---|---|
| Thorness Bay | 4366.336,1007.616,4702.208,1343.488 | -1.438, 50.695, -1.317, 50.770 | Coast, woodland, roads, built-up area, spot height, contour, CTA edge, obstacle, names |
| Needles | 3694.592,671.744,4030.464,1007.616 | -1.676, 50.620, -1.556, 50.695 | VRP and label box, lighthouse and light character, cliffs, sea |
| Brighstone Bay | 4366.336,671.744,4702.208,1007.616 | -1.439, 50.619, -1.319, 50.694 | Roads, relief, single and grouped obstacles, CTA edge, hang/para winch site |

**Georeferencing:** control points are at `https://mapwarper.net/api/v1/maps/52803/gcps` (11 points; their y is measured downwards). RMS fit residuals: plain lat/lon affine 1660 m; Transverse Mercator affine 158 m; second-order polynomial 74 m (about 0.3 mm on paper). So compare in a metric projection, and add local control points per square (VRPs, obstacles, coast) to reach better than 50 m.

`one-off-data/52803.tif` is Mapwarper's warped version (`EPSG:4326`, 15295 × 7347), which looks vertically squashed. Its extent matches a second-order polynomial fit of the control points in lat/lon (so expect errors of the order of 100 m). It is resampled and JPEG compressed: useful offline, but prefer unwarped WMS squares georeferenced with our own fit. A square can be located from a latitude/longitude, so only a place or feature name is needed to add one.

**Further squares needed:** motorway junction with multi-track rail; large town; high relief (Wales or Lake District); danger area with MATZ (Salisbury Plain); coastal danger area (Portland or Lyme Bay, to check coast-following boundaries); glider winch site (Lasham or Upavon); major airport with CTR; unlicensed, military and disused aerodromes; wind farm; power lines; reservoir and estuary.

### 3.3 Further legend and topographic references

| Reference | Location (unwarped BBOX, pixels) | Use and limits |
|---|---|---|
| [Map 52828](https://mapwarper.net/maps/52828), 1:250k Sheet 2 (7581 × 12734) | Legend: 5870,10134,7581,12734 | Air information only, and an **older edition** (e.g. obstacles "above 300ft"). 3.1 takes precedence |
| Map 52828, Cairngorms | 3100,5300,3900,6100 | 1:250k high relief: contours labelled 1600–2200 ft indicate a **200 ft interval**; yellow-to-orange tints; spot heights in feet |
| [Map 52835](https://mapwarper.net/maps/52835), 1:500k Southern England (24907 × 19896) | Topographic key: 21500,900,24100,3400 | Road, railway, built-up area, landmark and spot height conventions. **Not the 1:250k style:** it uses 500 ft contours, brown tints at 500/1000/2000/3000 ft and red roads |

### 3.4 1:250k topographic key (primary topographic reference)

`one-off-data/CCF03122026.pdf`: the organiser's scan of the key panel on a 2023 Sheet 8 chart (one 300 dpi JPEG, 2456 × 3484, scanned upside down and slightly skewed). © CAA; local reference only, never committed. Transcribed here so it rarely needs re-reading:

- **Relief:** contours every **200 ft**; tint bands with boundaries at 200, 400, 600, 800, 1000 and 1400 ft, running from white through pale yellow to gold above 1400 ft. Spot elevations: dot and height in feet. Horizontal datum WGS84.
- **Roads:** motorway (blue; service areas, limited-access service areas, numbered junctions; under construction); main road (orange, wider form for dual carriageway; numbered); secondary road (yellow, also with dual form); main road under construction; narrow road with passing places; other road (thin white, black edged); road tunnel; roundabouts and intersections.
- **Railways:** one symbol for **multiple and single track**; station; dismantled railway; narrow gauge; road crossing over/under; tunnel.
- **General:** canal, lake, bridge, marsh, buildings, wood, sand, foreshore with high and low water marks, flat rock, cliff, coastal slopes, lighthouse, windmill.
- **Landmarks:** wind generator, racecourse, radio or TV mast, ground marks (hill figures), annotated landmark, antiquity (hill fort).

Tint colours should be judged against chart squares as well, since scan colour is not calibrated.

## 4. Data sources

All scripts **download from the original source**. A `--cache <dir>` option may use local copies. `one-off-data/` is a temporary convenience and must never be required. Copies of the 2026-11-26 NATS files are also in `~/dev/airmap/data/raw/nats/` (earlier project).

### 4.1 NATS (AIRAC 2026-11-26 checked)

Index page: <https://nats-uk.ead-it.com/cms-nats/opencms/en/Publications/digital-datasets/>

| Dataset | File | Provides |
|---|---|---|
| AIP, AIXM 5.1 | `EG_AIP_DS_<date>_XML.zip` (3.6 MB; 72 MB unpacked) | 2399 airspaces (see 5.6 for what they contain); 121 `AirportHeliport` (75 `AD`, 41 `AH`, 5 `HP`), runways and centreline points, navaids. **No glider or microlight sites, no MATZ** |
| Obstacles Area 1 | `EG_OBS_DS_AREA1_FULL_<date>_XML.zip` | About 10,570 obstacles, minimum 328 ft AGL: 9,157 wind turbines, 577 cranes, 272 towers, 211 buildings, 96 rigs, 85 transmission-line points and others. `lighted` populated (1,968 yes). Grouping: only 88 obstacles carry multi-obstacle groups (`M2`–`M13`); turbines are individually `S`. Cables are points linked only by a remark (e.g. "DEVON and SOMERSET S/CABLE") |
| VRPs | `EG_VRP_DS_AREA1_FULL_<date>_CSV.zip` (2026-09-03) | About 400 points: name, lat, lon, aerodrome, ICAO, valid-from. Effective date differs from the AIP cycle |
| Aerosite database | CSV linked from <https://nats-uk.ead-it.com/cms-nats/opencms/en/Charts/vfr-charts/Resources/>; the file name contains its date (`VFR-Database-Unlicensed-Military-and-Foreign-Aerosites-29-Oct-2026.csv`), so discover it from the page | 671 sites with coordinates (483 active, 188 disused; types AD, HELI, NAV, blank for disused); `Civ/Mil Traffic`; `SHEET 1`–`8` flags. **Activity columns are nearly empty** and there is no vertical-limit or runway pattern data (see 6.4) |
| AIP HTML, ENR 2.2 | `www.aurora.nats.co.uk/htmlAIP/Publications/<date>-AIRAC/html/eAIP/EG-ENR-2.2-en-GB.html` | **MATZ table (para 2.4), 27 zones** with centre, core radius, stub bearings, stub lengths and limits in ft ALT |
| AIP HTML, ENR 5.5 | `.../EG-ENR-5.5-en-GB.html` | **81 glider sites** (with `(W)` winch, `(T)` aerotow, upper limit AGL, site elevation), **76 microlight sites**, 28 parachute, 12 hang-glider and 40 kite sites; "Training Aerodrome" remarks |
| AIP HTML, ENR 5.1 | `.../EG-ENR-5.1-en-GB.html` | Danger-area detail; cross-check only in v1 |

Fetch rules: discover links from the index pages; choose the dataset **effective** on the build date (the next cycle is listed alongside); handle suffixes such as `_CORR1`; verify the enclosed `.sha256` (present in the AIXM, obstacle and VRP zips). The AIP HTML has no checksum: store the fetched pages in the build cache and record their AIRAC folder. The HTML embeds stable field tokens (e.g. `TAIRSPACE;TXT_NAME;<id>`, `TAIRSPACE_VOLUME;VAL_DIST_VER_UPPER;<id>`); parse against these rather than layout.

### 4.2 Ordnance Survey (OGL v3)

Listing, no key needed: `https://api.os.uk/downloads/v1/products/<id>/downloads`. Cycle is independent of AIRAC.

| Product | GB download | Notes |
|---|---|---|
| `OpenZoomstack` GeoPackage | 4.3 GB (12.6 GB unpacked) | Cached copy in `one-off-data/` (inner file dated 2026-04-21; 2026-12 is current) |
| `VectorMapDistrict` GeoPackage | 3.4 GB | Candidate base; contents not yet checked |
| `OpenRoads` GeoPackage | 1.0 GB | Road class, primary flag, carriageway form. Dual carriageways are mostly two separate links |
| `OpenRivers` GeoPackage | 52 MB | |
| `Terrain50` ASCII grid | 162 MB | Relief tints and contours in feet. Check whether the Terrain 50 vector (contour) product has spot heights before deriving them from the grid |
| `OpenNames` GeoPackage | 210 MB | Place-name selection |
| `250kScaleColourRaster` | 134 MB | Generalisation benchmark only |

Zoomstack layers checked: `roads_national` (Motorway, Primary), `roads_regional` (A, B), `roads_local`; `rail` (single, multi track, narrow gauge); `railway_stations`; `etl` (electricity transmission lines); `contours` (metres); `woodland`, `urban_areas`, `surfacewater`, `waterlines`, `foreshore`, `land`, `names`, `sites` (498 "Air Transport" polygons, usable as aerodrome field limits), `airports` (45 points only). It has **no spot heights, no terrain grid, and no dual/single carriageway attribute** in its road layers.

OS Strategi and Meridian 2: no official download found; not candidates.

`.env` holds OS API credentials. The downloads above did not need them for listing.

### 4.3 OpenStreetMap (ODbL)

**Agreed** as the source for landmarks and for runway patterns that NATS and OS do not provide. No GB-wide alternative covers these: Historic England's heritage list (OGL) is England-only and Wikidata (CC0) is patchy for runways and windmills; both may be used later as cross-checks.

- Source: Geofabrik Great Britain extract (`.osm.pbf`), versioned by its date in the manifest. Size to be checked against free space before downloading.
- Extract only the tags needed, with `osmium tags-filter` or `ogr2ogr`, into `chart.gpkg`:

| Feature | Tags (to be confirmed in Phase 1) |
|---|---|
| Lighthouses | `man_made=lighthouse` |
| Windmills (traditional) | `man_made=windmill` |
| Racecourses | `leisure=track` + `sport=horse_racing`, or racecourse areas |
| Radio/TV masts below 328 ft | `man_made=mast\|tower` + `tower:type=communication` |
| Hill figures | `man_made=geoglyph` |
| Hill forts | `historic=archaeological_site` + `archaeological_site=fortification`, or `historic=hillfort` |
| Annotated landmarks (power stations, mines, monuments) | `power=plant`, `man_made=mineshaft`, `historic=monument` (selection rule in Phase 3) |
| Runway patterns | `aeroway=runway` (lines or areas), for military, unlicensed and disused aerodromes |

- Completeness and tagging vary; each class is spot-checked against reference squares, and a class that is unreliable moves to 6.2 with its reason.

## 5. Architecture

### 5.1 Pipeline

```
fetch (versioned manifest, checksums)
  → ingest: GDAL; purpose-written AIXM parser; ENR 2.2 and ENR 5.5 HTML parsers; OSM tag extract
  → chart.gpkg (generalised, chart-oriented layers; see 5.2 for CRS)
  → one QGIS project assembled by script (single style, single renderer)
       ├─ PDF per sheet, headless PyQGIS                   [primary, v1]
       ├─ national GeoTIFF                                 [after v1]
       └─ EPSG:3857 raster tiles at one native zoom
          → PMTiles + minimal viewer                       [after v1]
```

**Why QGIS only:** one style avoids drift between print and web, gives vector PDF in a custom projection, and its label engine resolves collisions across layers. Accepted cost: web tiles are raster, single-scale, with no client-side restyling. Phase 0 must prove the risky parts (section 7); revisit if it fails.

**Style source** (organiser, 2026-12-05; replaces the QML aim): [settings.yaml](settings.yaml) holds colours, line widths, symbol and type sizes, the sheet layout and the appearance and clutter rules; `airmap/settings.py` declares each with its type and range, and the build stops on any fault. Which features get which style, label wording and priorities, airspace geometry and hazard rules stay in Python (that split as proposed, not separately confirmed). QGIS Desktop is for experiment; values are copied back by hand. Colours are defined once each in the file, so a greyscale variant can be added.

### 5.2 Projection and north

- **Storage:** OS data stays in `EPSG:27700`. AIXM, ENR, VRP, obstacle, aerosite and OSM data stay in `EPSG:4326` (their native CRS, lat/lon axis order in AIXM). The renderer reprojects both. Geometric operations (unions, buffers, the ATZ-in-CAS test, clustering) run in a metric CRS.
- **Datum:** the OSTN15 grid is preferred but not critical: Helmert versus OSTN15 differs by about 2–5 m, 0.02 mm at 1:250k. Use the same transformation in ingest and render.
- **Render:** each sheet in a Transverse Mercator on WGS84, scale factor 1, central meridian and origin at the **projection centre**, which is the sheet centre. Sets of joined sheets are not needed, because a task fits on one sheet (section 1).
- **True north** is exactly up along the central meridian. Elsewhere meridians tilt by the convergence, about Δλ·sin φ: at an A3 landscape edge (±48.5 km from centre) 0.53° at 50.7°N and 0.70° at 58°N. Scale error at that distance is 3×10⁻⁵ (under 0.01 mm per 100 mm). The margin states the maximum convergence on the sheet, and the graticule shows local north.
- Plain `EPSG:27700` output would put grid north up, which differs from true north by up to about 3.4° in west Scotland (about 0.5° on the Isle of Wight).

### 5.3 Command line (indicative)

```
airmap fetch [--airac DATE] [--cache DIR]
airmap build [--bbox ...]
airmap sheet --centre LAT,LON
             --paper a4|a3 --orientation portrait|landscape -o sheet.pdf
airmap tiles --bbox=W,S,E,N --name NAME        # web tiles and viewer of a region
```

Never rescale a sheet to fit content.

Approximate map area at 1:250,000, with 6 mm print margins and the strip of notes below the map: A4 portrait 49 × 66 km, landscape 71 × 45 km; A3 portrait 71 × 97 km, landscape 102 × 67 km. (At 1:200,000, future: A4 40 × 53 km; A3 57 × 77 km.)

### 5.4 Design allowances for future features

- Keep the sheet layout able to take an extra overlay layer (task track, turnpoints).
- Colours and line styles defined in one place (5.1), so a greyscale variant can be added.

### 5.5 Environment

Host has Docker 29.10.0; no GDAL, QGIS or pip. The toolchain runs in `airmap-toolchain` built from [docker/Dockerfile](docker/Dockerfile): `qgis/qgis:4.4.0` (since round 6; Phase 0 used 3.44.16 LTR), pinned by digest, plus `poppler-utils`, PyMuPDF, `osmium-tool`, shapely, `pmtiles` and the bundled fonts (about 4.4 GB image). Build: `docker build -t airmap-toolchain:3 -f docker/Dockerfile .` `poppler-utils` in an Alpine container worked for `pdftotext`. 7 GB RAM: read large caches in place and build national outputs by region.

**Disk:** 35 GB free. The QGIS image, VectorMap District, Open Roads, Terrain 50, Open Names, the OSM extract and outputs will take most of it. Delete the Zoomstack zip after unpacking (4.3 GB) and build `chart.gpkg` with only the layers and columns needed.

Repository: git initialised, no commits. **First task:** add `.gitignore` covering `.env`, `one-off-data/`, downloads and outputs.

### 5.6 AIXM parser

Facts from the 2026-11-26 file:

- Each `Airspace` has exactly one volume and one polygon; no interior rings; no `GeoBorder` references; all limits numeric; CRS `EPSG:4326`, lat/lon order.
- Geometry primitives: `GeodesicString`, `ArcByCenterPoint`, `CircleByCenterPoint` and `LineStringSegment`. Radii in `[nmi_i]`, `m` and `[ft_i]`.
- Limits: value, unit (`FT`, `FL`) and reference (`SFC`, `MSL`, `STD`); keep all three. Upper reference `SFC` means above ground (hang-glider sites).
- `minimumLimit` on 8 volumes: needed for the FL55 rule (2.4).
- Useful fields: `activity` (e.g. `PARACHUTE`, `HANGGLIDING`, `OTHER:KITE`, `HI_RADIO`, `GAS`, `LASER`, `SHOOTING`), `classification`, `radius`, and free-text notes (e.g. "Site elevation: 550 FT AMSL", "Activated by NOTAM").

Traps that would draw wrongly **without** failing a naive parser; each has a unit test on a real feature:

1. **Drone zones typed as restricted:** `R`/`RPZ` and `R`/`FRZ` are never drawn (2.4).
2. **Coast-following boundaries stored as straight chords.** A point note says "then along the coastline" (or "along the east coast of …", "along the north coast of …"), but the segment has two points. Affected: Portland (several), Lyme Bay North, Shoeburyness, Raasay, Cape Wrath (South East), plus areas not drawn. Fix: detect the note and replace the chord with the OS high-water line between the two vertices; where that is ambiguous, use a reviewed override geometry. List affected features in the build report.
3. **`LineStringSegment` means a parallel of latitude** ("following the line of latitude"): densify linearly in lat/lon, not as a geodesic. `GeodesicString` is densified as geodesics; arcs by centre and radius on the ellipsoid, honouring direction.
4. **No limits:** 282 airspaces (FBZ, E3 orbit areas) have no limits; they are excluded by type before limit parsing.
5. **`D_OTHER` with empty `localType` (274)** mixes parachute, hang-gliding, kite, HIRTA, gas venting, laser and shooting areas; they are told apart only by `activity`.

**Warn or stop ([docs/archive/SAFETY_FIXES.md](docs/archive/SAFETY_FIXES.md), 2026-12-06).** A *whole source* that cannot be used stops the build (missing file, empty parse, under half the 2026-11-26 count, over 1% of items outside 16 W to 8 E and 48 to 63 N: `airmap/aero/sanity.py`). An *item* not understood is drawn the cautious way where it can be and warned about, with a place (`Issue.bbox`), so that a sheet prints the warnings that concern it and the number that do not. An unknown limit or CAS class draws as an unknown area and never as the surface. An unmatched style value draws as "unknown" (ELSE rule), not nothing. **Shape, limit and value checks ([docs/archive/SAFETY_FIXES_2.md](docs/archive/SAFETY_FIXES_2.md), 2026-12-07):** a repaired ring, an area that differs from the checked cycle (`reference/airspace_areas.json`) and a different count of arcs over 180° warn (`airmap/aero/shapes.py`); limits that make no sense draw as an unknown area; an obstacle lighting flag not YES or NO draws lit; heights in the wrong unit or elevation and height exchanged stop the build (`sanity.values`); VRP and MATZ positions have the extent check. A sheet or tiles stop if the aeronautical build is not of the data fetched.

Selection is an explicit table mapping (`type`, `localType`, `activity`) to a feature-inventory row or to "not drawn". A combination not in the table, or an unrecognised geometry or unit, is warned about and handled cautiously; it no longer fails the build (organiser, round 6; 7.5). The 2026-11-26 combinations are listed in [PLAN_REVIEW.md](PLAN_REVIEW.md) evidence and should seed the table.

### 5.7 Vector PDF rules

The PDF must contain no raster images. Known QGIS behaviour, to be confirmed in Phase 0:

- Layer opacity, blend modes and draw effects (shadows, glows) rasterise the layer or the whole map on PDF export. Use colour alpha in symbols instead; no layer opacity, no blend modes, no effects. Label buffers (halos) are allowed.
- Raster layers are images. Relief tints are therefore **polygonised** in the data build (`gdal_contour -p` on Terrain 50 in feet), not rendered from the grid. No hillshade.
- Fonts: open fonts bundled in the repository and installed in the container; embedded in the PDF. Text kept as text where possible. Bundled: Fira Sans and Fira Sans Condensed (SIL OFL, [fonts/](fonts/)). Fira has no prime (′, U+2032): QGIS silently substituted DejaVu Sans, so graticule labels use an apostrophe; `pdffonts` catches any such fallback.
- Check: `pdfimages -list` on every test sheet returns nothing; `pdffonts` shows all fonts embedded.

### 5.8 Base-map generalisation

The first attempt failed on this (jagged geometry, fragmented urban areas). Each layer gets a written recipe, developed in Phase 1 and applied before sources are compared:

| Layer | Starting recipe |
|---|---|
| Urban areas | Buffer, dissolve and close (buffer out then in, e.g. 100–200 m), drop small areas, simplify |
| Woodland | Area threshold, dissolve, simplify |
| Water | Lakes by area threshold; rivers by rank/name from Open Rivers; coast from OS high-water line, with creeks under 60 m wide filled, 25 m simplification and rounded corners (`COAST` in `candidates.py`; islands and rocks all kept) |
| Roads | Select classes per 3.4; merge dual carriageways (shared casing drawn as one road, or a centreline from the paired links); simplify |
| Contours | From Terrain 50 in feet at 200 ft; smooth; drop short closed loops |
| Relief tints | Polygonised bands at 200/400/600/800/1000/1400 ft; smooth; drop small islands |
| Spot heights | From the Terrain 50 vector product if present; otherwise summit detection with a prominence rule (grid summits read low; note this) |
| Names | Selection by place type and population rank from Open Names/Zoomstack |

Benchmark: `250kScaleColourRaster` and the chart squares.

## 6. Feature inventory

Drawn from the legend and reference squares. Keep it as a file in the repository (symbol, source, rule, in/out, status); it is the specification for the style. Any change between in and out is recorded there with its reason.

### 6.1 In v1

| Feature | Source | Rule or note |
|---|---|---|
| Coast, land/sea, lakes, rivers | Base-map comparison (Phase 1) | 5.8 |
| Woodland, urban areas | Base-map comparison (Phase 1) | Flat fills; urban dissolved, no streets (5.8) |
| Roads by class as in 3.4, dual carriageways, numbers, motorway junction numbers | Zoomstack and/or Open Roads | Zoomstack lacks the dual carriageway attribute; Open Roads has it but as separate links (5.8) |
| Railways, stations, narrow gauge, tunnels | Zoomstack `rail`, `railway_stations` | Single and multiple track share one symbol |
| Relief tints, contours, spot heights | Terrain 50 | 200 ft contours; tint boundaries as in 3.4; tints polygonised (5.7) |
| Place and water names | Open Names / Zoomstack | Selection and ranking rules (5.8) |
| Power lines | Zoomstack `etl` | Without the "200+" distinction |
| Latitude/longitude graticule | Generated | |
| Controlled airspace boundaries and labels | AIXM | 2.4: banding on the union, labels, "+", class letter |
| Surface-based controlled airspace and ATZ tint | AIXM | |
| ATZ | AIXM | 2.4 rule |
| MATZ and stubs | ENR 2.2 para 2.4 table | **Not in AIXM.** Parse the 27-row table: centre, core radius (5 NM, or 3 NM at two zones), stub bearings and lengths (usually 5 NM; 2 and 3 NM at two zones), stub width 4 NM, limits in ft ALT. Reviewed override file for remarks cases: Warton (20 × 6 NM rectangle), Lakenheath/Mildenhall (joined circles, extended stubs), Culdrose/Predannack combined zone |
| Prohibited, restricted, danger areas | AIXM | 2.4: identifier and upper limit; broken boundary for NOTAM activation, classified from notes ("Activated by NOTAM" = NOTAM only; "… and as activated by NOTAM" = scheduled, solid) with a reviewed override list. No prefixes in v1 |
| RMZ, TMZ | AIXM | `RAS`/`RMZ`, `RAS`/`TMZ`, `OTHER:TMZ` |
| Obstacles, wind turbines and farms, cables | Obstacle dataset | Single, multiple, lit/unlit (`lighted`), 1000 ft+ symbols. Wind farms by spatial clustering (best effort: e.g. turbines within 1 km form a group; minor/major split by turbine count), then the output is reviewed against reference squares and the official chart. Cables by chaining `TRANSMISSION_LINE` points with the same remark. Cranes not shown |
| Aerodromes: licensed, unlicensed, military, heliports, disused | AIXM + aerosite CSV + OSM runways | 6.4 |
| Glider launching sites | **ENR 5.5** | `G` symbol with maximum winch altitude AMSL (2.4); `(W)` winch, `(T)` aerotow (**not** "Training") |
| Microlight sites | **ENR 5.5** | `M` symbol |
| Training and unusual-activity aerodrome marks | **ENR 5.5** ("Training Aerodrome" remarks); ENR 1.1 if needed | `T`, `U` symbols; source confirmed in Phase 2 |
| Hang/para winch launch sites | AIXM (`activity` `HANGGLIDING`) | 2.4 formula |
| Parachute drop zones | AIXM (`activity` `PARACHUTE`) | Circle from the AIXM geometry (1.5 or 2 NM) |
| Dismantled and disused railways, dashed black | **OpenStreetMap** `railway=abandoned\|disused\|dismantled` | Added 2026-12-04 (organiser: key features for pilots). OS products do not hold them; completeness depends on OSM |
| Roundabouts | OS Open Roads (`form_of_way`) | Motorway, A and B roads (added 2026-12-04) |
| Landmarks: lighthouses, windmills, hill figures, power stations (annotated landmark), motorway services, runway patterns | **OpenStreetMap** (4.3) | As shown on the 1:250k chart. Classes settled in Phase 1 (2026-12-04); the others are in 6.2 |
| VRPs | VRP dataset | Circle-cross and boxed name |

### 6.2 Out of v1

These are limitations of the v1 chart. "Future" items are wanted later; "Omitted" items are not planned unless requested.

| Feature | Status | Reason |
|---|---|---|
| Task track and turnpoints | Future | Task format unknown |
| Magnetic variation (isogonals) | Future | Not needed for v1 |
| Black-and-white or greyscale variant | Future | Colour printing assumed |
| Curated aerodrome list | Future | To be supplied |
| Danger-area prefixes (`*` `†` `§` `¶`), upward arrow, SUACS/SUAAIS frequency table | Future (**deferred by agreement**) | `*` byelaw status is in neither AIXM nor ENR 5.1 (needs ENR 1.1); the others are free text only. Named on the sheet as not depicted |
| Kite, model and rocket sites; bird sanctuaries; HIRTA; gas venting; laser sites; AIAA | Future | Kite, HIRTA, gas and laser are in AIXM `D_OTHER` by `activity`; not yet styled |
| Navaids, VOR compass rose, instrument approach feathers | Future | Secondary to visual navigation |
| LARS and MATZ frequencies, customs aerodromes, light beacons, low-level corridors, reporting points | Future | Secondary to visual navigation |
| Lighthouse light characters; marine lights | Future | OSM `seamark:light:*` tags may serve later |
| Inland cliffs, coastal slopes, flat rock | Future | Coastal cliffs are drawn from round 6 (7.5). OSM `natural=cliff` is patchy inland |
| Racecourses, hill forts, mineshafts, other annotated landmarks | Future (Phase 1 decision, 2026-12-04) | Racecourses and hill forts are hard to see from the air at chart scale and add clutter; mineshafts are mostly capped and invisible; monuments have no selection rule |
| Radio/TV masts below 328 ft from OSM | Omitted (Phase 1 decision, 2026-12-04) | The NATS obstacle file is the only obstacle source; OSM masts added clutter not on the chart and mixed authorities |
| Marsh, sand, canals as distinct symbols | Future (**to be decided**) | Sources unchecked (OS and OSM both candidates) |
| Power line "200+" marking | Future | No confirmed height source |
| Obstacles below 328 ft AGL shown as landmarks | Omitted | Not in the obstacle dataset; OSM masts not used (see above) |
| Permanent offshore obstacles below 328 ft | Future | Not in the obstacle dataset; no source checked |
| Maximum Elevation Figures | Omitted | Safety-related; full calculation rule not in the legend |
| Altimeter setting region boundaries | Omitted | Not useful at competition heights |

Each sheet's margin names the hazard categories it does not depict, so pilots do not assume it is complete.

### 6.3 Confirmed against the data

- Brighstone circle "550 /2.6" matches AIXM "Limerstone Down Hangglider Site": elevation 550 ft, upper limit 2000 ft above surface (550 + 2000 = 2550, shown as 2.6).
- "VRP Needles Lighthouse" is in the VRP dataset.
- FL55/5000 ft rule, "+" for FL195 upper limits and hidden ATZs within controlled airspace match the legend text.
- MATZs are absent from the AIXM; glider and microlight sites are absent from the AIXM.
- Aerosite `SHEET n` flags are geographically consistent (6.4).

### 6.4 Aerodrome selection and symbols

**Agreed:** v1 combines the AIP dataset (licensed aerodromes, runways, ATZs) with the aerosite CSV (unlicensed, military, disused, heliports), plus ENR 5.5 for activity marks and OSM for runway patterns.

What the sources can and cannot provide (checked 2026-12-03):

- **Selection:** the CSV's `SHEET 1`–`SHEET 8` flags are geographically consistent: 652 of 671 sites are flagged; Sheet 8 spans 50.55–53.80°N and 2.94°W–1.76°E, with Garforth (a heliport, 53.8°N) the only northern outlier, which looks like a data error. Proposed filter: any `SHEET n` flag, with a reported list of exceptions (unflagged sites: 8 active aerodromes, 5 disused, 4 heliports, 2 NAV).
- **Symbol attributes:** `Status` (ACTIVE/DISUSED), `Type` (AD/HELI/NAV/blank), `Civ/Mil Traffic` (CIVIL/MILITARY) drive civil/government, heliport and disused. AIXM `controlType` is not usable (1 of 121 marked MIL). The CSV activity columns are nearly empty (microlight 4, training 13, unusual 3, winch 6, parachuting 8; no vertical limits); activity marks come from ENR 5.5 (6.1).
- **Duplicates:** 35 `NAV` rows duplicate military aerodromes (Benson, Brize Norton, …): merge them. Merge CSV and AIXM aerodromes by position and name, and report conflicts.
- **Runway patterns:** from AIXM runway centreline points for licensed aerodromes; otherwise OSM `aeroway=runway` (military, unlicensed, disused; disused shown solid); otherwise the minor-aerodrome symbol. Zoomstack `sites` "Air Transport" polygons may give field limits.
- **Date:** record the CSV's own date on the sheet; it does not follow the AIP file's effective date.

## 7. Phases

| Phase | Work | Exit test |
|---|---|---|
| 0. Spike | `.gitignore`; containers (QGIS image is several GB: check space first); one **full A3 sheet over the Solent** from one QGIS project in the sheet projection, with real airspace tints (colour alpha), label halos, a polygonised relief band, graticule and marginalia; XYZ tiles from the same project | `pdfimages -list` empty and `pdffonts` all embedded (5.7); map CRS set from a PROJ string; projected coordinates of known points, read digitally from the PDF, within 0.1 mm; render time and memory recorded; headless render works; then 100 mm lines in both axes measure correctly on the test printer and the 6 mm margin assumption holds |
| 1. Fetch and base-map comparison | Download scripts (NATS, AIP HTML, OS, OSM). Generalisation recipes (5.8). OSM landmark extract and spot checks (4.3). Render the three squares, after the recipes and a basic style, from (A) Zoomstack, (B) VectorMap District, (C) Open Roads + Rivers + Names with polygons from A or B; all with Terrain 50 | Side-by-side prints scored on position, clutter, road classes, urban shape, coast, build effort; organiser picks. Each landmark class kept or moved to 6.2 |
| 2. Aeronautical data | AIXM parser with the selection table and traps (5.6); coast-boundary fix; ENR 2.2 MATZ parser and override file; ENR 5.5 parser (glider, microlight, parachute, hang-glider detail, T/U); obstacles (clustering, cables); VRPs; aerodromes (6.4) | Counts match the source each cycle (e.g. MATZ 27, glider 81, microlight 76, parachute 28, hang-glider 12, D 219); spot checks against AIP and chart squares pass; every trap has a passing test |
| 3. Cartography | Features in 6.1, iterating over reference squares; airspace banding on the snapped union | Every 6.1 item done, or moved to 6.2 by agreement |
| 4. Sheet product (v1) | Marginalia, A4/A3 at 1:250,000, command line; AIRAC rebuild | Section 8 passes on sheets for a real task area; clean rebuild on a new AIRAC cycle |
| 5. After v1: national and web | GB GeoTIFF, single-zoom tiles, viewer | Tiles and GeoTIFF built from the same project |
| Later | Task overlay (see below); a 1:500,000 chart switched by zoom, and an airspace overlay for other base maps such as OS 1:50,000 ([docs/WEB.md](docs/WEB.md)); 1:200,000 scale; "Future" features in 6.2 (danger-area prefixes first); web frame picker (could crop a pre-rendered 300 dpi raster with no server, rotating to true north); curated aerodromes; Northern Ireland | |

### 7.1 Phase 0 results (2026-12-03)

Code in [spike/phase0/](spike/phase0/) (throwaway; kept as reference): `prep.py` cuts the data, `sheet.py` builds the QGIS project and exports the PDF, `check.py` runs the digital exit tests, `run.sh` runs a command in the container. Run from the repository root: `spike/phase0/run.sh python3 prep.py`, then `sheet.py`, then `check.py`. Output: `build/spike/solent_a3.pdf` (A3 landscape, centre 50.78°N 1.30°W) and `build/spike/spike.qgz`.

| Exit test | Result |
|---|---|
| No raster images | **Pass.** `pdfimages -list` empty with colour-alpha tints, inside-edge tint bands (line `drawInsidePolygon`, a clip path), label halos, symbol levels, relief polygons, graticule, scale bar, layout shapes |
| Fonts embedded | **Pass.** 4 Fira faces, all embedded (not subset: the PDF is 29 MB; reduce later) |
| Map CRS from a PROJ string | **Pass.** `QgsCoordinateReferenceSystem.fromProj("+proj=tmerc +lat_0=… +lon_0=… +k=1 … +ellps=WGS84")` |
| Positions within 0.1 mm | **Pass.** 16 VRP test crosses read from the PDF vector content (PyMuPDF) against pyproj forward TM plus layout geometry: worst 0.018 mm, all errors +0.005 to +0.017 mm (a constant sub-0.02 mm offset; PDF page size is rounded to whole points, 420.16 × 297.04 mm) |
| Check lines | 100.004 mm in both axes in the PDF |
| Headless | **Pass.** `QT_QPA_PLATFORM=offscreen`, no X server |
| Render time, memory | Project setup 0.4 s; PDF export 6.6 s; peak RSS 400 MB (2 cores). Data prep for the sheet 12 s |
| XYZ tiles from the same project | **Pass.** `qgis_process run native:tilesxyzdirectory --project_path=…spike.qgz`, z11, 63 tiles in 3.7 s |
| Printed 100 mm lines, 6 mm margin | **Not done: needs the organiser.** Print `build/spike/solent_a3.pdf` on the Brother MFC-J5620DW at A3, actual size (no fit to page); measure both check lines (horizontal in the bottom strip, vertical in the white panel at the map's right edge) and confirm the map frame border is printed on all four sides |

Findings to carry forward:

- **Sea must be a layer**, not the layout map background: tiles and other exports do not see the layout background (tiles came out with white sea).
- **No provider subset filters on GeoPackage layers.** `setSubsetString` on one layer made a later layer from the same GeoPackage fail with "unable to open database file" (QGIS 3.44.16, GDAL 3.12.2; independent of WAL/journal mode and permissions; only with about 12 layers open). Pre-filter in `chart.gpkg` (as 5.1 intends) or filter in renderer/label rules.
- **Road casings need symbol levels** (casing pass, then fill pass), otherwise segment joins show as beads. Symbol levels stay vector.
- **Per-feature inside bands double up at shared edges**, as expected: the union banding rule (2.4) is needed.
- Graticule: the built-in map grid in EPSG:4326 (10′ lines, interior ticks, labels inside the frame) works in the TM sheet CRS and draws curved/tilted lines correctly. Maximum convergence on this sheet 0.57°.
- The 27700 → sheet transform used QGIS's default operation; the OSTN15 grid is not installed in the image. Acceptable per 5.2 (2–5 m); decide in Phase 1 whether to add the grid for both ingest and render.
- A3 landscape with the strip along the bottom gives a 408 × 265 mm map (102 × 66 km), not the 97 × 71 km in 5.3; the vertical check line needs a home (spike puts it in a small panel over the map edge). Settle layout per paper/orientation in Phase 4.
- The spike's airspace comes from the NATS KML footprints and is for the spike only; Phase 2 parses AIXM as planned.

### 7.2 Phase 1 progress (2026-12-03)

**Done:**
- `airmap` package; run everything through [bin/airmap](bin/airmap) (toolchain image `airmap-toolchain:2`, which adds `osmium-tool` and shapely). `bin/airmap --sh "..."` runs any command in the container. Tests: `bin/airmap --sh "python3 -m pytest -q tests"`.
- **Fetch** (`bin/airmap fetch [--only nats|os|osm] [--cache DIR]`), recorded in `data/manifest.json`:
  - NATS: AIXM, obstacles, VRP chosen as effective on the build date (`_CORRn` handled), `.sha256` verified; aerosite CSV discovered from the resources page; AIP HTML ENR 2.2/5.5/5.1 for the effective AIRAC folder (computed from the 28-day cycle; there is no listing). Obstacles are now the 2026-11-26 file.
  - OS: Downloads API, md5 checked, unpacked into `data/src/os/<product>/`, zip deleted (Terrain 50 grid kept zipped, read through `/vsizip/`). A cached copy with a different md5 is used and marked `stale_cache` (the cached Zoomstack is the 2026-04 release; OS lists a newer one). Unpacked files beside a cached zip are hard-linked, not re-unpacked.
  - OSM: Geofabrik **no longer publishes a GB extract**; the dated UK extract (`united-kingdom-YYMMDD.osm.pbf`, 2.3 GB, md5 checked) is used and must be clipped to GB. `osmium tags-filter` keeps landmark and runway tags.
  - A disk guard refuses any download or unpack that would leave under 5 GB free.
- **Reference squares** (`bin/airmap reference`): [reference/squares.yaml](reference/squares.yaml) defines six 26 km squares on map 52803 (Isle of Wight west, Salisbury Plain, Reading, Bristol, Malverns, Portland; the scan reaches only 52.7°N, so high relief is the Malverns). Control points fitted second-order (RMS 74 m, max 122 m), unwarped WMS fetched in 512 px tiles, warped into each square's own centred TM. Stored in `data/cache/mapwarper/` (never committed).
- **Comparison build** (`bin/airmap compare-build [square] [--cand A|B|C]`): shared terrain (relief bands, 200 ft contours, grid-summit spot heights) and candidates in one common schema ([airmap/build/candidates.py](airmap/build/candidates.py)); recipes in [airmap/build/generalise.py](airmap/build/generalise.py).
- **Review sheets** (`bin/airmap --sh "python3 -m airmap.render.compare_sheet [square]"` → `build/compare/review_<square>.pdf`): A3, all panels at 1:250,000: chart scan, A, B, OS 250k raster, C, and chart with A overlaid; true VRP positions as magenta crosses.

**Findings:**
- Open Roads has `form_of_way` `Collapsed Dual Carriageway` (one centreline for a dual road) as well as separate `Dual Carriageway` links: the dual attribute needs no geometry merge; separate links merge visually with symbol levels.
- Zoomstack has pre-generalised National/Regional/Local variants of woodland, surface water, waterlines and urban areas; A uses Regional.
- Open Names has **no population**; ranking is by `local_type` only (City, Town, Village, Hamlet). Zoomstack `names` gives the same places, so names do not separate A from C.
- **Spot heights come from VectorMap District** `spotheight` (33,263 surveyed points, metres), thinned to the highest within 5 km. Worcestershire Beacon reads 1394 ft, as on the chart; Herefordshire Beacon 1109 against the chart's 1114. Terrain 50 vector is therefore not fetched (`Terrain50Vector` stays defined but off by default). Grid-summit detection remains as a fallback.
- VectorMap District has no land or urban layer: B's land is the area minus `tidal_water`, B's urban areas are buildings closed by 80 m (the slowest step: up to 54 s per square). Its roads carry `Collapsed Dual Carriageway` in `classification`; named places carry `font_height` (Extra Large … Small), usable as rank; its water lines are unnamed.
- Zoomstack rail, stations and power lines match VMD feature for feature (same source).
- **OSM landmarks** (purple on the review sheets; per-square counts printed on each sheet). Early read, to confirm on the printed sheets: hill figures, hill forts, lighthouses, runways and windmills look usable; `man_made=mast|tower` + communication gives far too many masts (101 in the Bristol square) and needs a selection rule (e.g. `height`) or moves to 6.2; `power=plant` includes solar farms and needs `plant:source` filtering; `natural=cliff` is plentiful on coasts (candidate for the 6.2 cliff item); monuments need a rule. Nodes and areas for the same object are merged within 300 m.
- QGIS labelling: road geometry must not be a label obstacle, road numbers need merged lines and a repeat distance (60 mm), and place labels need top priority, or towns go unlabelled. QGIS expressions do not support `CASE value WHEN …` (the label silently disappears); use `CASE WHEN …` or `map_get`.

**Visual review (ready):** `build/compare/review_<square>.pdf` for all six squares (built 2026-12-03). The organiser prints them at actual size on A3, scores A, B and C (position, clutter, road classes, urban shape, coast, legibility), picks the base source, and says which landmark classes to keep. Later the same squares are re-rendered for Phase 3 style rounds. Rebuild: `bin/airmap compare-build && bin/airmap --sh "python3 -m airmap.render.compare_sheet"` (about 4 minutes).

**First review (organiser, 2026-12-03)** and what changed:
- Position: A, B and C all correct.
- Road classes: A (Zoomstack) closest, including the smaller roads. **Roads from Zoomstack.**
- Urban shape: B (buildings) closest to the chart; **urban areas from VMD buildings**, drawn **grey** as on the chart (yellow is for relief only).
- Names: B far too many; A and C more than the OS raster and many more than the chart. **Names from the OS 1:250k raster gazetteer** (`250K_Raster_Gaz_2026.txt`, OGL; 25,473 names in their printed case), kept where they match an Open Names populated place within 2 km. CAPITALS = towns, Title Case = villages. Checked on the Isle of Wight: chart capitals LYMINGTON and YARMOUTH, and chart villages Milford on Sea, Downton, Lower Pennington, Totland and Freshwater, all match; PORTISHEAD (missing from A and B) is present. The CAA name selection appears to follow the OS 1:250k selection.
- Coast: inland water (e.g. the Fleet behind Chesil Beach) was a different blue from the sea; **all water now the sea blue**.
- VRPs: placed correctly; now drawn CAA-style (circle-cross, boxed "VRP" + name). May be thinned later for clutter.
- Railway stations: circle with **red centre**. Power lines: **purple**, 0.3 mm. Masts: mast icon (original artwork, [airmap/render/symbols/mast.svg](airmap/render/symbols/mast.svg)).
- OSM landmark labels on the first sheets: "Pwr" = `power=plant`, "Mon" = `historic=monument`. Power stations are now limited to thermal/nuclear (`plant:source` not solar, wind, battery or missing) and labelled "Power Sta"; monuments are dropped (no selection rule).
- Legibility could not be judged through the clutter: the review sheet now has a "D without place names" panel.

These form **candidate D** (`candidate_d` in [airmap/build/candidates.py](airmap/build/candidates.py)): Zoomstack roads, rail, water, woodland and land; VMD urban; gazetteer names. Review sheets round 2: top row chart, D, D without names; bottom row OS raster, A restyled, chart with D and OSM overlaid.

**Second review (organiser, 2026-12-03): D accepted as the base**, with these changes (sheets re-rendered as round 3):
- Names: still too dense; names matter less than features from the air. Villages are now kept only where VMD has at least 25 buildings within 500 m and no other kept name is within 2.5 km; all gazetteer towns stay. Isle of Wight: Norton and Norton Green gone; YARMOUTH and Totland kept, as on the chart.
- Water names: bays were missing (Colwell, Totland, Alum, Thorness). The gazetteer has almost none, so bays, estuaries and seas come from Open Names (`local_type` Bay/Estuary/Sea, 500 m apart), drawn blue italic. Alum Bay is in the data but its label is dropped under the NEEDLES LIGHTHOUSE VRP box; offshore placement of water names is Phase 3 labelling.
- Coast: foreshore drawn sea blue, so estuaries have no grey "coast".
- VRPs (from the legend, no screenshot needed): white-filled circle-cross; the name alone in a box on one line; small "VRP" on the box's top edge. An invisible footprint the size of the box makes other names keep clear (QGIS collision ignores label backgrounds; feature obstacles must stay enabled on that labelling rule).
- Obstacles: the chart's large mast icons are the NATS obstacles (dataset threshold about 300 ft AGL). Now drawn from the NATS obstacle file ([airmap/build/obstacles.py](airmap/build/obstacles.py); cranes excluded; classes turbine, single, multiple, high ≥ 1000 ft AGL, each lit or unlit) with original legend-style glyphs in [airmap/render/symbols/](airmap/render/symbols/), labelled italic AMSL over (AGL). OSM masts only where `communication:*` or height ≥ 40 m, not within 500 m of a NATS obstacle, small and unlabelled (Reading: 7, was many).
- **Burghfield 650 (501)** (on the 2023 chart, centre of R104) is **not in the 2026-11-26 NATS obstacle dataset** (nothing within about 10 km). Not added by hand; check against AIP ENR 5.4 / the eTOD source before Phase 3.
- Georeferencing offset between the scan and our data: our fit of the scan (RMS 74 m, max 122 m, i.e. 0.3–0.5 mm) is the likely cause; NATS VRPs land on the chart's VRP symbols and OS data is metre-accurate. Local control points per square would reduce it if it gets in the way of review.
- Line work: power lines #595096, 0.5 mm, with pylon ticks every 8 mm; railways 0.5 mm with cross-ticks every 6 mm; stations solid red, no outline; rivers and roads thicker; motorway lighter blue; motorway junctions from Open Roads `motorway_junction` drawn as a blue disc with the white number.
- QGIS notes: SVG markers that use `param(outline-width)` need an explicit stroke width or QGIS draws them as blobs; a label rule with `obstacle=False` also stops its features being obstacles.

**Third review (organiser, 2026-12-04)** and changes (round 4):
- **OSM masts dropped**: the NATS obstacle file is the only obstacle source (the chart shows only notified obstacles; OSM masts added clutter that is not on the chart and mixes authorities). `mast`/`tower` removed from the OSM filter and the classifier.
- Stations: red dot with a thin black ring.
- Pylons: power lines are split into runs drawn west to east (`eastward_runs`; near-vertical segments keep the run's direction), so the pylon glyph is never upside down; on north-south lines it lies on its side.
- VRPs: bigger marker (3.2 mm); name wrapped at 11 characters, 6 pt; "VRP" on the box's top edge at the same 6 pt; the box hangs from a fixed top edge so the tag needs no per-feature offset. Box geometry constants in `VRP` in [airmap/render/style.py](airmap/render/style.py) (`debug_alpha` shows the obstacle footprint).
- Place names quieter: city 7.5 pt, town 6.5 pt bold black; village 5 pt regular dark grey; water 5 pt blue italic; halo 0.4 mm.
- Known: BRISTOL loses its label where the CLIFTON SUSPENSION BRIDGE box covers the city centre; town labels need more candidate positions (Phase 3 labelling).

**Phase 1 closed (organiser, 2026-12-04).** Base map: candidate D. Landmark classes: lighthouses, windmills, hill figures, power stations and runway patterns kept (`landmarks.V1`); racecourses, hill forts, mineshafts and cliffs moved to 6.2; OSM masts omitted; OSM `aerodrome` points not drawn (aerodromes come from 6.4). Further style corrections are Phase 3, judged with airspace on top.
- The full UK OSM extract is kept (disk is sufficient). It is not clipped to GB: every build extracts by sheet bounds, so Northern Ireland never reaches a sheet.
- Zoomstack: the cached zip (`one-off-data/`, downloaded 2026-11-23, 4,301,453,983 bytes, md5 `19c18967…`) holds the 2026-04-21 GeoPackage; OS now lists release 2026-12 (4,317,333,511 bytes, md5 `85728f7a…`). The fetcher now downloads the current release when a cached copy differs (falling back to the stale copy only if the download fails), and `unzip` writes to a `.part` file and renames, so it never rewrites a hard-linked cache copy in place. Refresh started 2026-12-04; rebuild D afterwards.

**Disk (2026-12-03, after Phase 1 downloads):** 35 GB free. Largest items: VMD 7.9 GB, Zoomstack 12.6 GB (+4.3 GB zip in `one-off-data/`), OSM UK 2.3 GB, Open Names 2.2 GB, Open Roads about 2 GB, toolchain image 3.3 GB (`:0` removed).

**Task overlay (future):** the competition task format is unknown. Likely approach: one internal GeoJSON form (ordered turnpoints with name, position, optional radius; track line) with adapters for CSV, GPX, KML and any real task format; orientation and centre chosen to fit the task. Labels and track styling must leave ground features along the track readable.

### 7.3 Phase 2 results (2026-12-04)

Build: `bin/airmap aero-build` writes `build/aero/aero.gpkg` (layers airspace, matz, site, aerodrome, runway, obstacle, wind_farm, cable, vrp) and `report.json`/`report.md`. Review sheets: `python3 -m airmap.render.aero_sheet [squares]` gives `build/aero/review_<square>.pdf` (chart | map D + aero data | chart + magenta overlay, with a listing). The styles are provisional; cartography is Phase 3. All PLAN 8 count checks pass on AIRAC 2026-11-26: MATZ 27, glider 81, microlight 76, parachute 28, hang-glider 12, D 219, R 47, P 2.

Modules ([airmap/aero/](airmap/aero/)) and the decisions in them:
- **Selection** (`select.py`): an explicit table maps every (type, localType, activity) in the file to a layer or to "not drawn" with a reason. A combination the table does not list is drawn as unclassified, with a warning (round 6). St Athan LFZ is drawn as CAS. Vertical rule: base ≤ 5000 ft ALT, or FL55 unless `minimumLimit` > 5000 ft. An ATZ is hidden when it lies inside surface-based CAS whose ceiling is at or above the ATZ top (24, e.g. Farnborough inside CTR 1).
- **Geometry** (`aixm.py`): arc bearings are true and swept from start to end; arc ends snap to the neighbouring published vertex within 300 m (this removed 54 invalid polygons). `LineStringSegment` runs along a parallel. Densification: geodesic every 1 km, arcs every 2°.
- **Coast boundaries** (`coast.py`, trap 2; rewritten in round 6): chords are replaced by a walk along the dissolved Zoomstack `land`, by one general method with no per-area traces. It follows the side the AIXM note names ("east coast") when both ways round are possible, otherwise the shorter; where the two vertices are on different land masses it walks each and crosses at the nearest points (up to 5 km). A result more than 4× the chord (+3 km) is flagged to check; over 20× is rejected. A case that cannot be walked keeps the chord, with a warning. Compared with the earlier hand traces (organiser, 2026-12-04), Raasay is within 10 m and Cape Wrath SE identical.
- **NOTAM boundary**: broken only where activation says "activated/published by NOTAM" without published hours ("…; and as activated by NOTAM" is solid). There are 50 areas. Overrides by name are possible (none yet).
- **"Hours: See above"** (ENR 5.1, D123 Imber, D125 Larkhill, D126 Bulford, D128 Everleigh): checked in the ENR 5.1 HTML. The phrase points back to the area's own remarks, which give an H24 normal limit (3000 or 1400 ft ALT H24), so the areas are always active and drawn solid, as on the chart. A "See above" area without an H24 remark is reported UNRESOLVED (none at 2026-11-26).
- **More than one class** (7 cases, e.g. Manchester TMA 1 A,C; Redhill ATZ D,G; listed in the report): show all classes, in AIP order (organiser, 2026-12-04, until better known).
- **OCNL labels**: where the remarks give one unscheduled normal limit and an "OCNL notified" maximum, the label prints `ident/normal OCNL/max` (D014/5.0 OCNL/15.0, D128/1.4 OCNL/50.0, as on the chart); this covers 40 areas. Areas with time-scheduled limits (D123, D125, D127, D203) print the maximum only. FL999 prints as UNL.
- **MATZ** (`enr22.py`): from the ENR 2.2 para 2.4 table, 27 rows required. Stubs are built in a local azimuthal projection. Overrides with a remark check are in [reference/matz_overrides.yaml](reference/matz_overrides.yaml): the Warton rectangle, Mildenhall (south stub width and join with Lakenheath) and Culdrose with Predannack. If an overridden remark changes, the old override is applied with a warning (round 6).
- **ENR 5.5 sites** (`enr55.py`): the kind comes from the name; T (aerotow) and W (winch) marks come from the name suffixes. The winch label "/n.n" is the upper limit rounded up; hang-glider sites use max(2000, upper). "Site elevation: SL" reads as 0.
- **GB filter** (`gb.py`): boxes for Northern Ireland (two, so the Mull of Kintyre stays in), the Isle of Man and the Channel Islands. Everything drawn passes it.
- **Obstacles** (`obstacle_groups.py`): wind farms are single-linkage groups at 1 km with at least 3 turbines (409 farms, 189 with 10 or more). Cables are inferred from TRANSMISSION_LINE points as minimum-spanning-tree spans of up to 2.5 km, marked as inferred and drawn (organiser, 2026-12-04: the source does not say which points are joined; 36 spans listed in the report). Burghfield 650 (501) is not in the NATS dataset and is not drawn (organiser: what is not in the dataset cannot be drawn).
- **Aerodromes** (`aerodromes.py`, 6.4): AIXM aerodromes with runways from centreline points, merged with the aerosite CSV. Categories:
  - NAV rows merge into the aerodrome within 2 km;
  - MILITARY anywhere in civil/military means military (Benson);
  - an AIXM/CSV pair merges only within 500 m with a shared name word (Elstree/Aldenham Grange and Leeds Bradford/Coney Park stay separate);
  - sites with no sheet flag are dropped, except military ones (6 kept: Chetwynd, Cranwell North, Hereford, Merryfield, Waddington, Weston on the Green).

Spot checks against the chart squares:
- **Salisbury Plain**: matches (D125/50.0, D120/2.5, D127/12.0, Upavon G/3.6, ATZ and MATZ outlines).
- **IoW west**: matches (Solent CTA D 2000–5500, Limerstone 550 /2.6).
- **Portland**: matches after the OCNL rule (D014/5.0 OCNL/15.0, D021, D026; the coast-fixed boundary follows the shore).
- **Reading**: matches (LTMA A 3500+ and 2500+ boundaries, R104/2.4, R101, Benson MATZ, Blackbushe ATZ, Whittles and Harpsden sites).
- **Bristol**: matches (CTR D SFC–FL105, CTA D 1500–FL105, VRPs). On the chart but in no source: CLUTTON HILL 600 (not in the aerosite CSV) and the Ashton Court BALLOONS mark (ENR 5.5 lists only Marsh Benham).
- **Malvern**: matches (Croft Farm; Berrow is at the square edge). On the chart but in no source: STRENSHAM 82 heliport. We draw D218B Fairford (FL50–FL240, UAS) which the older scan lacks; base FL50 passes the 2.4 rule. Labels for P/R/D areas with a base above the surface (show "FL50–FL240"?) are a Phase 3 question.

Exit test met: counts match (PLAN 8 table in the report), spot checks pass on all six squares, every trap in 5.6 has a test on a real feature (`tests/test_aixm.py`, `tests/test_coast.py`), and the OCNL, "See above" and coast-override rules are tested. 59 tests pass. The second review (7.4) followed; then Phase 3.

**Organiser checks against a current CAA chart** (not blocking; record the outcome here):
1. Raasay: the traced route up the east coasts of Raasay and Rona, crossing Caol Rona.
2. Cape Wrath SE: whether the chart includes Loch Eriboll (the literal coast does).
3. Inferred cables: compare a few spans with the chart's cable symbols. Suggested: Thames crossing (KT03 Broadness / TVAA), Severn (Uskmouth cables), Humber (suspended cable Humber), Loch Long (SC11), Devon and Somerset S/CABLE.
4. ~~Burghfield 650 (501)~~ **checked** (organiser, 2026-12-05): on the 2023 chart, not on a current one. The NATS dataset is right to omit it.
5. Multi-class airspace shown as e.g. "A,C": confirm the chart convention.
6. Clutton Hill 600, Ashton Court balloons, Strensham heliport: on the chart but in no source we use.
7. ~~FL245 controlled airspace with two classes~~ **decided** (organiser, 2026-12-04): "+" when the upper limit is above the chart limit (5000 ft / FL55), apostrophe for feet, class below FL195, no class letter on ATZs and TMZs (2.4). Implemented.
8. ~~Bicester and Milfield~~ **checked** (organiser, 2026-12-04): neither shows a winch altitude on a current chart (Bicester is "G" alone on the 2024 chart; /3.3 on the 2003 chart). Matches the build.

Zoomstack refresh done (2026-12-04): release 2026-12 is unpacked to `data/` (12,630,077,440 bytes) and recorded as current in the build report. The `one-off-data/` zip and GeoPackage (2026-04-21, about 17 GB together) are no longer used and can be deleted.

### 7.4 Second review of the airspace code (2026-12-04)

Fresh session (11.2). Read `aixm.py`, `select.py`, `coast.py`, `build.py`, `gb.py`, `enr22.py`, `enr55.py` and the overrides, then tested each assumption against the 2026-11-26 data (probe scripts, not kept). Fixes are in `ca2144d`, with tests (66 pass). The build counts (PLAN 8) still pass.

**Fixed:**
- **GB filter dropped airspace that reaches GB sheets.** An airspace was dropped when its representative point fell in an out-of-scope box. So the Isle of Man CTR (SFC–FL105, 40% outside the box), Channel Islands CTR South (SFC–FL80, up to 50.0°N, within reach of an A3 sheet south of Portland), Strangford CTA 2 and Belfast TMA 2 were dropped, while Strangford CTA 6 (51% inside a box) was kept. Now airspace is dropped only when wholly inside a box. The four are drawn and listed in the report as "reaching from outside GB"; CAS drawn goes from 204 to 208.
- **Aerotow-only glider sites got a winch-cable label.** `winch_label` ignored the (W) mark: Bicester (AD) (T) and Milfield (T), which notify 2000 ft AGL, would print "G /n.n". The label is now given only for (W) sites and hang-glider sites (all treated as winch sites, 2.4). The build fails if such a site's upper limit is not FT AGL.
- **Crash in the coast fixer** when no land lies near the vertices (formatting `None`). Fixed and tested.
- **Other "then along the …" notes were silent.** Ballykinler (NI, not drawn) has "then along the river". Any "along the" note that is not a coast is now listed in the report, with the chord kept.
- **Polygon repairs were silent.** When a ring is invalid, `make_valid` keeps the largest part; the area dropped is now reported (Shoeburyness: 2 slivers, 0.005 km²).
- **MATZ remarks.** A "non-standard" remark on a zone without an override would have been drawn as standard without notice. It now fails the build. Middle Wallop ("Non-standard reference point aligned with common radar touchdown point") is recorded as reviewed: the table position is that point, so the shape is unchanged.
- **Edges between segments** took the kind of the segment before (a 24 km Raasay chord would have been drawn as a straight lat/lon line had the override gone). They are now geodesics. Current output is unchanged: such edges have length only at the coast and river chords.
- **Guards:** a `minimumLimit` not in FT fails; any drawn airspace other than hang-glider and parachute sites with a limit above ground level (e.g. Belfast TMA 1, base 700 ft AGL, NI) fails, because labels read limits as altitudes.

**Checked, no change needed:**
- Each Airspace has one BASELINE time slice, so reading the first is safe.
- Every arc has published vertices on both sides and snaps within 300 m; no arc meets another arc or a circle. Every `LineStringSegment` keeps one latitude.
- Coast walks: all six fixed boundaries were plotted on Zoomstack land and each follows the stated coast. Shoeburyness keeps Foulness Island inside, along its north coast; Portland, Lyme Bay North and Applecross are as described. The walk ignores the stated direction ("easterly", "north coast") and takes the shorter way. That is right for all six; a new case is caught by the length test and listed in the report.
- NOTAM boundaries: all 15 activation wordings were classified by hand and agree. Otterburn D512A ("Not from … Activated by NOTAM") is broken. D512B (upper limit extension only) and Balmoral R704 (date periods) are solid. Of the 53 areas without an activation statement, the 7 that mention NOTAM in their remarks (Porton, Stanford, Longmoor, Fingringhoe, Sennybridge, Barry Buddon, Credenhill) use it only for an "OCNL notified" higher limit, so solid is right.
- OCNL labels: no normal ceiling is at or above the maximum or at or below the base. Porton, Sennybridge, Imber and Larkhill have scheduled limits and print the maximum, as designed. All four "See above" areas have an H24 remark.
- Hidden ATZs: ATZ tops are in ft MSL, the same basis as the CAS ceilings they are compared with; the list is unchanged. Derby ATZ's "except that part … East Midlands CTA, base 1500 FT" is a vertical exclusion, so the circle is drawn whole.
- MATZ: Lakenheath's 056 stub starts at the surface, as published. The other remarks (Boscombe Down, Odiham, Ternhill, Topcliffe, Wittering, Lakenheath) are operational.

**Raised for the organiser** (7.3 checks 7 and 8; both settled 2026-12-04, see 7.3 and 2.4):
1. **FL245 volumes with two classes.** Manchester TMA 1 (A,C), Scottish TMA 1 and 5 (D,C) run to FL245, and the second class is the class C of UK airspace above FL195. With the current rules (all classes; "+" only for an upper limit of exactly FL195) they print "A,C 3500-FL245". Recommendation: for CAS, print the class that applies below FL195, and "+" when the upper limit is FL195 or above ("A 3500+", "D 4500+"). Check against the chart before changing. The other multi-class cases are ATZs (Redhill, White Waltham: D,G where part of the ATZ is inside a CTR) and TMZs (Moray Firth E,G; Seagreen G,D). The CAS label rule in 2.4 does not cover them; settle in Phase 3.
2. Bicester and Milfield: confirm that the chart shows no winch altitude.

Outcome (organiser, 2026-12-04): both items settled; the CAS label rule in 2.4 was rewritten ("+" above the chart limit, apostrophe for feet, no class on ATZ/TMZ), commit after `c117f12`. Review PDFs: only `review_iow_west.pdf` was re-rendered to check the new labels; re-render the others with the next Phase 3 round.

### 7.5 Phase 3 progress (2026-12-04)

**Round 1: aeronautical symbology** (commits `91492fe`, `71e37d5`). Review sheets: `build/chart/review_<square>.pdf` for all six squares (A3; CAA chart scan beside our chart at 1:250,000, notes and the round's questions on the right, the square's airspace listing below). Rebuild: `bin/airmap aero-build && bin/airmap --sh "python3 -m airmap.render.chart_sheet"` (aero build 17 s; six sheets 12 s). Each sheet holds one raster, the chart scan; our panel is vector and all fonts are embedded.

Build ([airmap/aero/bands.py](airmap/aero/bands.py), run by `aero-build`, layers in `aero.gpkg`):
- **Banding on the snapped union (2.4).** Displayed CAS is cut into disjoint regions; where volumes overlap the lowest base governs, then the stricter class. Regions with the same label are dissolved and split into connected parts, each named after the volume covering most of it. The union is closed by 20 m before banding, and gaps between regions go to the neighbour sharing most boundary, so separately densified shared edges do not show as level changes (tested: an 8 m mismatch gives one region and no narrow band). Wide band 2.5 mm (625 m) inside the union's extremity, coloured by the region it lies in; narrow band 1.0 mm centred on each level change, each half in its own side's colour; bands are disjoint, so translucent tints never double. GB: 188 regions. Volumes that govern no region (wholly under a lower volume, so unlabelled): Holyhead CTA 17, St Athan LFZ (listed in the report).
- `sfc_tint`: one layer for surface-based CAS regions and visible ATZs (no double tint). `prd_band`: 2.5 mm inside band of each P/R/D area. `matz_union`: all MATZ parts dissolved, so amalgamated zones show one outline. `cas_label_line`: each region's boundary offset inwards by half the wide band (mid-band on the extremity, just inside the narrow band at a level change); `cas_label_point` for regions too small for a 6 km line.
- **Runway patterns (6.4):** aerodromes without AIXM runways take OSM `aeroway=runway` within 2 km of the runway midpoint, if hard: surface asphalt, concrete etc., or untagged at military, disused and licensed fields (not at unlicensed strips). Grass strips keep the minor-aerodrome symbol, as the legend's "hard runway pattern" implies. Result: military 39 of 60, unlicensed 31 of 294, disused 36 of 175 have patterns.
- Turbines carry `farm`, `farm_major`, `farm_top`: a major farm (10+) is drawn as one shaded area with only its highest turbine; in any farm only the highest turbine is labelled.

Style ([airmap/render/aero_style.py](airmap/render/aero_style.py); the Phase 2 review styles in `style.py` stay for `aero_sheet`):
- CAS: translucent bands, class A magenta, D blue-violet, E pale violet; C drawn as D (no legend entry). Label along the line: "SOLENT CTA [D] 2000'+" with the class letter reversed out of a filled box (QGIS HTML label, `background-color`; stays vector). Label name = AIXM name without the sector number.
- ATZ magenta dots; MATZ dotted outline with faint fill and "MATZ" on the core; TMZ/RMZ scallops inside the boundary (`forceRHR`; checked); P/R/D crimson boundary, dashed when NOTAM-activated, hatched band, label as in 7.3.
- Aerodromes: runway pattern 1.0 mm (civil blue-violet, government magenta, disused grey-violet); minor-aerodrome disc; heliport H circle; disused dashed circle; label NAME and elevation (aerosite county suffix dropped). Sites: G and M circles, winch label "/n.n"; "G/n.n" beside an aerodrome; parachute and hang-glider glyphs (original artwork); T/U marks.
- Draw order: obstacles above VRP markers (a VRP's white disc hid the Clifton obstacle). Obstacle and site labels may overlap other text when there is no free position.
- QGIS findings: a feature that matches no renderer rule is **not labelled** (aerodromes with runway patterns, "G/n.n" and T/U marks need an invisible symbol rule); a feature whose label text is NULL is **not a label obstacle** (labels covered the parachute glyph), so the site and aerodrome layers add a blocking rule (`drawLabels = False`).

Spot checks against the chart squares (screen, round 1): Bristol CTR label inside the circle as on the chart, Bristol runway, CTA bands; Reading LTMA level changes as narrow bands with labels either side, R104/2.4 and R101/2.4 hatched, Blackbushe and White Waltham ATZ dots; Salisbury Plain D125/50.0, D128/1.4 OCNL/50.0, D126/1.4 OCNL/FL90, Upavon G/3.6, Netheravon parachute and ATZ, Boscombe Down military runway pattern and CMATZ; IoW Solent CTA band, Limerstone 550 /2.6; Portland coastal D areas; Malvern Croft Farm, D218B/FL240. Not yet exercised by any square: TMZ/RMZ, major wind farm, cable, microlight circle.

**Questions for the organiser (round 1; also printed on the sheets):**
1. Band widths (wide 2.5 mm, narrow 1.0 mm) and tint strength.
2. Narrow band centred on the level change, half in each side's colour: acceptable?
3. Class C has no legend entry: drawn like D.
4. CAS label name: full AIXM name without sector number ("LONDON TMA"); the chart abbreviates ("LTMA").
5. Aerodrome labels: name and elevation only (ICAO code and frequency are 6.2).
6. Add review squares for features not yet seen: a TMZ, a major wind farm, a cable crossing (e.g. Severn), a microlight site. The chart scan (map 52803) reaches 52.7°N, which limits the choice.
7. Style source (5.1): settled (organiser, 2026-12-05): one settings file, no QML.

**Round 1 review (organiser, 2026-12-04)**; progress in round 2 below:
- **Review sheets on A4** (most use is A4; the test printer is loaded with A4).
- **CAS labels: revert to the legend's "+" rule.** Bristol is "SFC-FL105", "1500'-FL105" on the chart, while the LTMA is "2500'+": "+" only when the upper limit is FL195 or above (as in `c117f12`), not "above the chart limit" (`a11ebf9`). Correct 2.4 and `_upper_plus` in `build.py`, and their tests.
- Bands half as wide again: wide 3.75 mm, narrow 1.5 mm.
- Bands only on the inside of the airspace, with a darker line on the boundary itself. **Decided (organiser, 2026-12-04):** at a level change the narrow band lies wholly on the side with the **lower base**: it hints that the airspace on that side is lower. Labels always sit inside the airspace they describe.
- No class C in UK airspace below FL195, hence no legend entry: drop the C colour (any C left would be a data error; fail or report).
- Use "LTMA" for the London TMA (special case); other names stay as they are.
- ICAO codes and frequencies on aerodrome labels: wanted, not urgent.
- Road number labels in the colour of their road; drop labels where cluttered.
- ATZ and MATZ: fewer, larger dots. ATZ dots and restricted-area boundaries in #912958. Danger-area dashes thicker and longer.
- Suppress P/R/D hatching where two areas meet (clutter at D123/D125/D128 near Netheravon): hatch only along the outside of the union of adjoining areas.
- Layer order: railways over/under roads differ from the chart (investigate: data level or cartographic choice); power lines on top of the features they cross.
- Motorway services as an "S" diamond: no OS source; OSM `highway=services` (add to the OSM filter). Roundabouts: Open Roads `form_of_way` = Roundabout (56,912 links); critical for telling a roundabout from a junction. Draw both.
- Portland Heliport ATZ: correct (current charts have it; the 2023 scan does not).
- New review squares for TMZ, major wind farm, cable and microlight site, using the northern sheets: Mapwarper maps 52827 and 52830 (fetch their control points; `reference/squares.yaml` takes a `map` id per square).
- Style source (question 7), **decided (organiser, 2026-12-04):** keep the Python style and a QGIS project in sync. The build writes a `.qgz` the organiser can open and adjust in QGIS Desktop; the changes are read back into the Python style. The aim is to show style changes rather than describe them in words (ATZ dots do not bunch; the question was about a better way to give feedback). See HANDOVER.md.

**Round 2 (2026-12-04, commits `24ad79d` onwards): A4 review sheets in `build/chart/`.**
Done: A4 landscape sheets; "+" only from FL195 (2.4); bands 3.75 mm and 1.5 mm with a darker boundary line; level-change band wholly on the lower-base side (split where bases are equal); "LTMA"; ATZ dots 0.9 mm every 2.0 mm, MATZ 0.8 every 2.2; ATZ and P/R/D boundaries #912958; NOTAM dashes 0.5 mm, 3.0/1.5; road numbers in road colour, 90 mm repeat, lowest priority, none on roads under 25 mm; power lines above roads and railways; hang-glider sites as a 10.5 mm site symbol (the AIXM 2 NM circle is no longer drawn); P/R/D hatching merged where areas adjoin or overlap (an area wholly inside a larger one keeps its own); roundabouts from Open Roads (motorway, A and B only; 25 m or more; closer than 350 m, the largest is kept); motorway services from OSM `highway=services` as a blue "S" diamond (pairs within 700 m merged; added to the OSM filter, existing extract re-filtered); each sheet also saves `build/chart/<square>.qgs` with our layers and relative paths, for editing in QGIS Desktop.
Open: railway/road order (investigate); new review squares on maps 52827 and 52830; reading changes back from an edited QGIS project; class C (Holyhead CTA 2, 6, 7, 12, 17, 19 are class C, FL35 to FL195, in the AIXM; drawn like D, organiser to confirm); parachute zones as fixed symbols?; roundabout selection and size; ICAO codes and frequencies (later).

**Round 2 review (organiser, 2026-12-04) and round 3.**
- Answers: the Holyhead class C airspace probably serves the Irish airports (no current chart of the area to compare); it stays as in the data, drawn like D. Parachute drop zones stay full size; only hang-glider and glider sites use a smaller symbol circle. **The hang-glider circle size is safety-relevant:** pilots avoid the circle but may not keep further away than it.
- Site circle: **1 NM radius, 14.8 mm**, no fill, for hang-glider and glider launching sites (including round gliding aerodromes). Measured on the chart scan: Limerstone Down and Upavon both fit at 14.6 mm. No published reference for the symbol size has been found; the legend sheet is reduced and gives none.
- Aeronautical type doubled as asked: CAS 14 pt, P/R/D 13 pt, aerodrome names 12 pt wrapped at 9 characters. On screen this is about a quarter to a third larger than the CAA chart (CAS about 11 pt, aerodromes about 9 pt would match); judge on paper.
- Aerodrome field outlines from OSM `aeroway=aerodrome` areas (within 500 m, at least 0.2 km2), filled in the aerodrome colour; smaller or missing outlines keep the minor-aerodrome disc. Untagged OSM runways under 1000 m are no longer assumed hard (Deptford Down).
- Larger parachute glyph; ATZ dots 1.6 mm every 3.2, MATZ 1.5 every 3.4; lighter, less pink surface tint; roundabout rings in their road's colour.
- Bay and sea names moved to the nearest clear water within 2 km (box off the land, clear of each other and of VRP boxes), otherwise dropped; lake names (Open Names `Inland Water` on lakes of 0.2 km2 or more) and river names (Open Rivers, 6 km or more in the area) added. `compare-build` now needs `aero-build` first (VRP positions).
- Frequencies: the AIXM links ATC services to airspaces (Solent CTA 2 gives 120.230, as printed on the chart; Bristol CTR 125.655 against 125.650 on the 2023 scan). Not yet drawn: the rule for choosing among several frequencies needs agreement and tests. Squawk codes ("7011") not yet located.
- Method for matching the chart (question): measure symbol and type sizes from the scan (visual reference only; nothing traced, PLAN 9), the organiser marking up printed sheets or screenshots, and edits in QGIS ([docs/QGIS.md](docs/QGIS.md)).
- Open after round 3: VRP boxes placed over water or clear ground (they now cover large airspace labels, e.g. Hurst Castle over SOLENT CTA); Thorness and Colwell Bay names lose to airspace and VRP labels; Brighstone village is dropped by the village thinning in favour of Moortown (the chart shows Brighstone: rank villages by building count); THE SOLENT not named; railway/road order; northern review squares; frequencies; reading QGIS edits back.
- README.md, LICENSE.md and CONTRIBUTING.md: to be discussed; proposed after Phase 4 (LICENSE.md attributions are required before any sheet is issued, PLAN 9).

**Round 3 review (organiser, 2026-12-04) and round 4.**
- Airspace labels two thirds of the round 3 size (CAS 9.33 pt, P/R/D 8.67 pt). Aerodrome names stay at 12 pt (not raised in the review).
- CAS label lines run 2.3 mm inside the boundary, so a label lies wholly in its own airspace (the 3500' Solent label by Hurst Castle had straddled the line), and are cut at corners of 40 degrees or more, so each side can carry a label: the 2000' label now sits by Hurst Castle as on the chart.
- Obstacles: mast symbols twice the size, aeronautical purple (the VRPs now the same value as class D). Non-turbine, non-cable obstacles within 500 m become one multiple symbol at the highest (AMSL) member, lit if any member is (`obstacle_groups.combine`; 84 groups, listed in the build report). **The two Rowridge masts, 1080 (621) and 960 (488), are `lighted` NO in the 2026-11-26 obstacle data**, so they are drawn unlit, although the 2023 scan shows 1082 (614) lit. Obstacle height text stays 5 pt.
- VRPs: box position chosen in the aero build (`vrp_place.py`) clear of airspace lines, bands, label strips, other boxes and symbols, preferring water; name and tag centred; a leader line where the box stands 2 mm or more off.
- Coast: black line on the OS land outline (Zoomstack land simplified at 20 m).
- Roads: Zoomstack `Minor` left out chart roads north of Shalfleet. Added from Open Roads: named Restricted Local Access, Local and Local Access roads with 900 m or more connected outside towns (built-up areas of 0.6 km2 or more).
- Villages: built-up areas down to 0.025 km2 with 12 or more buildings, areas under 0.6 km2 widened by 60 m (narrower ribbons were hidden by the road symbol). Village names: Open Names "Village" before hamlets and suburbs (Brighstone now beats Moortown).
- Disused railways from OSM (6.1); pieces within 400 m grouped, groups under 2 km dropped.
- Bay names: wrapped; nearest water spot that is nearer its own bay than any other and not across a headland; airspace label strips used only as a last resort. **Colwell and Thorness Bay are still dropped by the renderer** on the IoW square.
- THE SOLENT: spaced capitals along a line in [reference/waters.yaml](reference/waters.yaml) (our own placement). Other large waters need adding there.
- QGIS differs from the PDF mainly because the map window places labels itself; each `.qgs` now holds the page as the print layout "review sheet", which reproduces the PDF ([docs/QGIS.md](docs/QGIS.md)).

**Round 4 review (organiser, 2026-12-04):** 15 points on QGIS, coastline, landmarks, stations, surface tint, airspace labels and bands, danger-area lines, ATZ/MATZ dots, obstacle figures and aerodromes. It answers two round 4 questions: obstacle figures bigger; aerodrome names 66% of current size. Follow-up answers (organiser, 2026-12-05): the missing airspace was in QGIS and came from opening the wrong installed version (3.32.3; 4.4 is also installed); QGIS formatting still differs distinctly from the PDF. Airspace that reaches the ground (CTR, ATZ) is shaded, a CTA is not. Names go on the inside (shaded) edge only. Government aerodromes without runways stay magenta.

**Round 5 (2026-12-05):**
- Coast: black high water line 0.12 mm (was 0.22); foreshore darker than the sea out to low water, as the 1:250k key shows. Measured along the coast against the chart scan, the chart's blue edge lies a median 84–132 m seaward of Zoomstack high water (Isle of Wight, Portland, Bristol) and 24–72 m seaward of the outer edge of land plus foreshore.
- Lighthouse and windmill symbols (original artwork), no text; stations #db8b4a.
- Tint over surface CAS and ATZs, and MATZ fill, stronger.
- CAS names only along shaded stretches (inside the extremity; lower or equal base at a level change). A region with no shaded edge anywhere is labelled round its boundary. Label lines are directed left to right, and top to bottom within 35 degrees of vertical (`bands.orient`). Shaded stretches are buffered with round caps: with flat caps, gaps in shared edges chopped lines too short to label.
- CAS bands 3.0 and 1.2 mm, darker, alpha 130 (E 105). P/R/D lines 0.6 mm, NOTAM dashes 0.75 mm. ATZ dots 1.44/2.9 mm, MATZ 1.35/2.7 mm.
- Obstacle figures 8 pt, north of the symbol, other positions as fallback; VRP boxes and bay names keep clear of them.
- Aerodrome names 7.9 pt; runways cut at the field outline and white on it; no-runway circle with shaded centre, magenta for government.
- QGIS: symbology reference scale 1:250,000 on every vector layer; symbols and labels scale with the map (checked in 3.44 at 1:125,000; the PDF is unchanged but for edge antialiasing). Not tested in 4.4. docs/QGIS.md updated.

**Round 5 review (organiser, 2026-12-05):** coast reasonable; wanted next: cliffs, foreshore further out near Brook, more combining of obstacle heights, label movement to reduce clutter, missing roads and a power station name at Portishead, smaller landmark symbols and VRP crosshairs, a missing bay name, relief tints and spot heights against the chart (Malvern), R101 and R104 fully hatched, quieter runways. A label inside otherwise unnamed airspace is agreed, at lower priority since full A4 sheets will be printed. The organiser runs QGIS 4.4 on Windows and asks whether the build should too. Documentation of what the code does and how it works is wanted. Listed with notes in [HANDOVER.md](HANDOVER.md) (round 6, not started).

**Documentation (2026-12-05):** [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md) written for the organiser; awaiting review. Spot heights: the organiser suggested lower heights should count for less (similar to the chart is enough); a prominence-based rule is proposed in HANDOVER item 11, not yet agreed or implemented.

**Round 6 (2026-12-05):**
- **Warn, do not stop** (organiser): unfamiliar source data in a new cycle is warned about and handled cautiously (`issues.py`; table in docs/HOW_IT_WORKS.md section 4). Warnings print in red on the sheet and head the report. Whole-source failures still stop. Consequence: a sheet can be produced with an item missing or the wrong shape.
- **General rules, not instances** (organiser): hand-made content that came from review comments is now derived. Coast hand traces gone (7.3). `reference/waters.yaml` gone: waters 8 km or more across are lettered along their OS Open Names extent. Only the London TMA is abbreviated, to LTMA (organiser, confirming round 1; a general TMA rule was tried and rejected). MATZ overrides stay: they transcribe AIP free-text remarks.
- **Act more like a cartographer** (organiser): standing aim. Select by what a pilot can pick out and what fits at 1:250,000, state it as a general rule, and judge it on all squares.
- Obstacles: grouped from the tallest within 1.5 km. P/R areas of 50 km² or less hatched all over (R101, R104). Smaller VRP crosshairs, lighthouse and windmill symbols; runways white with a thin civil or military edge. Relief tints measured from the chart scans (consistent over five squares; the scans are not colour-calibrated).
- Spot heights (trial; organiser: "I like the height prominence approach. We should trial it further"): VectorMap points on summits of 150 ft prominence or more (Terrain 50), at least 2 km apart. Scored on 39 heights read from the six chart squares: VectorMap holds 23 within 7 ft and 800 m; the old "highest within 5 km" rule showed 15 of them among 69 heights, the new rule 18 among 32; 100 ft gave 18 among 43. Heights missing from VectorMap would need Terrain 50 summits (Malvern 804 is exactly that).
- Cliffs: OSM `natural=cliff` within 150 m of the coast, 500 m or more in total, as teeth (moves coastal cliffs from 6.2 into v1).
- Power stations: 100 MW or more, or a site of 0.1 km² where OSM gives no output; black square and "Power Station". The one the chart shows at Portishead has been demolished and is not in OSM as a station.
- Roads: private ("Restricted Local Access") named roads of 900 m or more count inside built-up areas too.
- Burghfield 650 is no longer on a current chart (7.3 check 4 closed).
- **Next milestone after round 6** (organiser): a command that makes a sheet for any point in GB (Phase 4).
- **Build moved to QGIS 4.4.0** (Qt 6.10), the organiser's version. Only change needed: fully qualified Qt enum names. Against 3.44.16 on the same data: aeronautical report identical, 127 tests pass, PDFs still vector with embedded Fira fonts, 0.4–3% of map pixels differ (small label shifts). 4.4 is not a long-term release.
- **Code licence: GPL-3.0-or-later** (organiser, 2026-12-05; [COPYING](COPYING), [LICENSE.md](LICENSE.md)).
- **Round 6 reviewed** (organiser): the sheets look reasonable; refinement could go on indefinitely.
- **Style:** one editable settings file makes sense to the organiser; what it costs is set out in docs/DECISIONS.md, awaiting go-ahead and the choice of which rules go in it.
- **First full sheet:** `bin/airmap sheet --centre LAT,LON --paper a4|a3 [--portrait]` builds the ground map for the sheet and renders it with graticule, marginalia (2.1), both 100 mm check lines, out-of-date and source warnings (`render/sheet.py`). A4 Solent example built (about 3.5 minutes); vector, fonts embedded. Not yet reviewed or printed.
- Open: rock ledges seaward of the foreshore; general label movement (docs/LABELS.md).

**Full sheet review (organiser, 2026-12-05):** the Solent sheet looks good. Wanted: no ATZ marking at airfields such as Southampton and Bournemouth inside controlled airspace (the 2.4 rule misses ATZs covered by a CTR with a CTA stacked above); one merged outline where ATZs overlap (Lee-on-Solent, Fleetlands); more map on the page, with scale and wording compressed. **Single settings file: go ahead**, limiting the losses as set out in docs/DECISIONS.md; the split of rules (appearance in the file, hazard rules in code) is as proposed, not separately confirmed. Plan in HANDOVER.md.

**Round 7 (2026-12-05), built, awaiting review:**
- ATZs: hidden when covered by controlled airspace continuously from the surface to the ATZ top (Southampton and Bournemouth newly hidden; no others changed). Overlapping or touching ATZs share one outline (`atz_union`).
- Coastline (organiser: jagged estuaries west of Exbury and at Newtown drew as thick lines): creeks under 60 m wide filled, 25 m simplification, one corner-rounding pass, foreshore kept out of the filled creeks; islands and rocks kept. One known side effect: three small Essex marsh islands behind creeks under 60 m join the mainland.
- Full sheet: strip 16 mm landscape, 19 mm portrait; the level 100 mm line is also the km and NM scale; the upright check line lies just inside the map's right edge (latitudes are numbered on the left only). Map: A4 285 × 182 mm (was 277 × 166) or 198 × 266 (190 × 241); A3 408 × 269 or 285 × 389. A4 and A3, both orientations, rendered with a warning box.
- Single settings file (5.1). Checked by two full builds before (identical to each other) and one after: all built data layers and all nine sheet rasters at 200 dpi identical. The sections were moved together and checked once, not one at a time.
- New review squares: Southampton and Bournemouth.
- Old generated files moved to `build/archive/` (organiser).

**Round 7 review (organiser, 2026-12-05) and round 8**, built, awaiting review:
- ATZs: round 7 misread the request. Lee-on-Solent and Fleetlands must keep the straight line between them; only the overlapping dots were unwanted. The build now places the dots (`atz_dot`): shared stretches once, one dot at junctions, none overlapping. A change of ATZ dot size or spacing therefore needs `aero-build`.
- Warnings: in red with the notes at the foot of the sheet, no box over the map; the map is shortened to make room, its scale unchanged. Rendered with made-up warnings.
- Narrow-gauge railway: accepted as drawn; recorded in [docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md).
- Sheet edges ([airmap/render/sheet_edges.py](airmap/render/sheet_edges.py)): airspace showing 600 mm2 or more with no run of named edge of 50 mm is named inside, on one line or two, wholly within itself, clear of symbols and place names where there is room, and otherwise printed over them. VRP boxes that crossed the frame are placed again inside it; a VRP whose marker is off the map is dropped. Names keep off the upright check line. Tried on the Solent sheet and one near Farnborough.
- Not changed: graticule figures can still cover a name.

**First printed sheet and round 8 comments (organiser, 2026-12-05).** The Solent sheet printed with the rulers the right size (reported; figures not given), and sits and lines up well over the real chart.
- Airfield circles "at least twice as wide": no-runway aerodrome circle 2.6 to 5.4 mm, disused dashed circle 3.0 to 6.0 mm, names moved clear. Heliport circle (3.4 mm) unchanged. Awaiting review.
- "Some airspace lines are dashed. I'm not sure which/why": no airspace boundary on the Solent sheet is drawn dashed (no NOTAM-activated or unknown area on it). Dashed there are disused aerodrome circles (airspace purple) and dismantled railways (black, some running beside airspace edges). Which line was meant is not yet confirmed.
- Web map questions answered with measurements in [docs/WEB.md](docs/WEB.md). Recommended: XYZ tiles on GitHub Pages; the main work is a seamless national build.

**Round 9 (organiser, 2026-12-05)**, built, awaiting review:
- Class D boundaries dashed, class A solid (`cas_edge` in the aero build: a shared stretch drawn once, in the stricter class; C dashed with D; E left solid).
- Airfield circles 25% smaller: 4.05 mm, disused 4.5 mm. Heliport 3.4 mm unchanged.
- Every aerodrome shown is named, disused too (names may overlap where there is no room). A VRP that is an aerodrome of the same name within 1.5 km has a box reading just "VRP".
- Web map: zoom 12 sufficient for now. Asked for the trade-offs (tiles, raster or vector, single QGIS file, PMTiles, Hetzner CX33 or Cloudflare, data for PDFs, projections): [docs/WEB.md](docs/WEB.md). Its recommendations are not yet decisions. Found: the 1 NM site circle is a fixed paper size and must be drawn on the ground before national tiles.
- Follow-up (same day): raster tiles agreed ("I think I agree"). About 5 GB on the server for PDFs from national layers is acceptable, smaller preferred. Undecided about PMTiles (recommendation given for a Docker container on the CX33). Later, not now: a 1:500,000 chart switched by zoom, and airspace over other maps (probably OS 1:50,000).

**Round 10 (organiser, 2026-12-06)**, built on the Solent sheet, awaiting review:
- Bembridge's circle is the 1 NM glider ring (it is a glider site); Sandown is only a training-aerodrome mark in ENR 5.5, so it had no ring. It now has the minor-aerodrome circle: an aerodrome with an OSM field but no hard runway keeps the circle (before, a field replaced it).
- Roundabouts: the white centre dot removed (`hole_mm` settings gone).
- Fleetlands (CSV type HELI, MILITARY) shows the heliport H in the government colour (`heli` flag on `aerodrome`).
- CTR and MATZ shades deeper: `surface_tint` alpha 58 to 78, `matz_fill` 42 to 60. Bay names 6 to 5.2 pt.
- Services take the colour of the road they are on (within 250 m: motorway, primary, A) and are not shown on other roads (`classify_services`, `airmap/build/compare.py`; classes `services_motorway`, etc.).
- Other runways: OSM runways of 300 m or more at an aerodrome that has runways, not already known, are drawn thin in the aerodrome's colour (`minor` in the `runway` layer, `air.runway.minor_width_mm`). Grass strips at aerodromes with none are still not drawn.
- Glider sites on their own are named ("THE PARK", from "THE PARK GLIDER SITE, KINGSTON DEVERILL, WILTS (W)"); before, only the winch figure was printed.
- Southampton CTR D 2000'-5500': the data had it (SOLENT CTA 2) but it was named only on a far edge. Airspace stacked directly on a CTR is now named inside the CTR (`above_names` in `sheet_edges.py`). Not checked against the earlier chart the organiser has.

**Round 11 (organiser, 2026-12-06)**, built on the Solent sheet, awaiting review:
- Sandown's circle is the ordinary minor-aerodrome circle (no known reason beyond the chart convention). Aerodromes now print the ICAO code between name and elevation when they have one (not disused sites).
- Roundabouts 15% smaller (`ring_mm` 1.53). A roundabout a lesser road joins has a transparent centre (`hole_mm` 0.45, `hole` in the `roundabout` layer; lesser = lower in motorway, A, B, other); the others stay solid. This is our reading of the OS maps, not their rule.
- Dual carriageways have a thin white line down the middle (`ground.road.dual_sliver_mm`); seen only at small size so far.
- Airspace label direction: lines heading 55 to 80 degrees were turned upside down (the Thorness Bay label); now no label is turned more than 10 degrees past the vertical (`STEEP_DEG` 80).
- Checked on a test sheet near Kingston Deverill: THE PARK is named; extra runways show at Yeovilton.

**Round 12 (organiser, 2026-12-06)**, built on the Solent sheet, awaiting review:
- Roundabout holes half the size (`hole_mm` 0.22, transparent), still only where a lesser road joins.
- **Dual carriageways were never drawn**: candidate D takes roads from Zoomstack, which has no carriageway form, and set `dual` false everywhere. `mark_dual` (`candidates.py`) now splits each road at Open Roads "Collapsed Dual Carriageway" links (30 m) and marks those parts; extra width 0.5 mm, white centre line 0.15 mm. On the Solent sheet 1,401 road pieces are dual (M27, M3, A31, A36 ...).
- Aerodrome names such as Beaulieu (disused) are bold and upright at the VRP size, no box; they were italic.
- Sandown and similar: in the data a site with CSV Type AD, status ACTIVE, civil, and no runway in AIXM or hard OSM runway (grass). The minor-aerodrome circle is drawn for all of those, with or without an OSM field outline (15 more with a field than before).

**Round 13 (organiser, 2026-12-06)**, built on the Solent sheet, awaiting review:
- Motorways are dual by nature: no white divider and no extra width; motorway width 0.85 to 0.62 mm, the same as an A road. Other dual carriageways keep the wider line and divider.
- Disused aerodrome names in upper case.
- Sandown's circle recorded in [docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md) to fix later: the organiser will collect similar sites.

**Label placement design (2026-12-06):** [docs/LABELS.md](docs/LABELS.md), proposed, not agreed. One placer per sheet in the build for every label that carries meaning (tiers, candidate positions, a cost map in paper mm, text measured with QGIS's own renderer); QGIS draws them pinned and places only road numbers, river names and contour figures. Spike: QGIS drops 7 of 8 water names on the Bristol square and Thorness Bay on the IoW square; Colwell Bay is dropped by the build's bay placer; character-count estimates are off by 10% or more for some names.

**Web map built for a region (2026-12-05/06).** Organiser: go ahead with the fixes; the CX33 runs Dokploy, with Traefik in front of the containers; a docker-compose file is wanted.
- The 1 NM site circle is ground geometry (`site_ring` in the aero build). The Solent sheet changed by 262 pixels at 150 dpi, all within the area holding sites.
- `airmap tiles` ([airmap/web/](airmap/web/)): builds the ground map of a box, draws zoom 12 at a resolution set by latitude, averages zooms 8 to 11 from it, writes MBTiles, PMTiles and a viewer page carrying the notices. Solent region (-2.2,50.5,-0.7,51.2): ground map about 6 min, tiles under 15 s, 392 tiles, 6.6 MB.
- An area up to 20 zoom-12 rows (about 1.1° of latitude) is drawn in one piece, paper sizes within about 1.5% of true. Tried first with half-degree-or-less bands: labels placed separately in each garbled an airspace name on the join. Larger areas are still cut into bands (and blocks of 48 columns); their joins are unsolved.
- [deploy/](deploy/): Compose file (nginx and `go-pmtiles`) and instructions for Dokploy. The web app ([deploy/web/](deploy/web/), an image built from git) and the map data (`airmap.pmtiles` and `airmap-info.json`, uploaded) are updated separately (organiser, 2026-12-06). PMTiles taken as agreed on the recommendation (not separately said). Tried locally; **not tried on Dokploy**.
- The VRP box missing at zoom 12 in the first samples is present (lower zooms are now averaged from 12).
- Not done: national build with joins; airspace named inside on tiles; water names still placed in the ground build; the safety review before publishing (9, [docs/archive/OPUS_TASK.md](docs/archive/OPUS_TASK.md) task B).

**Safety review, task B (2026-12-06):** run on rounds 6 to 13 with damaged copies of the sources (`build/scratch/review/`). Found, reproduced: a CAS volume with an unreadable base takes over the regions under it and keeps ATZs hidden (LTMA 3 removed the Stansted CTR, CTA 1 and 3); a source whose namespace or axis order changes yields no airspace or no obstacles with no warning; CAS of a class other than A, C, D or E has no edge or band and no warning; sheet warnings are national, in file order, capped at 8 and include features never drawn; an unreadable MATZ row is warned only as a count (silent if a new row is added); a winch marker such as "(WINCH)" loses the cable altitude silently; coast walks flagged "check" are listed only in the report. Not reproduced: CAS names assumed printed where QGIS may drop them. Fix plan: [docs/archive/SAFETY_FIXES.md](docs/archive/SAFETY_FIXES.md).

**Safety fixes (2026-12-06), all nine built. Task B has not yet been run again.** One commit each. The plan is archived: [docs/archive/SAFETY_FIXES.md](docs/archive/SAFETY_FIXES.md).
1. An unreadable limit or a CAS class outside A, C, D, E draws as UNCLASSIFIED (dashed magenta, "? name limits"), outside the banding, the region test and the ATZ test; `within_cas` skips spans with no limits; `bands._priority` stops the build if one arrives. LTMA 3 with a bad unit now leaves the Stansted CTR, CTA 1, 2 and 3 (191 regions: LTMA 3's own are gone, nothing else); Southampton CTR with class G or none leaves the Southampton ATZ shown.
2. `airmap/aero/sanity.py`: extent and count checks (see 5.6). The 2026-11-26 data gives no warnings from them, 194 regions and 26 hidden ATZs, as before. The box had to be 16 W to 8 E and 48 to 63 N, not the planned 12 W to 4 E: the Hebrides CTAs reach 13 W, Ekofisk 4.6 E and two North Sea obstacles 5 E. Count differences warn on every sheet except MATZ and ENR 5.5 sites, whose parsers already warn.
3. Every rule-drawn layer has an ELSE rule in the "unknown" colour; `tests/test_style_rules.py` checks every feature of `build/aero/aero.gpkg` against the real rules. It found that the airspace layer leaves CAS, ATZ and hang-glider features to other layers (now a named rule) and the obstacle layer hides all but the top turbine of a major farm (likewise).
4. `Issue.bbox`; `Issues.add` joins problems of one item and source (the effect of the more serious, or both when equal). `aixm.parse` keeps problems on the `Airspace` and the build reports them only for airspace that reaches a chart (not for runways and drone zones, nor wholly outside GB, nor above the limit). A sheet prints the warnings in its area (padded 10 km) and source-wide ones, says how many others there are, starts "INCOMPLETE SHEET:" when something is not drawn or the wrong shape, and puts what does not fit in 12 lines on page 2 of the PDF. The a_nm.xml test (radius unit changed): 1,241 warnings became 340, 17 on the Solent sheet, all Solent-area items. Tiles and the web viewer filter the same way.
5. MATZ rows are headers only if they have `<th>` or hold column numbers; any other unreadable row is named ("MATZ NOT DRAWN"), also when a new row keeps the count right. ENR 5.5 rows with fields and no name are named.
6. Launch markers: an unknown marker with a launch word is read as a winch if it says winch, and warned; place names in brackets are not. Unknown site kind: drawn as a magenta ring and "?" with its name, warned. HOW_IT_WORKS section 4 updated.
7. A coast walk flagged `check` warns on the sheets reaching it until `reference/coast_checked.yaml` has an entry of about the same length. Today RAASAY and CAPE WRATH (SOUTH EAST) warn (the two warnings in the Solent-independent build).
8. After the edges are built, the sheet draws its map once, reads back the placed labels (`airmap/render/label_check.py`; **since Safety fixes 2 this is `airmap/labels/qgis_check.py`**, which renders the placer's label layers and returns the ids QGIS left unplaced, in the sheet, review squares and tiles), names inside any airspace of 150 mm² or more that got none, draws again, and warns of what is still unnamed. The Solent sheet has no gaps. The Farnborough test sheet had two (CTA 3 and CTA 6); since round 14 they are named turned or beside the zone, and it has none. The sheet is drawn twice to find them (about 10 s each).
9. A nil elevation (`float(None)`) in an obstacle or airspace record is flagged, not fatal.

**Round 14, organiser's answers after the first look at the placed labels (2026-12-06). Built, not reviewed; the Farnborough test sheet and the Solent sheet were redrawn.**
- Graticule every 30' (`sheet.graticule.interval_minutes`), whole degrees printed as `2°W`, others `1°30'W`, as the CAA and OS charts. The placer's figure boxes use the same format.
- Disused aerodrome names are the size of in-use ones (7.9 pt; Beaulieu was 6 pt).
- A dual carriageway is the width of a single one and carries only the thin white centre line (`ground.road.dual_extra_mm` is gone).
- Airspace names in thin strips (Farnborough CTA 2, 3 and 8, which are on the CAA chart): when no flat one- or two-line name fits, the name is tried turned, at 5 degree steps, inside the strip (`kinds.turned`; the label carries its angle and pin point). If no position inside is free (it would overlap another name, such as Odiham's), the name goes **beside the zone with a leader line ending in an arrowhead pointing into it** (`kinds.outside`; organiser: the CAA and OS chart's way; leaders with arrows are fine for these cases). The name stands at least 2.5 mm off the zone, nearest free place first, two lines preferred to one; the arrow (0.35 mm line, 3 mm head, `labels.arrow_*`) ends 2 mm inside the zone. Last of all, class and limits alone. Farnborough test sheet: every region is named, none unnamed, no tier 1 overlap. A placed airspace name that overlaps another label is now a sheet warning (it was silent).
- Where space is tight the place word is dropped, as the CAA chart does (organiser): the order of preference is the full name inside, the type alone inside (`kinds.short_name`: last word of the name; `LTMA` has none), then beside the zone with an arrow (full name, or the type alone if that stands nearer), then limits alone. The penalties are 0, 1000 and 2000 so that the order holds whatever the cost map says. Names along a boundary are shortened the same way (organiser): the type alone is the position where the full name does not fit the stretch, and is held back (`Label.extra`) and added by `run._shorten` only for a label with no free place for the full name, so labels that placed before are not disturbed.
- One name per airspace: only the longest side of an airspace's outline always carries a name; another side (the Farnborough CTR's north and south edges) repeats it only if it is itself `air.cas.label_every_mm` (160 mm) long, and a side carries one name per that length. Long boundaries still repeat.

**Safety review, task B second run (2026-12-07), on the tag `task-b-2`:** serious findings remain; nothing fixed. [docs/TASK_B_RUN2_FINDINGS.md](docs/TASK_B_RUN2_FINDINGS.md). Reproduced, no warning: arc angles written 0 to 360 reshape 35 airspaces and hide 3 more ATZs (invalid rings are repaired silently); the placer labels every wind-farm turbine (Whitelee: 692 figures, 522 sheet warnings); QGIS dropped a placed airspace name on the Solent sheet (`CTA E 4500'-5500'`) and nothing checks curved names; an airspace with base and top swapped is not drawn; obstacle heights in metres, swapped or with a changed lighting flag pass. Also: page 2 holds about 64 warnings; the sheet's AIRAC date comes from the manifest, not the aero build; the placer's warnings never reach the web viewer; an unknown site with a winch prints no cable altitude; VRPs have no position check. Some claims above (round 1 turbine labels, fix 8 read-back) are no longer true. Fix plan: [docs/SAFETY_FIXES_2.md](docs/SAFETY_FIXES_2.md) (not started); then a third, shorter run.

**Safety fixes 2 (2026-12-07), all 13 built** from [docs/archive/SAFETY_FIXES_2.md](docs/archive/SAFETY_FIXES_2.md) (fixes 1 to 9 one commit each; 10 to 13 in one commit because they share sheet.py, sheet_edges.py and tiles.py). 296 tests pass. Task B has not yet been run on them ([docs/TASK_B_RUN3.md](docs/TASK_B_RUN3.md)). The undamaged 2026-11-26 data still gives 2 warnings (RAASAY, CAPE WRATH), 194 CAS regions and 26 hidden ATZs.
1. Only the highest turbine of a wind farm carries figures: Whitelee on A4, obstacle labels 692 to 41, tier 1 sheet problems 522 to 0 (before fix 8; 2 after it, both placed over a symbol).
2. A changed shape warns (`airmap/aero/shapes.py`, `reference/airspace_areas.json`, 619 areas recorded): a repair that loses 0.05 km² or more; an area over 2% and 0.5 km² from the checked cycle (the old bounds join the place), or bounds that moved over 250 m; an airspace whose uuid is not in the file is matched by type, name, base and designator (one line "matched by name", no alarm), else warned "not in the cycle checked" (SHAPE AND LIMITS MAY BE WRONG); a recorded airspace no longer drawn is warned (MAY BE MISSING) (Safety fixes 3, fixes 10 and 11); it does not see a change inside the bounds that keeps the area within 2%; the number of arcs over 180° (33 on 2026-11-26; warn-only, `sanity.WARN_ONLY`). `a_arcnorm.xml`: 38 warnings (35 changed airspaces, the repairs, the arc count 41 against 33).
3. Implausible limits (`select.limits_problem`) draw as unclassified and warn: `a_limswap.xml` LONDON TMA 1 is now drawn, `a_ftfl.xml` BRISTOL CTR is warned and no longer hides BRISTOL ATZ.
4. Obstacle values: a missing unit is "not drawn"; a lighting flag other than YES or NO draws lit and warns; a height over elevation warns; the build stops for heights in metres, a median height outside 300 to 600 ft or columns exchanged (`sanity.values`); an odd lit share warns. `o_metres.xml` and `o_elevagl.xml`: BUILD STOPPED; `o_lit.xml`: built, 1787 warnings (one per obstacle whose flag was changed); those obstacles drawn lit, the `NO` ones unlit.
5. An unknown site kind prints its cable altitude; "HANG GLIDER SITE" is a hang-glider site (`s_hang.html`: Limerstone Down `hang_glider` with "/2.6", no warning); a name matching two kinds warns.
6. VRP and MATZ positions have the extent check: `v_swap.csv` BUILD STOPPED with the VRP message.
7. Warnings reach the page: as many pages as needed (`clip.py`: 150 of 150 on 4 pages, was 64); review squares cut to their box and continue on extra pages. One rule, `issues.incomplete`; NOT PRINTED, MAY BE MISSING and the interior ring now say so.
8. A tier 1 label placed by relaxing a hard limit warns (Whitelee: 2 relaxed placements, 2 warnings).
9. The room for warnings only grows (`sheet.settle`) and `layout_page` is given it: Solent `map_mm` 285 x 171.74 equals the map item in the saved .qgs.
10. Cause of the dropped `CTA E 4500'-5500'` on the Solent sheet: a 120° kink 0.28 mm from the start of the stretch, missed by `_bend_ok`'s 1.5 mm sampling, which QGIS cannot set curved text along; `_bend_ok` now checks every vertex. `labels/qgis_check.py` renders the placer's layers with `CollectUnplacedLabels` and a tier 1 label QGIS left unplaced is a sheet warning (sheet, review squares, tiles). `check_pdf` checks `label_line`, every line of each text, folds ligatures and matches the nearest span. Solent: no dropped label line (181 placed), 206 labels 0 outside their box; Farnborough test sheet: 0 dropped, 246 labels 0 outside.
11. The sheet's dates are the aero build's: `report.json` `sources` records the file read; `sheet.render` and `tiles.make` stop if the manifest is of another cycle or file than the build.
12. The viewer carries the placer's problems (`tiles.draw` returns them; `notices` has `incomplete` and `others`; status line "INCOMPLETE MAP:"; the notices open when there is a warning; the bare XYZ address is no longer shown).
13. `coast_checked.yaml` entries record `chord_m`; `Issues` counts items merged; a missing terrain or landmarks file is a sheet problem; a test for a region found on the fifth pass; an ELSE labelling rule for a style key with no rule.
Every damaged copy of both runs was run again through `build/scratch/review2/fullbuild.py` (`rerun_all.sh`, `rerun.txt`): the first run's `a1`..`a5`, `a_nm`, `o_nil`, `s1`..`s3` and the five `c` copies give what PLAN 7.5 "Safety fixes" recorded; `a_ns`, `o_ns` and `o_swap` stop. Not done: `sheetwarn.py`-style check that a sheet from the arcnorm build starts "INCOMPLETE SHEET:" (covered by a unit test); `unk.py` on a build from `s3.html` (covered by a unit test).

**Safety review, task B third run (2026-12-07), on the tag `task-b-3`:** serious findings remain; nothing fixed. [docs/TASK_B_RUN3_FINDINGS.md](docs/TASK_B_RUN3_FINDINGS.md). Run 2's findings 2, 3, 6, 7, 8, 10, 11, 14 and 15 are closed; 1, 4, 5, 9, 12 and 13 partly. Reproduced, no warning: a MATZ or VRP longitude sign read wrongly (Odiham MATZ drawn near Maidstone); obstacles in metres in under 1% of the file; a winch on a microlight or parachute site, and hang-glider sites under other wordings, lose their cable altitude; an airspace moved without changing its area, or with a new uuid, is not shape-checked. On the current Solent sheet, Limerstone Down's ring shows at the bottom edge without its symbol or "550 /2.6" (the map is shorter for a new warning, and the site's centre is off it). Also: a base FL written in feet; "printed over a symbol" is not incomplete; the web tiles draw the red "label dropped" layer; a danger area with no top stops every sheet near it. The undamaged data still gives 2 warnings, 194 regions, 26 hidden ATZs; 296 tests pass. Fix plan: [docs/archive/SAFETY_FIXES_3.md](docs/archive/SAFETY_FIXES_3.md) (23 fixes, one commit each; built 2026-12-08).

**Safety fixes 3 (2026-12-08; [docs/archive/SAFETY_FIXES_3.md](docs/archive/SAFETY_FIXES_3.md)), 23 fixes, one commit each ("Safety fixes 3, fix N").** Undamaged 2026-11-26 data after each: 2 warnings (RAASAY, CAPE WRATH), 194 CAS regions, 26 hidden ATZs; 367 tests pass. Where the build differed from the plan: (4) VRPs are looked up against the aerodromes before the GB filter, because the Channel Islands VRPs (EGJB, EGJJ) lie outside the Channel Islands box and are drawn; (6) the site ring's radius is 7.4 mm (not 3.7); (11) the record's key is type, name, base and designator (type and name repeat for 25 danger areas); (13) where a limits problem and a changed limit join, the more serious effect (LIMITS MAY BE WRONG) is shown and the problem text keeps the other; (14) `WIND_LINK_SEA_M` = 2000 m, measured (Walney: 72 figures and 36 placer warnings to 8 and 0); (20) a source whose every item is outside the box still stops. Results of every damaged copy through `fullbuild.py` (warnings, regions, hidden ATZs): `a_atzmove` 4, 194, 26 (both ATZs named); `a_ctrshift` 3, 193 (SOUTHAMPTON CTR); `a_arcpair_newuuid` 5 and `a_arcnorm_newuuid` 40 (airspace named by name match); `a_allnewuuid` 3 (one "matched by name" line); `a_base55` 3 (PORTSMOUTH CTA 6, both texts); `b_nolimits` 4 (BOSCOMBE DOWN and SOLENT CTA 1); `m_flip1` and `m_20w` 3 (Odiham; Barkston Heath NOT DRAWN); `v_flip1`, `v_flip_in` 3, `v_flipall` 366 (each moved VRP); `o_metres200` 51 (49 of the 50 named: one is over 328 ft in metres; 5 such obstacles on 2026-11-26); `o_metres20`, `o_metres2`, `o_elevagl`, `o_metres`, `v_swap` stopped; `o_lityes`, `o_littrue` 5 (10,018 items in 2 lines, `warnings_items` keeps all); `o_lit` 3; `s_wordings` 2 (Limerstone Down, Devils Dyke, Lasham keep their cable altitudes); `s_microwinch` 4. Runs 1 and 2's copies give what they gave before, with a1 to a5, `a_arcnorm`, `a_ftfl` and `o_nil` warning slightly more. Solent sheet: Limerstone Down's "550 /2.6" is cut by the frame and now warned (NOT PRINTED), so the sheet starts INCOMPLETE SHEET; Farnborough sheet: five warnings, three of them labels over a symbol, named. Tiles redrawn: no red "label dropped" text.

**Safety fixes 4 (2026-12-08/09; [docs/archive/SAFETY_FIXES_4.md](docs/archive/SAFETY_FIXES_4.md)), fixes 1, 2, 4, 6 to 12, one commit each ("Safety fixes 4, fix N"); 393 tests pass.** **Decision (organiser, 2026-12-08): no snapshot checks of the published data.** The AIP is regulated and assumed right; the build checks that we read it correctly and that two sources agree, not that a cycle equals the last. So fixes 3 (tall obstacles against a record) and 5 (a VRP not in the record) were **dropped**, and fix 4 became a plain cross-source limit. Accepted, and written in HOW_IT_WORKS 4 and KNOWN_ISSUES: an obstacle of 1,077 ft or more written in metres passes (`o_tallm`: 2 warnings, the RAASAY and CAPE WRATH ones); a MATZ centre under 2 km out, and a VRP under 60 km out that is not in `vrp_positions.json`, pass. Built: (2) each separate part of a region cut by the frame needs its own name or a warning ("one of its n parts on this sheet has no name"); Farnborough sheet now prints the south-east LTMA "2500'+"; `parts7.py` over both sheets and all eight squares: no part without a name or warning; (4) `MATZ_CENTRE_KM` 2, measured on 2026-11-26 (25 of 27 MATZs within 250 m of their aerodrome; Middle Wallop 947 m, Leuchars 1,480 m); (6) `airspace_areas.json` and `vrp_positions.json` must exist and be in the current form or the build stops; (7) a sheet merges more than 20 like warnings that concern it into one line naming 10 ("24 obstacles items: UK…, and 14 more"), header and viewer count items (`notices` returns `items`); (8) effects saying a height, limit, cable altitude, kind or class may be wrong now carry an alarm word; (9) a label over symbols names up to five, then "and k more symbols"; "anywhere" inside the frame no longer says "cut by the frame" (`Candidate.off`); (10) done by fix 8's wording (both effects are alarms, so both show); (11) `flag(..., key=)`: one VRP or MATZ is one item; (12) a cut figure is named by its site or aerodrome name or obstacle remark ("LIMERSTONE DOWN HANGGLIDER SITE, ISLE OF WIGHT: '550 /2.6' cut by the frame"). Undamaged data after each: 2 warnings, 194 regions, 26 hidden ATZs. All 70 damaged copies re-run (`build/scratch/review4/rerun7.sh`, `res7/SUMMARY.txt`): runs 1 to 3 as in "Safety fixes 3" (`a_atzmove` 4, `a_ctrshift` 3, `a_arcpair_newuuid` 5, `a_arcnorm_newuuid` 40, `b_nolimits` 4, `v_flipall` 366, `o_metres200` 51, `o_lityes` 5, `m_flip1` and `m_20w` 3); run 4's: `m_move4` 3 (Odiham now named), `a_lim` 4, `a_remove` 5, `a_rename` 4, `a_dup` 6, `a_newtop` 4, `a_shift240` 2 (240 m is under the 250 m limit), `o_sum25` 4, `o_tallm` 2 and `v_newflip` 2 (accepted), `v_ci` 5, `s_unk` 5, `s_unkno` 4, `s_hgw` 2; no record, no areas record and the old-form record stop. `v_flip1`, `v_flip_in` and `m_20w` no longer show "(2 items)". Sheets, the eight squares and the Solent tiles redrawn on 2026-12-09.

**6.1 status** (round 1; each item stays open until the organiser accepts it): base-map items (coast, water, woodland, urban, roads, rail, relief, names, power lines, landmarks, VRPs) were accepted in Phase 1 and are now judged with airspace on top; offshore placement of water names and town label positions (7.2) are still open. Aeronautical items all have a first style. The graticule exists from Phase 0 and is placed by the Phase 4 sheet layout.

**Task B run 5 (2026-12-09, tag `task-b-5`): nothing serious remains** ([docs/TASK_B_RUN5_FINDINGS.md](docs/TASK_B_RUN5_FINDINGS.md)). Its findings 1 and 2, recommended before announcing, are fixed: a warning that joins two problems of one item keeps every effect that carries an alarm word (a MATZ with a bad stub and a moved centre says both, as one item: all MATZ flags are keyed by name); an empty record file stops the build. Both of the reviewer's copies (`m_two`, `vrp_empty`) were rebuilt and behave so. Findings 3 and 4 (minor) are left.

## 8. Acceptance criteria (proposed)

| Area | Criterion |
|---|---|
| Print scale | Check lines on both axes measure 100 mm within 0.5% (0.5 mm), printed at actual size |
| North | Meridian through the sheet centre is vertical (true north up); maximum convergence stated in the margin |
| Position | VRPs and obstacles within 0.3 mm of true position, verified digitally from the PDF (not with a ruler) |
| Distance | Ruler distance between two surveyed points across a sheet agrees with true distance within 1 mm |
| Vector output | No raster images in the PDF; all fonts embedded |
| Airspace | Every airspace passing 2.4 is drawn; no drone zone is drawn; coast-following boundaries follow the coast; sampled limits match the AIP |
| Hazard counts | MATZ, glider, microlight, parachute and hang-glider counts match their AIP sources |
| Currency | Sheet shows AIRAC date and data versions; building with expired data warns on the sheet |
| Legibility | Organiser judges A4 prints readable in cockpit conditions |
| Reproducibility | One command rebuilds from a manifest on a clean machine, without `one-off-data/` |

## 9. Licensing and distribution

Position: sheets are **issued free for temporary use, with no sales**. "Good enough" compliance is accepted; the aim is to improve on photocopying the official chart. The working rules are:

- Include OS (OGL v3) attribution, "© OpenStreetMap contributors" (ODbL; a printed sheet is a Produced Work, so attribution is required but share-alike applies only to any derived database we publish), a NATS source note and the "not for navigation" disclaimer on every sheet and in `LICENSE.md`.
- Do not commit or re-host raw NATS files. NATS terms (<https://nats-uk.ead-it.com/cms-nats/opencms/en/agb/>) bar selling or redistributing its products in original form, allow materially transformed or value-added use, and place responsibility for accuracy on the publisher. The dataset specification adds "for aviation use only" and "not for resale".
- If `chart.gpkg` or tiles containing OSM-derived data are ever published, they fall under ODbL share-alike for that part.
- Use the CAA chart and legend for visual reference only: no tracing, reused pixels or artwork, logos or title block, and no committed copies.
- Revisit this section before any sale or wider publication.

## 10. Open items (none block Phase 0)

| Item | Needed by | Default until answered |
|---|---|---|
| Wind-farm grouping and minor/major split | Phase 3 output review | Best-effort clustering (6.1) |
| Glider site primary/additional activity (legend a/b/c) | Phases 2–3 review of rendered sites | `(AD)` in the ENR 5.5 name = additional activity at an aerodrome |
| Curated aerodrome list | Later | Aerosite database + AIP |
| Sample competition task file | Task overlay | None needed for v1 |

## 11. Review and build approach

Use one session per phase. Start each by reading this plan, and record decisions and status here before ending.

### 11.1 Review

Done 2026-12-03 ([PLAN_REVIEW.md](PLAN_REVIEW.md)); findings incorporated. Decisions taken by the organiser: OpenStreetMap accepted for landmarks and runway patterns; danger-area prefixes deferred; 1:200,000 deferred to a future phase; cranes not shown; sets of joined sheets dropped (a task fits on one sheet); wind-farm grouping, mixed-class airspace and glider-site symbols to be settled by reviewing output.

### 11.2 Model per phase

| Work | Model | Why |
|---|---|---|
| Phase 0: QGIS and projection trial | Opus | The architecture depends on it |
| Phase 1: download scripts and base-map comparison | Sonnet; Opus for the generalisation recipes if they stall | The organiser judges the result |
| Phase 2: AIXM, ENR 2.2 and ENR 5.5 parsers, airspace rules | Opus | Errors can look plausible on a chart and mislead pilots |
| Second review of airspace code after Phase 2 (done 2026-12-04, 7.4) | Opus, fresh session | Safety-relevant |
| Phase 3: styling | Sonnet; Opus if label placement or generalisation stalls | Many small iterations |
| Phase 4: marginalia, command line | Sonnet | Routine |

Using Opus throughout is also acceptable. Whatever the model, a person measures a printed sheet and compares airspace limits against the AIP.

## 12. Handover notes

### 12.1 Working agreements

- Agree the plan before starting development.
- Download source data as necessary, provided there is disk space (check free space first; ask if a download would leave the disk short). Use a cached copy where one exists.
- Scripts fetch from the original source. `one-off-data/` is optional expediency.
- Act like a cartographer, and fix review points as general rules, not single instances (organiser, 2026-12-05).
- Commit as work progresses (organiser, 2026-12-04): commit each coherent step without waiting to be asked; never stage `.env`, `one-off-data/` or data files.

### 12.2 State of the repository (2026-12-04)

- Since round 7: `settings.yaml` at the root; old outputs in `build/archive/` (ignored by git, with its own README).
- Files: `PLAN.md`, `PLAN_REVIEW.md`, `PROBLEM_DEFN.md` (original statement), `PROBLEM_DEFN.md.bak`, `.env`, `one-off-data/`, `.gitignore`, `docker/`, `fonts/`, `spike/phase0/`, `airmap/` (package), `bin/airmap`, `tests/`, `reference/squares.yaml`. Ignored: `.env`, `one-off-data/`, `data/` (download cache; holds Terrain 50 `data/cache/os/terr50_gagg_gb.zip`), `build/` (outputs), `*.bak`.
- Phase 0 committed (`11a0447`); Phase 1 committed and closed (`fa8c883`); Phase 2 work committed step by step (`5f85bb3` to `2adc806`; 7.3); second review fixes `ca2144d` (7.4); Phase 3 round 1 `91492fe`, `71e37d5` (7.5). Outputs: `build/compare/` (base map), `build/aero/` (aero.gpkg, report, Phase 2 review PDFs), `build/chart/` (Phase 3 review PDFs).
- `one-off-data/` holds the Zoomstack zip and GeoPackage, `52803.tif` and `CCF03122026.pdf`.
- An earlier implementation is in `~/dev/airmap` (`HANDOVER_PROBLEM.md`, `HANDOVER_SOLUTION.md`). Its `data/raw/nats/` holds the 2026-11-26 AIXM, obstacle (2026-10-29), VRP and UAS files, usable as a cache.
- Files downloaded while researching (legend, aerosite CSV, ENR HTML) were kept in temporary storage only; fetch them again.

### 12.3 How far claims have been checked

| Checked directly | **Not yet tested or confirmed** |
|---|---|
| NATS download links; AIXM airspace types, geometry, limits, `minimumLimit`, activities (5.6) | ~~QGIS headless vector PDF, custom projection, tiles from one project~~ checked in Phase 0 (7.1) |
| Legend, read in full; FL55 rule, "+" rule, prefix meanings | Printed check lines and 6 mm margin on the test printer (7.1) |
| Obstacle types, `lighted`, grouping, cable remarks | OSM tag completeness for landmarks and runways; extract size |
| Aerosite CSV columns, sheet flags, empty activity columns | ENR 1.1 (byelaw areas, T/U lists) |
| ENR 2.2 MATZ table (27 zones, non-standard cases) | Terrain 50 vector product spot heights; VectorMap District contents |
| ENR 5.5 glider (81), microlight (76) and other site counts and fields | Wind-farm grouping (review output) |
| Coast-following danger-area boundaries stored as chords; fixed for 4 of 6 (7.3) | Hang-glider sites all being winch sites (check against chart) |
| Zoomstack layer list (`airports` points, `sites` Air Transport polygons) | Glider primary/additional activity rule |
| Projection maths (convergence, scale error); OSTN15 impact | Mapwarper squares beyond the three listed |
| T/U (aerotow/winch) from ENR 5.5 name suffixes; ENR 1.1 not needed for them (7.3) | Organiser chart checks listed in 7.3 |
| "See above" activation (ENR 5.1) = H24 remark, solid (7.3) | |
| OCNL normal ceilings in P/R/D remarks match chart labels (D014, D126, D128) | Inferred cable spans (7.3) |
| Limerstone Down; Needles VRP; chart control-point fit residuals | |
| Second airspace review (7.4): GB filter, all NOTAM wordings, OCNL limits, coast walks plotted, arcs, segment joins, MATZ remarks | |

### 12.4 Corrections already made (do not reintroduce)

- Obstacle threshold on the chart is 328 ft, not 300 ft. The NATS VFR obstacle `.xls` is not needed for v1.
- Airspace ceiling is the AIP/legend rule in 2.4, not "5,500 ft"; `minimumLimit` decides the FL55 exception.
- ATZs come from the AIP dataset, not the drone restriction zones; `R`/`RPZ` and `R`/`FRZ` are never drawn.
- The 2025 legend has no topographic key.
- "300 ft" obstacle wording comes from older legend editions.
- Zoomstack does include single/multi-track rail and power lines.
- Glider and microlight sites come from ENR 5.5, not the AIXM or the aerosite CSV.
- MATZ dimensions come from the ENR 2.2 table, not assumed standard values.
- `†` is SUACS and `§` is SUAAIS (not DACS/DAAIS).
- In ENR 5.5 names, `(T)` means aerotow, not a training aerodrome.
- Cranes are not shown.
