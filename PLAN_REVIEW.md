# Review of PLAN.md (2026-12-03)

Engineer's review before Phase 0. **All findings were incorporated into PLAN.md on 2026-12-03.** The organiser decided: OpenStreetMap accepted (item 4); danger-area prefixes deferred (item 6). This file is kept as the evidence record.

**Evidence used:** AIXM AIP dataset 2026-11-26 and obstacles 2026-10-29 (copies in `~/dev/airmap/data/raw/nats/`); legend `QUARTERLEGENDA4_2025.pdf`; aerosite CSV (29 Oct 2026); AIP HTML ENR 2.1, 2.2, 5.1 and 5.5 for 2026-11-26; cached Zoomstack GeoPackage. QGIS was **not** run: there is no QGIS image on the host, and getting one is a download of several GB.

## Problems, most consequential first

### 1. Glider and microlight sites have no source in the plan, and the aerosite CSV cannot supply symbols
- The AIXM has **no glider or microlight sites**. Its only "GLIDER SITE" matches are the 12 hang-glider sites.
- ENR 5.5 (HTML only) lists **81 glider sites**, with `(W)` winch / `(T)` aerotow flags, upper limits AGL (often 3000 ft) and site elevation. It also lists **76 microlight sites**.
- In the aerosite CSV the activity columns are almost empty across 671 sites: microlight 4, training 13, unusual 3, gliding with winch 6, parachuting 8. The vertical-limits column is empty and only 5 rows have runway dimensions. The claim in 6.4 that its activity columns "can drive symbol choice" does not hold.
- Winch cables up to about 3600 ft AMSL are the hazard that matters most for low-level microlights, so a chart without them is unsafe.
- **Fix:** add an ENR 5.5 scraper to Phase 2; it is the source for G, M, hang/para winch and parachute detail. The HTML embeds stable field tokens (`TAIRSPACE;...;id`), so this is tractable. Check counts each cycle (81/76/28/12/40 kite). Note that `T` in `(W AND T)` means aerotow, not "Training aerodrome". The 6.1 rows for glider sites and M/T/U should name ENR 5.5, with ENR 1.1 for T/U if needed.

### 2. AIXM traps that would draw the chart wrong without failing the build
Section 5.6 says unrecognised data fails the build. None of these would fail:
- **Drone zones typed as restricted.** 812 of the 859 `R` features are `R`/`RPZ` (504) or `R`/`FRZ` (308): UAS runway protection zones and drone-only National Security Act areas. Real R, P and D areas are those with `localType` empty (R 47, P 2, D 219).
- **Coastline boundaries stored as straight chords.** Point notes say "then along the coastline", but the segment is a 2-point `LineStringSegment`. Examples: Portland (several), Lyme Bay North, Shoeburyness, Raasay, Cape Wrath SE. Portland and Lyme Bay are in the first comparison area.
- **`LineStringSegment` means a parallel of latitude** ("following the line of latitude"), linear in lat/lon. Densify it along the parallel, not as a geodesic.
- **`minimumLimit`** is present on 8 volumes and decides the legend's FL55 exception. Moray CTA 9 (FL55, minimum 5200 ft) must be excluded and Strangford CTA 12 (minimum 5000 ft) shown. 5.6 does not mention the field.
- **282 airspaces have no limits** (FBZ, E3 orbit areas). The 274 untyped `D_OTHER` features mix parachute, hang-gliding, kite, HIRTA, gas venting, laser and shooting areas. They can only be told apart by `activity`.
- Circle radii come in `[nmi_i]`, `m` and `[ft_i]`. Some CAS has mixed class (`D,C`, `A,C`), which needs a display rule.
- **Fix:** write the selection rule as an explicit table: (`type`, `localType`, `activity`) mapped to a feature-inventory row, and anything unmapped fails. Detect "along the coast" notes and either replace the chord with the OS high-water line between the two vertices or use a reviewed override geometry (about 10 features). Read `minimumLimit`. Add a unit test for each trap.

### 3. Phase 0 tests the easy thing and not the risky ones
- Any PDF passes the "100 mm line" test. The architectural risks lie elsewhere:
  - **Vector output.** Known QGIS behaviour: layer opacity, blend modes and draw effects make the layer, or the whole map, rasterise on PDF export. Airspace tint bands must use colour alpha, not layer opacity.
  - **Relief.** Hypsometric tints rendered from Terrain 50 as a raster are an image in the PDF, which breaks the "PDF, vector" requirement.
  - **Fonts.** Label layout changes with font substitution in the container.
  - **Speed and memory.** These need a full sheet against GB data on 7 GB RAM.
- A 10 km square is only 40 mm on paper, too small to show label behaviour or render time.
- **Fix:** run Phase 0 on a full A3 Solent sheet with real airspace tints, halos, a polygonised relief band and a graticule. Exit tests:
  - `pdfimages -list` returns nothing.
  - Fonts are embedded and bundled in the repo.
  - Render time is recorded.
  - The map CRS is set from a PROJ string.
  - Projected coordinates of known points, checked digitally from the PDF, are within 0.1 mm.
  - XYZ tiles come from the same project.
  
  Then do the printer test. Polygonise tint bands (`gdal_contour -p`) in the data build.

### 4. Landmarks and runway patterns have no open source unless OpenStreetMap is accepted
- Photo-spotting and track-keeping need windmills, lighthouses, racecourses, hill figures, hill forts, masts below 328 ft, and runway patterns for military and disused aerodromes. Disused airfields are among the best landmarks.
- AIXM gives runway thresholds only for about 75 licensed aerodromes. The aerosite CSV has positions only. Zoomstack `airports` is 45 points; `sites` has 498 "Air Transport" polygons, which are field limits at best.
- Neither OS OpenData nor NATS has the landmark classes. OSM (ODbL) has nearly all of them (`man_made=lighthouse|windmill|geoglyph`, `historic=hillfort`, `aeroway=runway`, horse-racing tracks). A printed sheet with attribution is a "produced work", which fits the distribution model.
- **Fix:** decide on OSM before Phase 1, since it changes the source mix being compared. If OSM is rejected, move most landmark rows and disused-runway patterns to 6.2 now, and say on the sheet that landmarks are not depicted.

### 5. Base-map generalisation is not designed, and it is what sank the first attempt
- HANDOVER_SOLUTION.md says Zoomstack failed because geometry was "jagged" and urban areas "fragmented". Phase 1 compares *sources* but specifies no generalisation.
- Open Roads draws most dual carriageways as two separate links. Contours need smoothing. Spot heights from a 50 m grid underestimate summits and need a selection rule.
- **Fix:** give Phase 1 a written recipe per layer (urban: buffer, dissolve and close, with an area threshold; woods: area threshold and simplify; rivers by rank; dual carriageways merged or drawn as a combined casing). Compare sources *after* the recipe and basic style are applied, with `250kScaleColourRaster` as the benchmark. Check whether the Terrain 50 vector (contour) download has spot heights before deriving them from the grid.

### 6. Danger-area annotation needs sources beyond the AIXM
- From the legend: `*` = byelaws (entry prohibited, ENR 1.1), `†` = SUACS, `§` = SUAAIS, `¶` = pre-flight telephone information. DACS and DAAIS are no longer used.
- The AIXM has **no byelaw marker**, and ENR 5.1 has none either. SUACS/SUAAIS/pre-flight appear only as free text.
- NOTAM activation is also free text: 158 "Activated by NOTAM" versus 39 "and as activated by NOTAM", plus "activity periods to be published by NOTAM". The "OCNL notified up to …" notes drive the upward-arrow symbol.
- The legend says SUACS/SUAAIS frequencies are listed on each chart. The marginalia list does not include them.
- **Fix:** derive these with phrase rules plus a reviewed override file keyed by designator (219 areas), checked against ENR 5.1 each cycle. Alternatively, for v1 show identifier, limit and NOTAM boundary only, defer the prefixes and frequency table, and name them in the "not depicted" list.

### 7. MATZ: parse the ENR 2.2 table rather than assuming standard dimensions
- The ENR 2.2 para 2.4 table has 27 zones. Each row gives the centre, radius, stub bearings, stub lengths and limits already converted to ALT.
- Not all are standard: Barkston Heath has a 3 NM core and a 2 NM stub, and one other zone has a 3 NM radius and another a 3 NM stub. Warton is a 20 × 6 NM rectangle. Lakenheath/Mildenhall has joined circles and extended stubs.
- **Fix:** parse the table (stub width 4 NM by default) and keep a small override file for the remarks cases, reviewed by a person. This is less work than a hand-built data file, and it updates each cycle.

### 8. "One style for print and web" gives a single-scale web map; move web outputs out of v1
- Symbols are sized in paper mm for 1:250,000. Rendered at zoom levels 8–14 the map is unreadable or cluttered, and scale-dependent rules bring back the style drift the design is meant to avoid.
- The national GeoTIFF at 300 dpi is about 33k × 47k px.
- None of this serves the organiser printing sheets.
- **Fix:** v1 is the sheet product. Tiles come later, rendered at one native zoom (about z11, roughly 1:170k at 51°N) with over- and under-zoom in the viewer. The GeoTIFF also comes later. Move "clean rebuild on a new AIRAC" into Phase 4, because sheets need it.

### 9. Aerodrome selection and symbols
- The `SHEET n` flags look geographically sound. 652 of 671 sites are flagged. Sheet 8 covers latitude 50.55–53.80 and longitude −2.94–1.76, and Garforth (a heliport) is its only northern outlier, so it looks like a data error rather than a misread column.
- 188 sites are disused. 35 `NAV` rows duplicate military aerodromes (Benson, Brize Norton …) and need deduplicating.
- AIXM `controlType` marks only 1 of 121 aerodromes as MIL, so civil/government status must come from the CSV `Civ/Mil Traffic` column.
- **Fix:** use the sheet flags as the filter, with a reported list of exceptions. Take symbol attributes from CSV `Status`/`Type`/`Civ/Mil` plus ENR 5.5 (see item 1). Runway patterns come from the AIXM where available, otherwise OSM (item 4), otherwise the "minor aerodrome" symbol.

### 10. Projection: the per-sheet true-north design is sound; two things are missing
- The maths holds. At an A3 landscape edge (±48.5 km) meridian convergence is 0.53° at 50.7°N and 0.70° at 58°N. Scale error is 3×10⁻⁵, under 0.01 mm per 100 mm. The "several degrees" for EPSG:27700 is right: about 3.4° in west Scotland, but only about 0.5° on the Isle of Wight.
- **Missing:** tasks of 100–200 km need several A4 sheets. Each sheet's own centre gives slightly different rotations, so adjacent sheets will not join. **Fix:** make the projection centre a parameter separate from the sheet centre, defaulting to the sheet centre. A sheet set or task uses one shared centre, and the margin states the edge convergence.
- **Overweighted:** the OSTN15 grid. Helmert versus OSTN15 is about 2–5 m, or 0.02 mm at 1:250k. **Fix:** keep AIXM-derived data in EPSG:4326 (no transform at all) and OS data in 27700, and let the renderer reproject. Use a metric CRS only for geometric operations (unions, buffers, the ATZ-in-CAS test).

### 11. Obstacles: grouping, cables and cranes
- `lighted` is populated (1,968 yes). Grouping is not usable for wind farms: almost all 9,157 turbines are group `S`, and only 88 obstacles carry `M2`–`M13` groups.
- Cables are 85 `TRANSMISSION_LINE` points linked only by a remark ("DEVON and SOMERSET S/CABLE").
- There are 577 `CRANE` records, which are largely temporary.
- **Fix:** cluster turbines spatially (for example within 1 km) and set minor/major thresholds by comparison with the reference squares. Chain cable points by remark and order. Decide whether cranes are shown, and record it in the inventory.

### 12. Smaller gaps in the airspace rules
- The "wide band at the extremity, narrow at level changes" rule needs a dissolved union of all *displayed* controlled airspace. Arcs densified separately in neighbouring sectors will not coincide exactly, so snap them (for example to 10 m) before the union, or slivers will appear as false level changes.
- "ATZ wholly within controlled airspace" should be defined as lateral containment in surface-based CAS whose upper limit is at or above the ATZ top. An ATZ under a CTA with a 1500 ft base is not inside it.

### 13. Acceptance criteria
- 0.5 mm per 100 mm is 0.5%, which is close to inkjet paper-feed error. Test both axes, with a check line in each direction. The likelier field failure is "fit to page".
- "Within 0.3 mm" for position cannot be measured with a ruler.
- **Fix:** tolerance 0.5% per axis. Draw the check line on both axes. Verify position digitally from the PDF (item 3), and use the printer test for scale only.

### 14. Disk
- 35 GB is free. The QGIS image, VectorMap District, Open Roads, Terrain 50, Open Names and the outputs will use most of it.
- **Fix:** delete the Zoomstack zip after unpacking (4.3 GB). Build `chart.gpkg` with only the needed layers and columns.

## Challenge to the v1 scope

v1 as written covers national tiles, GeoTIFF and viewer, two scales, about 25 feature classes including landmarks with no source and lighthouse light characters, and the full danger-area annotation. The organiser's need is a correct, legible A4/A3 sheet for one competition area. Proposed v1:

- **In:** sheet command at 1:250k, A4/A3; a sheet set sharing one projection centre (item 10); complete hazards (CAS, ATZ, MATZ, D/R/P, glider winch, hang/para winch, parachute, obstacles, aerodromes); base map from item 5; AIRAC rebuild with stamped versions; a GB-wide data build (cheap for aero data).
- **Keep only if nearly free:** 1:200,000 as a parameter without separate style tuning. The data is GB-only, so ask whether there is a real UK use for it.
- **Out of v1:** tiles, viewer, GeoTIFF; lighthouse light characters; danger-area prefixes and frequency table (if item 6's override file is not wanted); landmarks if OSM is rejected (item 4).

## Checked and found correct

- The FL55/5000 ft rule, the "+" for FL195 upper limits and hiding ATZs inside CAS match the legend text exactly.
- MATZs are not in the AIXM (no names or types).
- AIXM geometry uses only `GeodesicString`, `ArcByCenterPoint`, `CircleByCenterPoint` and `LineStringSegment`. There are no interior rings and no `GeoBorder` references. Each airspace has exactly one volume, all limits are numeric, and the CRS is EPSG:4326 in lat/lon order.
- Hang-glider sites: the legend rule is site elevation + max(2000 ft, upper limit). The `(W)` name marker is unreliable (only North Luffenham has it, yet Limerstone Down is charted). Treat all 12 as winch sites, pending a check against the chart.
- AIXM zips include `.sha256` files. The aerosite CSV URL contains its date and must be discovered from the Resources page. The plan already discovers links from the index page.
- Zoomstack layer list confirmed (`airports` is points only).

## Not checked

- Running QGIS: headless PDF, custom CRS, tiles. My knowledge says each is supported. Item 3 is the test.
- ENR 1.1 (byelaw areas, T/U aerodrome lists).
- Whether the Terrain 50 vector product has spot heights.
- VectorMap District contents.
- Mapwarper squares.
