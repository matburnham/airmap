# Problem Statement & Requirements

**Project:** Open VFR Aeronautical Chart & Print System (`airmap`)  
**Prepared:** 2026-12-03  
**Purpose:** Concise summary of the real-world problem, domain constraints, and clarified requirements to inform a clean specification before restarting implementation.

---

## 1. Core Problem

Microlight competition pilots fly pre-plotted tracks at low level and rely on **1:250,000 NATS/CAA VFR charts** for:
- Accurate track-keeping and timing against ground visual features.
- Photo-spotting (identifying distinct man-made and topographic landmarks along the track) and marking their location for later scoring.
- Precision landings and airfield approach/circuit awareness.

Historically, organisers photocopy sections of official paper CAA charts onto A4 sheets for cockpit use. Even when each pilot owns an original chart, photocopying is legally awkward (copyrighted NATS/CAA cartography) and operationally inflexible (fixed sheets, cannot customize scale/orientation, awkward to integrate with digital task planning).

**Goal:** Build a reproducible, legally clean pipeline using **open/official datasets** to generate charts visually comparable to UK CAA 1:250,000 VFR charts—primarily for **scale-accurate A4 paper printing**, and secondarily for **interactive web viewing/planning** (`maplibre-gl`).

---

## 2. Functional & Operational Requirements

### A. Primary Deliverable: Scale-Exact Printable Charts
- **Paper Sizes & Orientation:** A4 Portrait or Landscape (to fit the competition task), with A3 optionally useful. Strip maps are **not** needed.
- **Scales:**
  - **1:250,000** (UK standard: `1 cm = 2.5 km`, `4 mm = 1 km`).
  - **1:200,000** (optional output for European competitions: `1 cm = 2.0 km`, `5 mm = 1 km`).
- **Projection & Metric Accuracy:**
  - UK print output must use **Transverse Mercator / OSGB36 (`EPSG:27700`)** (or equivalent conformal/metric projection matching CAA 1:250k charts) so physical cockpit rulers measure true ground distance with minimal distortion.
  - Web slippy maps require **Web Mercator (`EPSG:3857`)**, so printing directly from browser tiles is unsuitable for accurate scale work; print generation must be driven from projected vector data rather than browser screenshots.
- **Usability for Non-GIS Pilots:**
  - QGIS works well for power users/cartographers, but competition pilots without GIS training cannot be expected to use QGIS. A simple web UI (pan/zoom, place A4 Portrait/Landscape frame, export PDF) or automated CLI/API is needed for end users.

### B. Secondary Deliverable: Web Slippy Map (`maplibre-gl`)
- We don't really need to build the maplibre-gl chain here, but something simple for protoyping may be useful.
- Interactive online reference map (prototype standalone viewer first, potentially integrated later into an existing airfield maps website).
- Should render the same chart aesthetic/data consistently across web (`EPSG:3857` vector tiles) and print (`EPSG:27700` PDF/QGIS).
- Low-cost static/lightweight hosting preferred (vector tiles such as PMTiles avoid heavy raster storage and tile-server infrastructure).

Expected outputs may be:
- GeoTIFF or similar georeferenced single image file
- Raster/vector tiles server ready for reference from a slippy map 
- Raster/vector tiles server ready for reference from QGIS
- PDF file to scale

### C. Geographic Scope & Versioning
- **Nationwide UK pipeline:** Process all UK data rather than hardcoding England South (England South / Isle of Wight / Salisbury are only the initial visual comparison targets).
- **Reproducible & Versioned:** Data downloads and builds must be scripted so charts update cleanly on each 28-day AIRAC cycle, with generated outputs stamped with source versions / AIRAC dates.
- **Licensing:** Must respect and document licenses for all underlying open/official data (Ordnance Survey OGL v3.0 attribution, NATS/CAA notices, plus an aviation disclaimer) in `LICENSE.md` and chart marginalia.

---

## 3. Cartographic & Data Requirements

### Reference Visual Standard
- **Target look:** UK CAA 1:250,000 VFR chart (I can provide references `QUARTERLEGENDA4_2025.pdf` and Mapwarper sheet `52803` but these are large images so shouldn't be ingested directly by the LLM).
- **Core visual philosophy of a CAA VFR chart:**
  - High-contrast, uncluttered **pilotage landmarks** readable at a glance in a vibrating open/light cockpit.
  - Clean off-white/cream land background, subdued flat urban footprints (no street clutter), simplified greenery, and simplified relief (not dense 1:50k-style contours).
  - Bold, thick primary road hierarchy (Motorways, primary A-roads, selected B-roads) and unmistakable railways.
  - Clear airspace depiction up to **5,000 ft / FL55**, uncluttered altitude labels, danger/restricted areas, obstacles, and airfields/ATZs.

### Required Data Layers (Official Sources Preferred)
1. **Topographic Base (OS OpenData):**
   - Coastlines, land/sea separation, major rivers/lakes, woodland, urban areas, relief (spot heights / hypsometric tints / coarse contours), railways, major roads.
   - *Open question from Phase 1:* Whether **OS Open Zoomstack** alone is the right base dataset or whether combining smaller-scale OS OpenData products (e.g., **OS Strategi** / **OS Meridian 2** / **OS Open Roads** / **OS Terrain 50** / **OS VectorMap District**) produces cleaner 1:250k generalization with less noise.
2. **Airspace (up to 5,000 ft / FL55):**
   - Official NATS eAIP data (CTRs, CTAs, TMAs, ATZs, MATZs, Danger, Restricted, Prohibited, RMZ/TMZ) filtered by lower limit $\le 5,500\text{ ft}$ / FL55.
3. **Airfields & ATZs:**
   - **Not** every OSM strip — only CAA-chart-grade airfields (initially NATS AIP aerodromes; later a curated UK airfield list from the user's other project).
   - Must distinguish airfields **with** an ATZ from those **without** (verified against the official airspace/UAS FRZ dataset, plus MATZs/unlicensed strips if in the curated list).
4. **Obstacles & VRPs:**
   - Official NATS Area 1 obstacles ($\ge 100\text{ m}$ / $328\text{ ft}$ AGL; and/or CAA VFR obstacle list if available for $300\text{ ft}$+ structures), showing elevation AMSL and height AGL.
   - Official NATS VFR Visual Reference Points (VRPs).

---

## 4. Specification Gaps to Clarify Before Restarting

Before writing the new implementation, these points caused friction or ambiguity in the first pass and should be pinned down upfront:

1. **Topographic Base Datasets:**
   - OS Open Zoomstack is designed for multi-zoom web maps (down to 1:10k street detail) and lacks true cartographic generalization (e.g. dissolved urban blobs, road classification matching CAA Motorway/Dual-Carriageway/Single-Carriageway/Secondary, simplified rivers, hypsometric relief tints + spot heights in feet).
   - Should we evaluate **OS Open Map - Local / VectorMap District / OS Terrain 50 / Natural Earth / OS Strategi (archived)** or build an explicit preprocessing/generalization pipeline (merging, simplifying, deriving spot heights & elevation tints in feet)?
2. **Authoritative Airspace Format (AIXM 5.1 XML vs. KML):**
   - The NATS KML (`eaip3d-*.kml`) has flattened HTML description tables and missing/nested attributes (e.g., ATZ/MATZ distinctions, frequencies, activity hours, multiple vertical slices). The **AIXM 5.1 XML** (`EG_AIP_DS_*_XML.zip`) is the true structured source—deciding up front to parse AIXM XML avoids fragile regexes on KML HTML.
3. **Exact Legend Feature List (`QUARTERLEGENDA4_2025.pdf`):**
   - We should systematically inventory *every* symbol on the CAA 1:250k key (relief hypsometric layer tints in ft, spot heights in ft, dual vs. single carriageway vs. secondary roads, rail single vs. multi-track, disused airfields, gliding/microlight/parachuting symbols, Danger Area activity/ceiling format, airspace boundary ticks/hatches, etc.) before writing any renderer.
4. **Single Canonical Render Pipeline vs. Dual Engines:**
   - Having separate rendering logic in `matplotlib` (PDF) and custom `.qgs` XML (QGIS) plus an unbuilt MapLibre style creates drift. Decide whether the core stack is:
     - **Option A:** PostGIS/GeoPackage $\rightarrow$ **Mapnik / QGIS Server / PyQGIS** (same style for tiles + print PDF) or
     - **Option B:** PostGIS/GeoPackage $\rightarrow$ **Vector Tiles (PMTiles) + MapLibre GL style JSON** (web) + **MapLibre Native / QGIS** (print).
5. **Reference Baselines for Visual Verification:**
   - Note that Mapwarper unwarped WMS (`STATUS=unwarped`) uses scan-pixel coordinates (useful for visual color/symbol inspection, not geographic coordinates), whereas `52803.tif` is warped into `EPSG:4326` (causing the ~62.7% vertical squash at $51^\circ\text{N}$). Any future automated comparison should reproject the reference TIFF to `EPSG:27700` first so ground features align 1:1.
