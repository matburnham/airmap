# Label placement: design

Written 2026-12-06 (docs/archive/OPUS_TASK.md task A). No code was changed. Spikes are in
`build/scratch/labels/`, which git ignores, so what they found is written down here. Status:
**approved by the organiser (section 9 answered 2026-12-06); implementation in progress, see section 11.**

## 1. The problem

A 1:250,000 sheet carries about 300 to 600 pieces of text. Today two separate programs decide
where that text goes, and neither knows what the other has done.

| Placed by the build (fixed before drawing) | Where | Placed by QGIS (each time it draws) |
|---|---|---|
| VRP name boxes, national, axis-aligned in EPSG:27700 | `aero/vrp_place.py`, run by `aero-build`; again at sheet edges by `render/sheet_edges.py` | Town and village names, spot heights, contour figures |
| Bay, estuary and sea names: nearest clear water | `build/candidates.place_over_water`, run by `compare-build` | Aerodrome names, ICAO codes and elevations |
| Large water names along the water | `build/waters.py` (QGIS draws the text along the line) | Obstacle figures, site figures, glider-site names, T/U marks |
| Lines that airspace names follow, their direction on steep lines | `aero/bands.py` (`cas_label_lines`, `orient`; QGIS picks the spot on the line) | P/R/D, MATZ, TMZ and RMZ labels |
| Airspace named inside where the sheet's edges leave it unnamed; airspace stacked on a CTR | `render/sheet_edges.py` | Road numbers, river names, landmark words ("Power Station") |
| | | Graticule figures: drawn by the print layout, after all of the above, and over them |

How things go wrong:

- **QGIS drops build-placed text.** The build placed a name clear of what it knew about. QGIS then puts
  a label there that the build never saw, and one of the two is dropped. The build's text has only
  one position, so it cannot move.
- **The build drops names before QGIS sees them.** The bay placer gives up when every spot within
  reach is taken.
- **Text partly off the map is dropped.** A label whose only position crosses the frame is not drawn.
- **Nothing moves text a long way, so text cannot go where a cartographer would put it.** QGIS tries
  positions round a point at a fixed distance. It cannot prefer open sea, keep a name nearer its own
  feature than any other, or draw a leader line.
- **Size estimates.** The build guesses text size by counting characters.
- **Graticule figures** are drawn after all the labels and print over names.
- **Aerodrome, obstacle and site labels may overlap** other text, so they are never dropped. That
  is why they are sometimes unreadable.

### 1.1 Measured (spike, 2026-12-06)

`build/scratch/labels/unplaced.py` renders a saved review project and asks QGIS for every label
it placed and every label it dropped (`QgsLabelingEngineSettings.Flag.CollectUnplacedLabels`,
then `QgsLabelingResults.allLabels()` and `isUnplaced`). On the current review squares:

| Square | Dropped by QGIS (examples) |
|---|---|
| Bristol | 7 of 8 water names (King Road, Walton Bay, The Royal Portbury Dock, Chew Valley Lake, Blagdon Lake, ...); 6 villages (Long Ashton, Walton in Gordano, ...); 2 spot heights; 4 BRISTOL CTA repeats; 67 of 75 river-name repeats; one M5 number |
| Isle of Wight west | Thorness Bay; 3 VRP boxes that cross the square's edge (ST CATHERINE'S POINT, COWES, one "VRP"); 2 BOURNEMOUTH CTR repeats; 6 river names; Barton on Sea |

**Colwell Bay** does not reach QGIS: the build's bay placer finds no free spot between Totland Bay,
Yarmouth and the airspace label strips, and drops it.

`build/scratch/labels/measure.py` measured text with QGIS's own renderer
(`QgsTextRenderer.textWidth` and `textHeight`, with the fonts in the container) and compared it
with the estimates the build uses:

| Text | Measured (mm) | Build's estimate | Estimate off by |
|---|---|---|---|
| VRP "NEEDLES" | 7.12 × 2.38 | 7.35 × 2.20 | +3% |
| VRP "CLIFTON / SUSPENSION / BRIDGE" | 10.42 × 6.41 | 10.50 × 6.60 | +1% |
| VRP "WWWWWWW" / "IIIIIII" | 10.72 / 3.72 | 7.35 | −31% / +98% |
| Water "Thorness / Bay" | 8.08 | 7.20 | −11% |
| Water "Lyme Bay" | 8.31 | 7.20 | −13% |
| Town "AVONMOUTH" (sheet_edges) | 11.56 | 16.60 | +44% |

The averages are close, but individual names can be off by 10% or more. Water names are estimated
too small, so a name the build thought would fit can collide in QGIS.

## 2. What is wanted

From the reviews (PLAN 7.2 and 7.5, HANDOVER, the round 5 review in git history):

- **Any label can move to reduce clutter and still stay near enough** to be read as belonging
  to its feature, "acting like a cartographer". Examples:
  - AVONMOUTH and PORTISHEAD moved out over the sea on the Bristol square.
  - The M5 AVON BRIDGE VRP box kept off the docks.
  - Colwell Bay named on the Isle of Wight square.
  - BRISTOL not lost under the CLIFTON SUSPENSION BRIDGE box.
- Text that carries an aeronautical fact (airspace class and limits, obstacle heights, winch
  heights, aerodrome names) is **never silently missing**.
- Graticule figures do not cover names. Aerodrome names do not overlap other names where any
  other arrangement exists.
- Fix things with **general rules, not by hand**: no file of label positions for particular places.
- The same result on any A4 or A3 sheet in GB, and, later, on web tiles.

## 3. Options compared

### A. One placer in the build for every label that carries meaning

A new step, run for each sheet, reads every feature that has text. For each label it works out
the positions it could take, prices each one, and chooses a set of positions with the least total
cost. It writes the exact position of every label: a point with its alignment, or a short line for
text along a curve. QGIS only draws the text there and makes no decisions. The few labels that can
be lost without harm (road numbers, river names, contour figures) are still placed by QGIS, which
treats every label the build placed as an obstacle.

- **For:**
  - One program knows everything that is on the page, so nothing it places is dropped by
    another.
  - Any rule a cartographer would use can be written: prefer the sea, stay nearer your own feature
    than any other, draw a leader, keep inside the frame, keep off the graticule figures.
  - Same result in the PDF and in QGIS Desktop, because positions are fixed in the data.
  - Testable: run it with no QGIS drawing and check the numbers.
  - One place to fix clutter.
  - Places with the sheet's real frame and true-north orientation: the VRP boxes are now laid out
    in EPSG:27700, about 3° off true north in west Scotland.
  - Placing labels once for a whole region would also give the web map's label-safe joins
    (HANDOVER "Next work").
- **Against:**
  - The most work, about 1,000 lines over the steps in section 8.
  - Curved airspace names need care, because QGIS still sets the letters along the line the
    build chooses (5.4).
  - The build must measure text exactly, which needs QGIS's text code at build time. This is
    available, because everything already runs in the QGIS container.

### B. The build places the important labels and passes them to QGIS as obstacles

Extend what happens now. The build places a chosen set of labels: VRPs, water names, airspace names,
perhaps aerodromes. Each is pinned in QGIS, and an invisible footprint keeps QGIS's own labels off
it. QGIS places the rest.

- **For:**
  - Smaller steps, and the existing patterns can be reused: the `keep_clear` layer and the VRP
    footprint symbol both already work as obstacles.
  - Build-placed text is no longer dropped.
- **Against:**
  - Whatever QGIS still places cannot make room for the build's labels. Because build labels are
    fixed, QGIS labels simply lose. The organiser's examples are mostly town names
    (AVONMOUTH, PORTISHEAD, BRISTOL). To fix those, towns would have to move into the build.
    Then aerodromes, because they collide with towns, and then everything else. B grows into A
    one kind of label at a time, and meanwhile there are two cost models to keep in step.

### C. Tune QGIS's own engine

Adjust what QGIS already offers:
- priorities, obstacle weights and the number of candidate positions;
- predefined position orders and data-defined distances;
- land as a low-weight obstacle, to push names seaward;
- callouts, QGIS's leader lines;
- the build's footprints as obstacles.

- **For:**
  - Cheapest: hours, not days.
  - Nothing new in the build.
- **Against:**
  - QGIS tries positions at one distance round the point. It cannot weigh "far but over the sea"
    against "near but over the docks". It cannot require that a moved name stays nearer its own bay
    than the next one. It cannot keep a must-show label while moving a less important one out of
    its way, only drop one or the other.
  - The QGIS window still places labels differently from the PDF (PLAN 7.5 round 3).
  - The behaviour is hard to test except by looking at pictures.
  - It would bring improvement at the margins, but none of the organiser's examples can be done
    reliably this way.

### D (considered, rejected): a file of hand-placed label positions

This is what a chart office does. It goes against the agreement to fix things with general rules,
and it would have to be redone for every sheet.

### Recommendation: A

A is the only option that can do what the organiser asked: names moved out over the sea, boxes kept
off the docks, Colwell Bay shown, nothing that matters dropped. It can be built in steps (section 8),
one kind of label at a time behind a setting, so each step is reviewed on a sheet before the next.
B is in fact the route to A: once the placer exists, kinds of label move into it one by one. The
labels left to QGIS are the expendable repeats (road numbers, river names, contour figures), which
the chart itself shows only where there is room.

## 4. Design of the placer

### 4.1 Where it runs

A new package `airmap/labels/`. It runs once for each page: a sheet, a review square, or a web
region drawn in one piece. It runs **after** the aero build and the ground build, and **before**
QGIS draws, in the place where `sheet_edges.build` runs now (`render/sheet.py` `render`;
`render/chart_sheet.py` for review squares; `web/tiles.py` for a region).

- Inputs:
  - `aero.gpkg`, `D.gpkg` and `landmarks.gpkg`;
  - the page frame: the map's half-width and half-height after the warnings have taken their
    room (`map_room`);
  - what must be kept clear: the upright check line, and the graticule figures (4.7).
- Output: `build/sheet/<name>_labels.gpkg` (5.1) and `<name>_labels.json` (counts, section 7).

**The placer works in paper millimetres.** It uses the sheet's own Transverse Mercator, divided
by 250. So "box", "up" and "mm" mean exactly what is printed, at any longitude.

The aero build and the ground build stop placing text. They still produce what the placer needs:
- the lines that airspace names may follow (`cas_label_line`, already directed for reading by
  `bands.orient`);
- the large-water lines (`waters.axis_line`);
- feature geometry.

Moving the water names out of `compare-build` also clears an item in the web work. Today a change
of AIRAC cycle moves VRPs, and so forces the ground map to be rebuilt.

### 4.2 Labels and priorities

Every piece of text is a `Label`. It has:
- the feature it names (point, line or area);
- its text and its **style key**;
- a **tier**;
- a **reach**: how far it may move;
- a **candidate generator**.

The style key is the name of one function that makes the `QgsTextFormat`. Both the placer and the
renderer use that function (4.5).

| Tier | Meaning | Labels | If no position is free |
|---|---|---|---|
| 1, must show | An aeronautical fact a pilot needs | Airspace class and limits, at least once for each airspace region on the page; P/R/D ident and upper limit; obstacle figures; winch and cable figures; aerodrome names (with ICAO and elevation); VRP names; MATZ, TMZ, RMZ | Use further positions and a leader line. Then go over tier 3 and 4 text, which moves or is dropped. Last of all, overlap another tier 1 label, **reported** (7.3) |
| 2, navigation | Names used to find your way | Towns and cities; large waters; bay and estuary names; glider-site names; T/U marks; power-station words; extra airspace repeats along long edges (one every 110 mm) | Further positions; otherwise dropped and listed |
| 3, detail | Useful, not essential | Villages; lakes; spot heights; stacked-airspace names inside a CTR (they repeat a fact already on the CTA edge) | Dropped and listed |
| 4, QGIS | Expendable repeats | Road numbers, river names, contour figures | QGIS places them around everything else, or leaves them out |

Glider-site names are tier 2, but their winch figure is tier 1. When both cannot fit, the name goes
and the figure stays.

Within a tier, the order is by how hard a label is to place: fewest free positions first.
`place_over_water` already uses this rule. Ties are broken by position (west to east, then south
to north), so the result does not depend on the order the input arrives in.

### 4.3 Candidate positions

All distances are on paper. The values are starting points, to go in `settings.yaml`.

| Kind | Positions tried | Reach |
|---|---|---|
| Point with a symbol (aerodrome, obstacle, site, VRP, landmark) | 8 standard positions round the symbol's real outline: above first for obstacles (organiser, round 4), right first for others; then the same 8 at +2, +4 and +6 mm | 6 mm. A leader from the outline is drawn when the gap reaches 2 mm (as VRPs now) |
| Place name (town, village) | A ring round the place point every 1 mm out to the reach, 16 directions; plain right/left/above/below first | Town 6 mm, village 3 mm. No leaders: chart practice is to keep the name next to the place |
| Water name (bay, estuary, lake) | As `place_over_water`: rings out to its reach, every 0.8 mm. The box must be mostly over water (dry share setting) | 10 mm (the present 2.5 km) |
| Large water | Positions along `waters.axis_line`: centred, then shifted along it in 5 mm steps | Along the water's own line |
| Airspace name along an edge | Stretches of `cas_label_line` as long as the text (5.4), centred every 4 mm along the line | Along the line; the line is already inside the airspace |
| Airspace name inside (area) | Grid points 3 mm apart wholly inside the visible part of the region; one line or two (as `sheet_edges._place`) | Inside the region on the page |
| Airspace stacked on a CTR | As area, inside the CTR | Inside the CTR on the page |

**Near enough.** This replaces QGIS's fixed distances. A position is allowed only if both:
- it is nearer its own feature than any other feature of the same kind that has a label, so a moved
  Colwell Bay cannot read as Totland Bay (this generalises `place_over_water`);
- for water names, the line to it crosses no more than `max_overland_m` of land, so a name does not
  jump a headland (as now).

### 4.4 Costs

A position's cost has three parts:
- **how it sits:** order in the preference list, plus distance from the feature;
- **what it covers:** the map underneath, read from a cost map (below);
- **conflicts with other labels:** handled by the solver (4.6).

**Hard limits.** A position that breaks one of these is never chosen:
- the label must lie inside the frame, inset by `FRAME_CLEAR_MM` (1.5 mm);
- it must stay off the upright check line;
- it must stay off the graticule figures;
- it must not cover any tier 1 symbol: aerodrome, obstacle, VRP marker or site glyph.

**The cost map.** Every feature on the page is drawn into a grid of paper cells, 0.25 mm square:
an A3 map is 1,632 × 1,076 cells. Each cell holds the summed weight of what is under it. Weights
are in `settings.yaml` and start from those in `vrp_place.WEIGHT`:

| Under the label | Weight per mm² (start) | Why |
|---|---|---|
| Airspace edges, bands, ATZ dots, P/R/D lines | 10 | Must stay readable |
| Symbols, tier 2 and below (stations, windmills, lighthouses, services, roundabouts, junction discs) | 8 | |
| Motorway, A road, railway, power line, coastline | 3 | Line features pilots follow |
| Built-up area (docks, towns) | 1.5 | The shapes pilots recognise: the M5 AVON BRIDGE box on the docks |
| Woodland, minor roads, rivers | 0.5 | |
| Strips where airspace names run | 2 | So other names do not take the room an airspace name needs |
| Open sea | 0 | Empty: names drift there by themselves (AVONMOUTH, PORTISHEAD) |
| Land, for water names only | 0.15, plus the dry-share limit | Bays read over water |

Prices are worked out from a **summed-area table**: a running total of the grid. The cost of any
upright box then takes four lookups, so tens of thousands of positions are priced in under a
second with numpy. Text along a curve is priced as a chain of small boxes, one for every 2 or 3
characters.

No separate rule says "prefer the sea". Open water costs nothing and the coast, docks and roads
cost something. So a town name on the coast moves out over the water when it can, while staying
within its reach and nearer its own town than any other. This is what the organiser asked for at
Avonmouth.

### 4.5 Measuring text

- **One source of text formats.** `airmap/labels/formats.py` holds `text_format(key)`, with keys
  such as `vrp`, `water`, `town`, `village`, `aerodrome`, `disused`, `obstacle`, `site`, `cas`
  and `prd`. It moves out of `render/style.py` and `render/aero_style.py`, and both the placer and
  the renderer call it. Size, font, bold, italic, line height, letter spacing and halo are then
  defined once.
- **Measure with QGIS itself.** Width comes from `QgsTextRenderer.textWidth`, height from
  `textHeight` (mode `Point`), with a render context of 1 mm per unit. Add the halo, and the VRP
  box padding and tag. Results are cached by (key, text). This is the code that draws the PDF, with
  the same fonts. The spike shows it running headless in the container.
- **Airspace labels** are HTML: the class letter is in a filled box. They are measured the same
  way, from the HTML document (`QgsTextDocument.fromHtml`, then the renderer's document metrics).
  **Not yet tried**: step 1 checks it.
- **The settings that held estimates** go once nothing reads them. These are the `char_mm`,
  `line_mm` and `line_height_mm` values and `sheet_edges.NAME_CHAR_MM`.
- **Check.** A test page of labels pinned at known points is drawn to PDF. PyMuPDF
  (`page.get_text("dict")`) reads back where each piece of text actually landed. Every measured
  box must hold its printed text to within 0.3 mm.

### 4.6 Choosing positions (the solver)

The aim is deterministic results, simple code, and reasons that can be explained.

1. **Greedy, by tier and difficulty.** Each label takes its cheapest free position. A position is
   free if it does not overlap a label already placed in the same or a higher tier.
2. **Repair.** For a label with no free position, try each position that clashes with exactly one
   placed label. Move that neighbour to another free position of its own, if it has one. This is
   what `place_over_water` does now: it is how Colwell Bay and Totland Bay can both fit.
3. **Displace lower tiers.** A tier 1 or 2 label that is still unplaced may take a position held
   by lower-tier labels. Those labels go back into the queue to be tried again.
4. **Improve.** Make two passes over all placed labels. Move a label to a cheaper free position
   when the total cost goes down. Stop when nothing changes.
5. **Last resort, tier 1 only.** Take the cheapest position that overlaps only tier 1 text, and
   record the overlap.

Clashes are found with an STRtree of the placed boxes. Nothing is random, so the same input gives
the same output, which is what `build/scratch/diff.py` relies on.

### 4.7 Sheet edges, graticule and other fixed text

- **Frame.**
  - A label must lie wholly inside the frame (hard limit).
  - A feature whose anchor is off the map is not labelled (as VRPs now). The exception is airspace,
    which is labelled inside whatever part is visible (area candidates).
  - The present `sheet_edges.inner_names` rule becomes a requirement: every region with 600 mm² or
    more on the page gets at least one tier 1 label. This replaces "named inside unless a 50 mm run
    of named edge shows": an edge stretch counts only if a label was actually placed on it.
- **Graticule figures.**
  - The layout draws these. The placer works out where each one falls, using the same formula the
    layout uses: the interval and the 1.0 mm frame distance in `render/sheet.py` `graticule`.
  - Each figure is measured with its own format and becomes a hard limit.
  - The figures stay where the layout puts them, at their lines.
  - Their positions are written to `label_footprint`, so the check (7.2) can confirm that the
    layout put them there.
- **Upright check line and its caption:** a hard limit, as `keep_clear` is now.
- **Fixed by its symbol:** the motorway junction number inside its disc and the "VRP" tag on its
  box move with their symbol. They are footprints, not labels.

### 4.8 A full A4 or A3 sheet of any area

- The placer only ever reads what is inside the frame plus a 10 mm margin. So the work grows with
  what is on the sheet, not with its location.
- Dense areas (Farnborough, London, Manchester) will have more tier 2 and 3 text than there is room
  for. Those labels are dropped and listed. Tier 1 is never dropped:
  - The cost of a tier 1 overlap is high, so it happens only where nothing else fits.
  - Every such overlap is counted.
  - If the count is not zero, a red line in the sheet's warnings says so.
- **Time budget:** under 60 s for an A3 sheet at Farnborough, against a sheet render of about
  3.5 minutes. The cost map and STRtree keep this realistic in pure Python. Step 4 measures it.
- **Sheets to try:**
  - Solent (A4);
  - `scratch_farnborough`, the densest test sheet;
  - Bristol;
  - an A3 sheet in empty country (Cairngorms or mid-Wales), which shows that the rules do not push
    names far away when there is room;
  - an A3 sheet across the Severn estuary, with long water names and the coast.

## 5. Drawing what was placed

### 5.1 Output layers (`<name>_labels.gpkg`, in EPSG:4326 like the other sheet files)

| Layer | Geometry | Fields | QGIS draws it as |
|---|---|---|---|
| `label_point` | Point: the label's anchor | `id`, `kind`, `style`, `text` (wrapped), `tier`, `hali`, `vali`, `angle`, `feature` | The label's text at its anchor, pinned (5.2) |
| `label_line` | Line: the exact stretch of line the text runs along | as above, plus `spacing` | Curved text, on the line, no repeats |
| `label_leader` | Line | `id` | Thin line in the label's colour |
| `label_box` | Polygon: the label's footprint (text, halo, box, tag) | `id`, `kind`, `tier` | Invisible. An obstacle to the QGIS-placed tier 4 labels; shown when debugging |
| `label_dropped` | Point: the feature | `text`, `kind`, `tier`, `reason` | Hidden by default; red text for review |
| `label_footprint` | Polygon: graticule figures, check line | `what` | Invisible; for the checks |

The VRP box and tag are now drawn as a label background (`style.boxed`). They stay that way, but
are pinned at the placed anchor.

### 5.2 Pinning in QGIS

For `label_point`, QGIS is told to put each label at an exact spot and keep it there:
- position: data-defined `PositionX` and `PositionY`, from the point;
- alignment: `Hali` and `Vali`, from the fields;
- rotation: `LabelRotation`, from `angle`;
- overlap: `AllowOverlapAtNoCost`, so QGIS never drops it.

For `label_line`:
- Curved placement, `OnLine`, no repeat distance;
- `AlwaysAllowUpsideDown`, because the build already set the reading direction with
  `bands.orient`, keeping round 11's "no more than 10° past the vertical";
- the stretch is the measured text length plus 4%.

QGIS still sets the letters along the curve. If a stretch bends more than QGIS allows per
character (`maxCurvedCharAngleIn` and `Out`, 25° now), QGIS drops the label. Two guards:
- the placer rejects stretches that bend more than 20° over any one character width;
- the check (7.2) confirms that QGIS dropped nothing from the build's layers.

### 5.3 What the organiser sees in QGIS Desktop

- **The same labels as in the PDF.** They are pinned in the data, so the label differences
  between the QGIS window and the PDF (PLAN 7.5 round 3) go away for every label but the tier 4
  repeats.
- At 1:250,000 the window matches the page. Zoomed out, pinned labels keep their paper size
  (reference scale) and crowd together. That is expected for a single-scale chart.
- **Layer group "Labels (placed by the build)":**
  - `label_point`, `label_line` and `label_leader` are on.
  - `label_box` (footprints) and `label_dropped` (what did not fit, and why) are off. Turn them
    on to see why a name is missing.
- **Changing the rules:**
  - Weights, reaches and tiers are in `settings.yaml` under `labels:`. Edit them, run
    `bin/airmap sheet` (or `build/scratch/resheet.py`, which will re-run the placer), and look.
  - Fonts and sizes are still the style settings, read by `labels/formats.py`.
- **Moving a single label by hand.** The QGIS "Move label" tool can drag a pinned label. The new
  position is saved in the project, not in the build. Use it only to show what you would like:
  the next build puts the label back. Say which general rule the move points to. This keeps the
  agreement to fix with general rules. **Not yet tried** in 4.4 for a GeoPackage layer.
- docs/QGIS.md gets a short section on the above (step 9).

## 6. Rounds 10 to 13, and other items

| Item | In this design |
|---|---|
| ICAO codes (round 11) | Part of the aerodrome label's text (name, ICAO, elevation), measured as one block. Tier 1 |
| Glider-site names (round 10) | Tier 2 name, plus a tier 1 winch figure, as two labels. The figure stays on the bottom of the ring (as now); the name takes positions round the ring |
| Stacked-airspace names (`above_names`, round 10) | Tier 3 area labels inside the CTR. They give way to village names. **Organiser to confirm:** today they overlap whatever is there |
| Label direction on steep lines (round 11) | Unchanged: `bands.orient` directs each line, and the placer cuts stretches from the line already directed |
| Disused names upright and upper case (rounds 12 and 13) | Style key `disused`; no change to placement |
| Graticule figures over names | Fixed (4.7) |
| Aerodrome names overlapping | Tier 1 with further positions and leaders; overlap only as the last resort, counted and warned |
| VRP boxes at sheet edges | Hard frame limit with positions round the marker. `fit_vrps` goes |
| BRISTOL under the Clifton box | Both labels are placed together. The town (tier 2) can move, and the VRP box (tier 1) can take a further position |
| Web map joins | Out of scope here, but helped: the placer can work a large area in blocks, holding the labels of blocks already done as fixed obstacles |

## 7. How to test it

### 7.1 Unit tests (`tests/test_labels_*.py`, no QGIS drawing)

- **Candidates:** counts, order, reach, and the near-enough rule. Two synthetic bays: no position
  for one is nearer the other.
- **Cost map:** a box over a drawn line costs its weight times its area; the sea costs zero.
- **Solver:**
  - shuffling the input gives the same output;
  - a tier 1 label is never dropped;
  - the repair step fits two bays that compete for one spot;
  - a synthetic coastal town with a busy dock moves out over the sea;
  - a label that would cross the frame takes a position inside it.
- **Measurement:** "NEEDLES" in VRP style measures 7.1 ± 0.2 mm (the spike value). Wrapping and
  the halo are included.

### 7.2 Checks on a rendered page (`airmap/labels/audit.py`, from the spike)

The audit renders a page's map item with `CollectUnplacedLabels` on. It writes
`<name>_labels.json` and fails if any of these is broken:

1. QGIS dropped **nothing** from `label_point` and `label_line`.
2. No two placed labels overlap, except overlaps recorded as tier 1 last resorts.
3. No label covers a graticule figure, the check line or a tier 1 symbol.
4. In the PDF, every text span from the build's layers lies inside its `label_box`, to within
   0.3 mm (PyMuPDF).
5. Every airspace region of 600 mm² or more on the page has a label.

Spike notes for whoever writes `audit.py`:
- `mapSettings` takes a `QSizeF` and `includeLayerSettings=True`;
- set `QgsMapSettings.Flag.DrawLabeling`;
- `allLabels()` takes no arguments in 4.4;
- the script segfaults when QGIS shuts down after printing, which does no harm (call `os._exit(0)`).

### 7.3 Review examples (asserted in tests where possible, and seen on paper)

| Square or sheet | Assertion |
|---|---|
| Bristol | AVONMOUTH and PORTISHEAD: more than half of each label box is over water. M5 AVON BRIDGE box: under 15% of its area over built-up land. BRISTOL is placed. At least 5 of the 8 water names are placed |
| Isle of Wight west | Colwell Bay and Thorness Bay are both placed, each nearer its own bay than any other. No VRP is dropped while its marker is on the map |
| Solent sheet | No label touches a graticule figure. Every aerodrome is named with no overlap, or appears in the overlap count |
| Farnborough test sheet | Tier 1 overlaps counted, and shown as a warning if not zero. Placer time under 60 s for an A4 sheet |

### 7.4 Before and after

- Each step adds a kind of label to the placer behind a setting:
  `labels.placed_by_build: [vrp, water, ...]`.
- `build/scratch/full.sh` and `diff.py` then show that only the labels of that kind changed.
- The organiser sees each round on the Solent sheet and the two squares named in 7.3.

## 8. Steps for implementation

Each step stands alone, ends in a commit, and has a check that shows it worked. Steps 0 to 5 change
nothing on the printed sheet: the placer runs, and its output is written and audited but not yet
drawn. From step 6 on, one kind of label at a time moves to the placer.

| # | Step | Files | Check |
|---|---|---|---|
| 0 | **Audit.** Turn `build/scratch/labels/unplaced.py` into `airmap/labels/audit.py`: per-layer placed and dropped counts and texts for a saved `.qgs`, written as JSON | `airmap/labels/audit.py` | Run it on `build/chart/bristol.qgs` and `iow_west.qgs`. The counts match section 1.1. Record the Solent sheet's counts here as the baseline |
| 1 | **One source of text formats, and measurement.** Move every label format into `labels/formats.py` (`text_format(key)`), with no change to the look. Add `labels/measure.py` (`size_mm(key, text)`, cached, halo and box included). Try HTML for `cas` | `labels/formats.py`, `measure.py`; `render/style.py`, `aero_style.py` call it | `full.sh`/`diff.py`: sheets unchanged. Unit test: "NEEDLES" 7.1 ± 0.2 mm. PDF test page: every span inside its measured box to within 0.3 mm, including a two-line CAS HTML label |
| 2 | **Page geometry in millimetres, and the cost map.** `labels/page.py` reads the layers for a frame into sheet mm (and back). `labels/costmap.py` draws the weighted grid and the summed-area table. Weights go in `settings.yaml` `labels.weights` and are declared in `settings.py` | `labels/page.py`, `costmap.py`; `settings.yaml`, `settings.py` | Unit tests (4.4). Write the Solent cost map as a PNG to `build/scratch/labels/`: coast, roads, airspace and docks are visible; the sea is empty |
| 3 | **Labels and candidates.** A `Label` dataclass, tiers, and candidate generators for points with symbols, place names, water names, areas, and stretches of line (with the bend limit). The graticule figures and the check line become hard limits | `labels/model.py`, `candidates.py`, `fixed.py` | Unit tests (7.1). A debug layer with all candidates for 5 chosen labels, opened in QGIS |
| 4 | **Solver.** Greedy, repair, displace, improve, last resort (4.6). Output layers (5.1) and `<name>_labels.json`. Run inside `airmap sheet` and `chart_sheet`, **drawn nowhere yet** | `labels/solve.py`, `write.py`; `render/sheet.py`, `chart_sheet.py` | Solver tests (7.1). On the Solent sheet and Farnborough: time recorded; no overlaps between placed labels; open `label_box` in QGIS to look |
| 5 | **Drawing pinned labels.** Styles for `label_point`, `label_line`, `label_leader` and `label_box` (5.2). A setting `labels.placed_by_build: []` makes every renderer rule for a kind on the list draw only the symbol, not the label | `render/style.py`, `aero_style.py`, `chart_sheet.py` | With an empty list, sheets unchanged (`diff.py`). With a list holding one test kind (`vrp`), the audit shows 0 dropped and the PDF spans fall inside their boxes |
| 6a | **VRP boxes** move to the placer. `aero-build` keeps `named` and stops placing. `fit_vrps` goes | `labels/kinds.py`; `aero/build.py`, `render/sheet_edges.py` | Isle of Wight: no VRP with its marker on the map is dropped. Bristol: M5 AVON BRIDGE box under 15% on built-up land. Audit passes |
| 6b | **Water and lake names**, replacing `place_over_water`, and moved out of `compare-build` | `labels/kinds.py`; `build/candidates.py` | Isle of Wight: Colwell and Thorness Bay placed. Bristol: at least 5 of 8 water names. Ground map rebuilt without `aero.gpkg` |
| 6c | **Town and village names** | `labels/kinds.py`; `render/style.py` | Bristol: AVONMOUTH and PORTISHEAD over the sea; BRISTOL placed. Villages placed no fewer than the baseline on Solent |
| 6d | **Aerodromes** (with ICAO), **sites** (winch figures, glider names, T/U), **obstacle figures**, **landmark words** | `labels/kinds.py`; `aero_style.py` | Solent: every aerodrome named; overlaps 0 or counted; every obstacle figure placed. Audit passes |
| 6e | **Airspace**: names along edges, inside names, names stacked on CTRs, P/R/D, MATZ, TMZ and RMZ. `sheet_edges.inner_names` and `above_names` go | `labels/kinds.py`; `aero_style.py`, `render/sheet_edges.py` | Every region of 600 mm² or more named (audit 5). No `label_line` dropped by QGIS. Steep stretches turn no more than 10° past vertical (unit test on `orient` output). Solent CTA labels near Hurst Castle as before |
| 6f | **Large waters and spot heights** | `labels/kinds.py`; `build/waters.py` | THE SOLENT placed whole and on water; spot heights no fewer than the baseline |
| 7 | **Tier 4 around the build's labels.** Road numbers, river names and contours keep QGIS placement, with `label_box` as an obstacle (`PolygonWhole`, factor 2, as `keep_clear`) | `render/style.py` | The audit shows no tier 4 label overlapping a `label_box` |
| 8 | **Reports and warnings.** A list of dropped labels in `<name>_labels.json` and the report; a red sheet warning when a tier 1 label overlaps | `render/sheet.py`, `labels/write.py` | Force an overlap (`warnsheet.py` style): the warning prints |
| 9 | **QGIS Desktop.** A layer group, debug layers off; docs/QGIS.md and HOW_IT_WORKS section 7 updated | `render/chart_sheet.py`; docs | Open the saved `.qgs` headless: the group and visibility are as described. The organiser looks |
| 10 | **Tidy.** Remove the estimate settings, `vrp_place` placement, `place_over_water` and `sheet_edges` placement; tests moved | as named | The test suite passes. Sheets differ from those at step 6f only in what the removal explains |
| 11 | **Web regions** (later, with the national tile build): run the placer over a region in blocks, holding earlier blocks' labels fixed | `web/tiles.py` | No label cut at a block join on a two-block test region |

Models: Opus for steps 3, 4 and 6e (rules and the solver, where judgement matters); Sonnet for the
rest.

## 9. Decisions for the organiser

1. Go ahead with A, in the order of section 8?
2. Tiers in 4.2, especially:
   - aerodrome names as must-show;
   - stacked-airspace names inside a CTR as detail (tier 3), so that they give way to villages;
   - glider-site names below their winch figures.
3. Leader lines for aerodromes and obstacle figures as well as VRPs, or VRPs only?
4. How far a town name may move (6 mm to start), and whether towns may have leader lines (proposed:
   no).
5. Moving a label by hand in QGIS Desktop is for showing intent only, and is never read back by
   the build. Agreed?

## 10. Claims not yet checked

- Measuring HTML airspace labels with QGIS's document metrics (step 1).
- Pinned `label_line` text always fitting within the 4% allowance (step 5 and audit 1).
- QGIS Desktop "Move label" on a pinned GeoPackage layer in 4.4 (step 9).
- The 60 s placer budget on dense A3 sheets (step 4).
- That the cost weights produce the organiser's examples without tuning for each place (steps 6a
  to 6c; if not, the weights change, not the places).

## 11. Progress and decisions

Organiser's answers (2026-12-06): go ahead with A in the order of section 8; aerodrome names are
tier 1 and are prioritised over village names; leader lines for VRPs only; a town name may move 6 mm;
moving a label by hand in QGIS is for showing intent only and is never read back (not yet tried).

**Step 0 done.** `python3 -m airmap.labels.audit <project.qgs> [out.json]`. Baseline (placed/dropped by
QGIS) on 2026-12-06: Bristol and Isle of Wight as in 1.1. Solent sheet: villages 128/14, VRP 28/0,
aerodromes 11/0, `cas_label_line` 330/5, **site figures 1 placed, 2 dropped ('550 /2.6' and 'T')**,
water names 14/13, sea names 10/25 (repeats), spot heights 9/3. Farnborough test sheet: villages
145/35, `cas_label_line` 304/13, `cas_label_point` 0/1.

**Step 1 done.** `airmap/labels/formats.py` (`text_format(key)`: vrp, vrp_tag, water, town, city, village,
obstacle, cas, prd, aerodrome, site, matz, disused) is used by `style.py` and `aero_style.py`; the
Solent sheet redrawn is pixel-identical. `airmap/labels/measure.py` (`size_mm(key, text)`).
**Correction to 4.5 and 1.1:** the spike measured at 1 painter unit per mm, where Qt hints the font to
whole units and widths are wrong by up to 10%. Measuring at the PDF's resolution (1200 dpi) matches what
is printed to under 0.3 mm (test with PyMuPDF): "NEEDLES" is 7.60 mm, not 7.12. Still estimates, to go in
step 10: `sheet_edges.NAME_CHAR_MM`, the `char_mm`/`line_mm` settings. The HTML airspace label measures
(markup not counted): tested within 3 mm of the plain text; exact check comes with step 6e.

**Steps 2 to 5 done; 6a (VRP boxes), 6c (towns and villages) and the aerodrome part of 6d done. Built, not
reviewed by the organiser.** Built with the setting `labels.placed_by_build: [vrp, town, aerodrome]`; an empty
list draws as before (QGIS places everything, except the VRP boxes of `fit_vrps`).

- Code: `airmap/labels/` (`page`, `costmap`, `model`, `candidates`, `solve`, `scene`, `kinds`, `run`, `write`,
  `draw`, `check_pdf`). `sheet_edges.build` runs the placer once per sheet and writes `label_point`,
  `label_leader`, `label_box` and `label_dropped` (in the sheet's own projection) with the VRP layers to
  `build/sheet/<name>_edges.gpkg`, and `<name>_labels.json` (counts, dropped names, tier 1 overlaps, map size).
  Review squares (`chart_sheet`) are untouched: they use the aero build's VRPs and QGIS labels.
- QGIS draws pinned labels (position, Left/Bottom alignment, colour from the data). `python3 -m
  airmap.labels.check_pdf <sheet>` reads the PDF back: all printed text lies inside its box to 0.3 mm, but a few
  names (4 on Solent, 10 on Farnborough) were not found among the PDF's text spans; the audit says QGIS dropped none.
- Audit after (Solent): pinned labels 156 placed, 0 dropped; `cas_label_line` back to its baseline (330/5) only
  once the strip weight was raised from 2 to 8 (QGIS airspace names treat pinned labels as obstacles); site
  figures still 1 placed and 2 dropped (unchanged, step 6d for sites). Dropped by the placer on Solent: three
  towns (EMSWORTH, SHANKLIN, SANDOWN) and 13 villages (the QGIS baseline dropped 14 villages).
- Aerodrome names are tier 1 and give way to nothing; a town takes the next free position. Leader lines only for
  VRPs (organiser).
- Found while doing it: the sheet's edges could be built for a different map height than the layout used (the
  warnings list changed between attempts). `render/sheet.py` now repeats until the list is the same (up to 3 builds).
- Known: the VRP box at WEST MEON CROSS ROADS sits under the QGIS-placed FARNBOROUGH CTA name on the Solent sheet
  (the airspace names are still QGIS's; 6e removes this). CHRISTCHURCH over the CHRISTCHURCH BAY sea name: 6b/6f.
- **Not done:** 6b water names, 6d sites, obstacles and landmark words, 6e airspace names, 6f large waters and
  spot heights, 7 tier 4 around the build's labels, 8 report and warning of tier 1 overlaps on the sheet, 9 QGIS
  Desktop layer group and docs/QGIS.md, 10 tidy (the estimates, `place_over_water`, `sheet_edges` placement),
  11 web regions. Graticule figures are not yet hard limits.

**Step 6e done (airspace names), 2026-12-06. Built, not reviewed.** `labels.placed_by_build` now reads
`[vrp, town, aerodrome, airspace]`.

- Names along edges are chosen by the placer: for each line of `cas_label_line` cut to the page, a stretch as long
  as the measured HTML text plus 4% (`measure.html_mm`, QGIS's document metrics), with no turn over 20° within
  1.5 mm, and a name about every `air.cas.label_every_mm`. The first name on the longest line of each airspace is
  tier 1, repeats tier 2. QGIS draws each as curved text on exactly that stretch (`label_line`).
- Names inside: any airspace region (`cas_region`) showing 150 mm² or more of the page with no placed name on its
  edge gets one inside it (tier 1, one line or two); regions of 60 to 150 mm² get one if there is room (tier 2).
  The page is placed again until no more are needed (`run._airspace`). Airspace stacked on a control zone is a
  tier 3 name inside the zone. What still has no name is listed on the sheet as before (Farnborough test sheet:
  CTA 3 and CTA 2, two warnings where there were three).
- P/R/D (ident and upper limit), TMZ, RMZ and MATZ names are tier 1 area labels too (`kinds.zone_labels`).
- With this the West Meon VRP box and the TMZ name no longer land on an airspace name on the Solent sheet.
- A candidate may now be a chain of boxes (`Candidate.parts`) with the stretch of line (`geom`); labels may carry their
  own cost weights (edge names count airspace edges at 2 and ignore the strip, which is their own).
- Old code kept for an empty `placed_by_build`: `sheet_edges.inner_names`, `above_names`, `unnamed`, `render/label_check.py`.
  They go in step 10.
- Not done in 6e: the check that QGIS drew every stretch (audit: `label line` 0 dropped on both sheets, but its
  counts are of curved pieces, not names); steep-line direction is still `bands.orient`.

**Step 6d done (sites, obstacles, landmark words), 2026-12-06. Built, not reviewed.** `labels.placed_by_build` now
reads `[vrp, town, aerodrome, airspace, site, obstacle, landmark]`.

- Sites (`kinds.site_labels`): the winch figure, `G` and its figure at an aerodrome, a hang-glider height and
  T/U marks are tier 1; a glider site's name is a separate tier 2 label (tier 1 for a site of an unknown kind). Figures
  stand on the bottom of the ring first, then round it; names go round the outside of the ring, or inside it.
  The two site figures QGIS dropped on the Solent sheet (`550 /2.6`, `T`) are now printed.
- Obstacle figures (`kinds.obstacle_labels`): tier 1, above the symbol, then slightly to each side, beside it, below.
  An obstacle without a height is still not drawn or labelled (fix 9).
- Landmark words (Power Station, Racecourse, ...): tier 2 round the symbol.
- A site's hard box is now its marker only; its ring counts as cost, so other labels may stand inside it.
- Solent sheet: audit shows no `site` or `obstacle` label left to QGIS; the PDF check finds each pinned label inside its box.
  Farnborough: tier 1 overlaps 0; still two airspace regions unnamed (as 6e).
- Seen: the figures "565 (453)" print over "Southampton Water" (QGIS-placed water name): 6b.
- Not done in 6d: obstacle figure positions for wind-farm groups were not looked at (no farm on either test sheet).

**Steps 6b and 6f done (bay, estuary, lake and large-water names; spot heights), 2026-12-06. Built, not reviewed.**
`labels.placed_by_build` is now `[vrp, town, aerodrome, airspace, site, obstacle, landmark, water, spot]`.

- The ground build (`candidates.candidate_d`) writes a new layer `water_anchor` (name, kind bay or lake, the point where
  the water is) beside the old `water_name`. **A ground map built before this has no such layer: the sheet stops with a
  message asking for a rebuild** (`airmap sheet`; the Solent and Farnborough maps were rebuilt). The placer no longer
  needs the aero data to place water names (the old `place_over_water` is kept for sheets without `water`; step 10).
- Bays and estuaries are tier 2, lakes tier 3 (`kinds.water_labels`): rings round the point out to `labels.reach.water`
  (10 mm, the old 2.5 km), box at most the larger dry share of `rules.bay_names.dry_share_tried` on land, the line to it
  crossing at most `max_overland_m` of land, nearer its own water than any other's. The land costs `labels.weights.land`.
  Colwell Bay, Totland Bay, Alum Bay, Compton Bay and Thorness Bay are on the Solent sheet now; 27 of 42 are placed
  (15 dropped, all listed in `label_dropped`); before, QGIS dropped 13 of the 35 the ground build placed.
- Large waters (`kinds.sea_labels`, tier 2): QGIS draws the name on exactly the stretch of the water's line the placer
  chose, with the build's letter spacing. The stretch is the measured lettering (`measure.sea_width_mm`) times 1.15
  (`SEA_ALLOWANCE`; at 1.04 QGIS dropped THE SOLENT and POOLE BAY), may slide along the line, and is priced by a box for
  each letter only, so other names may stand between spaced letters. A stretch that turns more than 25 degrees between
  letters costs 50 more. THE SOLENT, POOLE BAY and CHRISTCHURCH BAY are all printed.
- Spot heights (`kinds.spot_labels`, tier 3): the figure east of the dot first, then round it.
- `label_line` is now styled by rule (`kind`): airspace edge or large water.
- Seen on Solent: the P of POOLE BAY is under the graticule figure 50°40'N (graticule figures are not yet hard limits).
- Not done in 6b/6f: contour figures stay with QGIS (tier 4, step 7); rivers likewise.

**Graticule figures as hard limits and step 8 done (2026-12-06). Built, not reviewed.** `labels/graticule.py` works out
the box of each figure the layout prints (latitudes inside the left edge, longitudes inside top and bottom) and
`run.place_page` treats them as fixed boxes. Side effect on Solent: the large-water name POOLE BAY, which only fitted
under the 50°40'N figure, is now dropped (listed in `label_dropped`). `sheet_edges.tier1_problems` turns a tier 1 label
that is dropped or overlaps (airspace names excluded: `unnamed` reports them) into a red sheet warning; none on Solent,
the Farnborough sheet's two are airspace. Tests: `tests/test_label_warnings.py`. Not checked: the figure boxes against
the PDF's text spans (the Solent print shows no label on a figure).

**Step 7 done by finding it needs no change (2026-12-06).** QGIS already keeps road numbers, river names and contour
figures off the pinned labels. Making `label_box` an obstacle as well (`PolygonWhole`, factor 2, as `keep_clear`) was tried
on Solent and made things worse: river names dropped 80 to 163, road numbers 0 to 2 (A3056, M27); reverted. The check is
`airmap.labels.check_pdf`, which now also lists upright printed text that partly covers a placed label's box (turned text
is skipped: its PDF box is too large). Solent: one, a junction figure "9" at the edge of an airspace-name box.

**Step 9 done (2026-12-06).** The saved sheet project has the group "Labels (placed by the build)" (`draw.group_layers`):
`label point`, `label line`, `label leader` on; `label box` and `label dropped` (new, red text, never printed) off. Checked by
reading the saved `.qgs`; the PDF text holds no dropped names. docs/QGIS.md and HOW_IT_WORKS section 7 updated. Dragging
a label by hand is still not tried.

**Step 11 done (2026-12-06). Built, not reviewed.** `airmap tiles` calls `sheet_edges.build` for the whole area (no keep-clear
zone, no graticule figures), so the names are placed and drawn pinned: no join between render blocks can cut one (blocks only
cut the pictures). An area wider than `labels.web_block_mm` (600 mm, 150 km at 1:250,000) is placed in blocks
(`sheet_edges.build_blocks`, `blocks_of`): frames of about that size that reach `labels.web_overlap_mm` (60 mm) into each
neighbour; each block places only the features in its own part (`place_page(owns=...)`: the anchor of the label), holds the
boxes of the earlier blocks' labels fixed, and the results are written as one set of layers in the whole area's projection
(`BlockArea` moves the projection's origin to the block's centre; `write.collect` shifts the rows back). Label ids carry the
block number. Checked on Solent (392 tiles, zoom 8 to 12) with the block size lowered to 250 mm (six blocks) and at 600 mm
(one): the same 5 tier 1 airspace names dropped in both, VRPs 23/23, towns, aerodromes and obstacles the same; villages 296
and 301 placed; a crop across a join shows no cut or doubled name. **Not checked:** a really national area (the cost, and
Transverse Mercator's scale error 5 degrees from its centre: about 0.4%, with names sized for the projection's scale), and
the tiles' memory use. Solent tile step took 6 s, the ground build 10 min.

**Step 10 done in part (2026-12-06).** Gone: `sheet_edges` placement (`fit_vrps`, `inner_names`, `above_names`, `unnamed`,
`room_for`, `name_missing`, the `NAME_CHAR_MM` estimates), `render/label_check.py`, the `cas_label_inner` layer and style,
and their tests. A sheet now needs `vrp`, `town` and `airspace` in `labels.placed_by_build` and stops with a message
otherwise. The Solent sheet is pixel-identical (100 dpi) and its labels json is byte-identical. **Kept, because the review
squares (`chart_sheet`, QGIS labels, the aero build's VRP boxes) still use them:** `aero/vrp_place.py` (also used by the
placer for candidates and wrapping), `place_over_water`, the `char_mm`/`line_mm` settings, and the `placed_by_build`
switch itself (it also decides which labels the styles draw). They go when the review squares use the placer.

**Review squares on the placer, 2026-12-06. Built, not reviewed.** `chart_sheet.placed_layers` runs the sheet placer for a
square (no graticule figures, no check line) and draws its labels pinned, with the group "Labels (placed by the build)" in
the saved `.qgs`. The ground maps of all eight squares were rebuilt (`compare-build --cand D --cand L --skip-terrain`, they
lacked `water_anchor`), and all eight PDFs and `build/chart/<square>_labels.json` redrawn. The placer's problems are
printed in red on the review page: Bristol lists four overlapping obstacle figures (the cluster near Avonmouth) and the
unnamed thin strips BRISTOL CTA 2 and 3; the other seven squares report none. The scan stays the only raster in the PDF.
With `labels.placed_by_build` empty a review square is drawn with QGIS labels as before (a sheet no longer can).
Not done of step 10: `place_over_water` and the aero build's own VRP box placement (`vrp_place.place`) are now used only by
that empty-list fallback; they can go when the organiser says the fallback is not wanted.

**The QGIS-label fallback is removed (organiser's decision, 2026-12-06).** Gone: the setting `labels.placed_by_build` (the placer
places every kind: `labels.run.KINDS`), every renderer branch that drew a name with QGIS's own placer (towns, water, spot
heights, landmark words, airspace names, aerodrome and site names, obstacle figures; the obstacle, aerodrome and site layers keep
an invisible label that still keeps other labels off the symbol), `place_over_water`, `vrp_boxes`, `obstacle_boxes`,
`landmark_boxes`, `cas_label_strips` and the ground build's `water_name` layer (the ground build no longer reads the aero build),
the aero build's VRP box placement and `vrp_leader` layer (the `vrp` layer is now name, aerodrome, named; `vrp_place.py` keeps the
wrapping, the positions tried and `at_own_aerodrome`), the estimate settings `air.vrp.char_mm`, `air.vrp.line_height_mm`,
`ground.water_name.char_mm`/`line_mm`, `air.cas.label_strip_mm`, `rules.bay_names.reach_m`, and the tests of the removed code.
Checked: `aero-build` still gives only the two coast warnings; the Solent sheet is pixel-identical (100 dpi) with a byte-identical
labels json; the eight review squares' labels jsons are byte-identical; tiles redrawn; 231 tests pass. **Side effect:** the
older comparison programs (`compare_sheet`, `aero_sheet`, candidates A to C) now draw no names for the kinds above; they are
due for removal (HANDOVER, Tidy).

**What is left, for the next session (a national tile build to try, and what was found):**
- Move a label by hand on a pinned GeoPackage layer in QGIS Desktop: not tried.
- A national tile build (ground map in blocks first; HANDOVER).
- The older comparison programs: remove (candidates B and C are removed) (they draw no names now).
- Timing: the placer takes about 3 s on Solent and 8 s on Farnborough (A4), well inside the 60 s budget; A3 not tried.

## 12. What is left (2026-12-06)

Steps 0 to 11 are built and the QGIS-label fallback is gone, so the design is implemented. Open, none of it blocking:
- **Organiser's review** of everything under section 11 ("built, not reviewed"): look at the Solent and Farnborough sheets and the Bristol and Isle of Wight squares against the assertions in 7.3.
- **Not tried:** moving a pinned label by hand in QGIS Desktop (5.3, 9.5); a really national tile build (cost, 0.4% scale error far from the projection centre, memory); an A3 sheet's placer time (A4: 3 s Solent, 8 s Farnborough, budget 60 s); whether the PDF check finds the few names it could not match among the text spans (4 on Solent, 10 on Farnborough); the figure boxes of the graticule against the PDF text.
- **Tidy:** candidates B and C are removed. The older sheet programs (`compare_sheet`, `aero_sheet`) draw no names now and are due for removal (HANDOVER).
- Section 10's HTML-measurement claim is checked (6e); the cost-weight claim holds on the examples seen, to be confirmed in review.
