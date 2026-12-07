# Task B, second run: findings (2026-12-07)

Reviewed: the tag `task-b-2` (f85f303), for safety only, as [TASK_B_RUN2.md](TASK_B_RUN2.md) asks.
Nothing was fixed. The damaged copies and scripts are in `build/scratch/review2/` (gitignored):
`dmg.py MODE SRC DST` makes a damaged copy, `fullbuild.py OUT key=PATH` runs `build.run()` (what
`airmap aero-build` runs) with that source swapped in and its output in `OUT`, so `build/aero/` is
left alone. Run them with
`bin/airmap --sh 'PYTHONPATH=/work:/work/build/scratch/review2:$PYTHONPATH QT_QPA_PLATFORM=offscreen python3 build/scratch/review2/<script> ...'`.
The undamaged data gives 2 warnings (RAASAY, CAPE WRATH), 194 regions and 26 hidden ATZs through
this route, as before.

**Verdict: serious findings remain (1 to 5). By the rule in TASK_B_RUN2.md, nothing is announced
yet.**

## Findings, most serious first

### 1. Arc directions: a format change reshapes 35 airspaces with no warning

The parser draws each arc from `startAngle` to `endAngle` literally (`aixm._sweep`); the direction
comes only from values such as -247.1 or 255.2. If a cycle writes the same angles in 0 to 360
(`dmg.py arcnorm`: 101 angles change), every arc that relied on that goes the other way round.
Its ends still meet the neighbouring vertices, so the 300 m end check (`_snap`) does not fire.

Result through the full build: **no warning beyond the usual two.** 35 airspaces change shape:
SOLENT CTA 1 from 19 to 670 km², SOLENT CTA 5 from 48 to 1,125 km², BIRMINGHAM CTR from 582 to
57 km², MORAY CTA 1, ISLE OF MAN CTR, HOLBEACH and BULFORD among them. The swollen CAS newly hides
the BLACKBUSHE, MANCHESTER/BARTON and REDHILL ATZs. The CAS regions go from 194 to 191.

Part of the same fault: an invalid ring is "repaired" by keeping its largest part
(`aixm.polygon`), which is listed only in `report.md`, never as a warning. In this run BIRMINGHAM CTA 8
lost 245 km² (12 parts), ISLE OF MAN CTR 52 km² (55 parts), WEMBURY 22 km², BULFORD 26 km².

Reproduce: `dmg.py arcnorm <AIXM> a_arcnorm.xml`, then `fullbuild.py out/arcnorm aixm=a_arcnorm.xml`;
`cmp.py` compares the shapes with `out/base`.

`sanity.py` does not see it: it checks counts and the outer box only.

### 2. Every wind-farm turbine gets a height figure (placer regression)

`kinds.obstacle_labels` labels every obstacle on the page. The old QGIS rule labelled only a
farm's highest turbine (`farm = 0 OR farm_top`), and the placer does not apply it. PLAN 7.5
(round 1) still says "in any farm only the highest turbine is labelled".

A4 page centred on Whitelee (55.674, -4.277), placer only (`farm.py`, `farm2.py`):
- 692 obstacle figures, all tier 1. 604 of them belong to turbines whose symbol is hidden inside
  the major farm's area, so they are figures with no symbol.
- 515 figures overlap other text. 134 tier 1 labels were placed over a symbol by the solver's
  relaxation, which gives no warning (finding 10). R515/2.0 overlaps.
- **522 sheet warnings** would be printed. Page 2 holds about 64 (finding 6).

The Solent and Farnborough sheets have no large farms, so this has not been seen. Any sheet in
the Scottish or Welsh hills would show it.

### 3. QGIS can drop an airspace name the placer placed, with no warning: it happened on the Solent sheet

Airspace names along a boundary are drawn by QGIS as curved text on the stretch the placer
chose (`draw.style_lines`). If QGIS cannot fit the text there, it draws nothing. Nothing checks
for this. The fix 8 read-back (`render/label_check.py`) was removed when the placer came in, and
`labels/check_pdf.py` checks point labels only.

On the current `build/sheet/solent.pdf`, built from the tagged code at 23:19:46 (the tag commit
is 23:19:56), the airspace name `CTA E 4500'-5500'` (label `e19_13_0`, tier 1, a 27 mm stretch) is
missing. It is the only label with those limits on the sheet. The placer counts it as placed
(`solent_labels.json`: no tier 1 dropped), so the sheet gives no warning.

Reproduce: `bin/airmap --sh "python3 -m airmap.labels.audit build/sheet/solent.qgs"` reports
`label line ... dropped 1 ["CTA  E  4500'-5500'"]`; `pdftotext build/sheet/solent.pdf - | grep -c "4500'-5500'"`
gives 0 (`2000'-5500'` gives 3, so curved text is extractable). `check_pdf solent` reports nothing
about it. The Farnborough sheet's audit shows no dropped line label.

HOW_IT_WORKS section 4 still says an airspace name QGIS did not place is named inside or warned.
That is no longer true.

### 4. Swapped or misread limits are drawn wrong, or removed, with no warning

The parser accepts any limit whose unit is FT or FL and whose reference is SFC, MSL or STD. It
does not check that the base is below the top, or that the unit fits the reference.

- **Base and top exchanged** (`dmg.py limswap`, LONDON TMA 1 to FL195 base, 2500 ft top): LONDON
  TMA 1 is **not drawn** (`within_chart_limit` sees an FL195 base). No warning; 193 regions.
- **FL written as FT** (`dmg.py ftfl`, BRISTOL CTR top `105 FT`): drawn and labelled
  "D SFC-105'", no warning. The BRISTOL ATZ is no longer hidden.

In the 2026-11-26 data no drawn airspace has its base at or above its top, so a check would
cost nothing.

### 5. Obstacle values can be wrong in bulk with no warning

`sanity.py` counts obstacles and checks their positions, not their values. Each of these runs
through the full build with no warning beyond the usual two:
- **Metres with a FT unit** (`dmg.py metres`): every height divided by 3.28. The tallest figure
  drops from 2944 to 897 ft, and no obstacle is "high" (13 before).
- **Elevation and height exchanged** (`dmg.py elevagl`): figures print the wrong way round, and
  140 obstacles become "high" (1000 ft AGL or more).
- **Lighting flag spelt `Y`** (`dmg.py lit`): all 1,661 lit obstacles are drawn unlit.

In the 2026-11-26 data only 5 obstacles have a height above ground greater than their elevation,
all near sea level. A check of height against elevation, and of the median height, would cost
nothing.

### 6. Warnings are lost when there are many

- **Page 2 holds about 64 lines** (`clip.py`): with 150 warnings, items 1 to 64 are printed and
  65 to 150 are cut off by the label frame without notice. The count ("150 items") is still printed.
  `sheet.warnings_page` makes one label item and no page 3. Fix 4 asked for page 2 to list them all.
  It takes finding 2, or a format change like `a_nm.xml` (342 warnings), to fill it.
- **Review squares** have no page 2: warnings and notes share one fixed text box
  (`chart_sheet.page`), which clips the same way (by reading; same QGIS item).

### 7. The sheet's AIRAC date is not the aero build's

`sheet.data_dates` and `tiles.notices` take the AIRAC date from `data/manifest.json` when the
sheet is drawn. The aero build records its own sources in `report.json` (`sources`), but nothing
compares the two. After `airmap fetch` of a new cycle without `airmap aero-build`, a sheet or tile
set prints the new cycle's date and no OUT OF DATE notice over the old cycle's airspace. The
`sheet` command does not run the aero build ("after aero-build" is only in its help).

Reproduce: fetch the next cycle (or edit `nats_aip.effective` in a copy of the manifest and point
`sheet.MANIFEST` at it), skip `aero-build`, and run `airmap sheet`.

### 8. Web map: the placer's warnings never reach the viewer

- `tiles.draw` only **logs** `edges.label_problems` (dropped or overlapping tier 1 labels) and
  ignores `edges.unnamed`. `notices()` is built before the labels are placed. The viewer shows
  only the aero build's warnings. With finding 2, a tile set over a wind farm would have hundreds
  of overlapping figures and no warning.
- "INCOMPLETE MAP" is put first in the warnings list, which sits inside the closed "Notices"
  panel. The status line shows only "WARNING: n items …", and `n` counts the INCOMPLETE line and
  the "others" line as items.
- A bare tile address, or the TileJSON at `/airmap.json`, carries no warnings and no OUT OF DATE.
  The TileJSON's name and description do say "not for navigation" and give the AIRAC date.
  `deploy/README.md` says this; the viewer still publishes the address for QGIS.

### 9. Site cable altitude lost in two ways

- **An unknown site kind with a winch prints no cable altitude.** `s3.html` (first run: "BOGNOR REGIS
  GLIDING SITE ... (W)") builds with `winch_label` `/2.6`. `kinds.site_labels` gives an unknown
  site its name only, so the sheet prints "BOGNOR REGIS GLIDING SITE" and no "/2.6". The warning
  says only "drawn as an unknown site". (`unk.py`.)
- **"HANG GLIDER" with a space** (`dmg.py hangspace`, Limerstone Down): `GLIDER SITE` matches first,
  so the site becomes an ordinary glider site with no winch marker. It gets a G symbol and no
  "/2.6". The only warning is the source-wide site-count line, which does not name the site and
  does not start INCOMPLETE SHEET.

### 10. Tier 1 labels placed by breaking a hard limit are not warned

When no position of a tier 1 label is free, `solve.price` relaxes the limits: "over a symbol",
then "off the frame", then "anywhere". The label is placed, with a note on the candidate, and
`sheet_edges.tier1_problems` reports only labels not placed or overlapping text. A figure over a
symbol hides the symbol under its halo, and a label "off the frame" is cut. Whitelee: 134 placed
"over a symbol". None were "off the frame" in the cases tried.

### 11. The map height can differ from the height the labels were placed for (by reading)

`sheet.render` places labels for a map height that leaves room for the warnings it found. Then
`layout_page` works out the height again from the last warnings found. They differ when:
- the second placement finds no problem after the first found some (`found` is empty, so
  `extra = []`), or
- the third placement finds different problems from the second.

In either case the printed map is a few millimetres taller or shorter than the placed one. A taller
map has strips at the top and bottom where nothing was labelled (an obstacle or aerodrome there gets
no figure or name, and no warning). A shorter map cuts labels at the frame. Not reproduced: it needs
a problem that comes or goes as the map changes height by a few mm.

### 12. VRPs have no position check

`build._vrps` keeps any VRP not in the Northern Ireland, Isle of Man or Channel Islands boxes;
`sanity.Extent` is not used for VRPs. With the CSV's latitude and longitude columns exchanged
(`dmg.py vrpswap`), all VRPs land at about 51°E, 1°S and leave every sheet. The only sign is the
count line "VRPs: 404, checked: 368", which is source-wide and does not start INCOMPLETE SHEET.
HOW_IT_WORKS section 4 says a swapped axis order stops the build.

### 13. INCOMPLETE SHEET does not cover everything missing

The header appears only for "NOT DRAWN" or "SHAPE … WRONG". These say something is missing and do
not trigger it:
- tier 1 labels not printed (`'…' is not printed on this sheet`);
- airspace without a name ("limits not printed on this sheet");
- count differences (obstacles, VRPs, sites);
- the MATZ row count;
- "outline drawn without the hole" (interior ring).
Findings 1, 3 and 10 give no warning at all.

### 14. The label checks check less than they appear to

- `check_pdf.check` looks only at `label_point`. It matches only the first line of each text, so
  the obstacle's "(AGL)", an aerodrome's ICAO code and elevation, and an airspace's limits are
  never checked. It accepts any span with the same text within 3 mm, so two turbines' "1576"
  can match each other. The build does not run it.
- The names it "could not match" (Blackfield, Ampfield, Shalfleet on Solent; Byfleet, Effingham,
  Binfield … on Farnborough) all contain fi, fl or ff. It looks like the PDF's ligatures, not
  missing text. The check is blind to such names.
- `audit` is the only check that found finding 3. It is run by hand.

### 15. Minor

- `reference/coast_checked.yaml` matches on name, note and path length (±200 m). It records neither
  the chord nor its end points, so a moved vertex whose coast path is about the same length still
  matches. It is empty today.
- `Issues.add` merges problems of items with the same name and source. Bad obstacles with no name
  are all "unnamed": one line with the union of their places and no count.
- Obstacle groups print the figures of the member with the highest elevation. A member with a
  greater height above ground but a lower elevation would not be printed. There is no such case in
  today's data (checked: none 50 ft or more).
- Label rules (`draw.style_points`, `style_lines`) have no ELSE rule. Every style in use has a rule today.
- `gio.read` skips features with no geometry silently. Spot heights and landmark words are left
  out silently when `terrain.gpkg` or `landmarks.gpkg` is missing (`run.place_page`).
- In `run._airspace`, regions found unnamed on the fifth pass are priced but never placed. They
  are still warned as unnamed if 150 mm² or more.

## Claims in PLAN.md and HOW_IT_WORKS.md section 4 that are untrue

- PLAN 7.5, round 1: "in any farm only the highest turbine is labelled" (finding 2).
- PLAN 7.5, fix 8: the sheet "reads back the placed labels (`airmap/render/label_check.py`) …
  draws again". That file is gone and there is no read-back (finding 3).
- HOW_IT_WORKS 4, table: "An airspace name QGIS did not place on a sheet: named inside … if not,
  'limits not printed'" (finding 3).
- HOW_IT_WORKS 4: "with what does not fit on page 2 of the PDF". Page 2 clips (finding 6).
- HOW_IT_WORKS 4: the build stops for "over 1% of its items outside the box (swapped latitude and
  longitude)". This is not true for VRPs (finding 12).
- HOW_IT_WORKS 4, table: "A sporting site of a kind not known: drawn as a magenta ring with a '?'
  and its name". True, but its cable altitude is not printed (finding 9).
- PLAN 7.5, fix 4: "Tiles and the web viewer filter the same way". True for the build's warnings,
  but the placer's warnings never reach the viewer (finding 8).

## Looked at and found sound

- **Fix 1** (`a2.xml`, LTMA 3 base in M): drawn as unknown; the Stansted regions are kept (191
  regions); warned.
- **Fix 2** through the full build: `o_swap.xml` stops (10015 of 10015 outside), `o_ns.xml` stops
  (0 obstacles), `a_ns.xml` stops (0 CAS). A half-finished build cannot make a sheet: `aero.gpkg`
  is deleted at the start, and `Panels.add` raises on a missing layer.
- **Fix 3** (`a3`, `a4`, Southampton CTR class G / none): unknown area, warned, ATZ shown. Every
  layer in `RULE_LAYERS` ends in an ELSE rule; `test_style_rules` passes.
- **Fix 4**: one issue per item; places and the 10 km pad (2 km obstacles, 5 km sites, 40 km
  MATZ); source-wide issues go on every sheet; "others" counted. `a_nm.xml`: 342 warnings, each
  with its place.
- **Fix 5**: header rows only if `<th>` or column numbers; a shifted column fails the row loudly.
- **Fix 6**: `s1.html` "(WINCH)" is a winch with a warning; `s3.html` is drawn as unknown (but see
  finding 9).
- **Fix 7**: RAASAY and CAPE WRATH warn; the tolerance is as documented.
- **Fix 9**: `o_nil.xml` gives one obstacle not drawn and named, and a count line.
- AIXM: unknown limit units become "?" and unknown areas; a missing base is drawn; an unmapped
  type is drawn unknown; a namespace change stops the build.
- Obstacle grouping: highest member kept, lit if any member is lit, "high" kept; no understated
  heights today.
- Graticule figure boxes use the layout's 30' format; obstacle figures are not drawn twice
  (QGIS's obstacle label is invisible).
- The solver never silently drops a tier 1 label: a label is either placed, overlapping (warned)
  or dropped (warned), except as in findings 3 and 10.
- All 239 tests pass at the tag.
