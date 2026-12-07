> Archived 2026-12-07: all 13 fixes built (fixes 10 to 13 in one commit); results in PLAN 7.5 "Safety fixes 2". Third task B run still to be done ([docs/TASK_B_RUN3.md](../TASK_B_RUN3.md)). Kept as the record of what each fix was meant to do.

# Safety fixes from the second task B run

Status: planned 2026-12-07, not started. The findings are in
[TASK_B_RUN2_FINDINGS.md](../TASK_B_RUN2_FINDINGS.md) ("finding N" below). Each fix says what is
wrong, what to change, the cautious behaviour, the tests and how to check it. Build them in a new
session, in the order below, one commit per fix.

## Before you start

- Read PLAN.md 2.4, 5.6 and 7.5 (from "Safety fixes" on), docs/HOW_IT_WORKS.md section 4,
  docs/archive/SAFETY_FIXES.md (the first plan: its rules still hold) and the findings file.
- The standing rules: **warn, do not stop** for an item that is not understood; **never
  silently**; a whole source that cannot be used **stops** the build. "Cautious" means: show more
  and warn. Never let something not understood remove or change something that was understood.
- Commands run in the toolchain container: `bin/airmap aero-build`, and anything else with
  `bin/airmap --sh "<command>"`. The whole test suite:
  `bin/airmap --sh "QT_QPA_PLATFORM=offscreen python3 -m pytest -q tests"` (239 pass at the tag
  `task-b-2`). Run it before each commit.
- One commit per fix, staging only the files you changed (`git add <files>`, never `-A`).
  End each commit message with the attribution line the session gives you.
- Tests in the style of `tests/test_issues.py`: change a real parsed feature in memory
  (`_with(...)`, monkeypatched `aixm.parse`), not a damaged file. Label tests in the style of
  `tests/test_labels_kinds.py` (a `FakePage`, rows of attributes and points in mm) and
  `tests/test_label_warnings.py`. Tests that need QGIS take the `qgis_app` fixture
  (`tests/conftest.py`).
- **Damaged copies** for the checks are in `build/scratch/review2/` (gitignored). `dmg.py MODE SRC
  DST` makes one (modes: `limswap`, `arcnorm`, `ftfl`, `lit`, `metres`, `elevagl`, `vrpswap`,
  `hangspace`). `fullbuild.py OUT key=PATH` (keys `aixm`, `obs`, `enr22`, `enr55`, `vrp`) runs
  `build.run()`, which is what `aero-build` runs, with that source swapped. It writes to OUT, so
  `build/aero/` is not touched. Run them with
  `bin/airmap --sh 'PYTHONPATH=/work:/work/build/scratch/review2:$PYTHONPATH QT_QPA_PLATFORM=offscreen python3 build/scratch/review2/fullbuild.py build/scratch/review2/out/<name> aixm=build/scratch/review2/a_arcnorm.xml'`.
  The first run's copies are in `build/scratch/review/`. If any have gone, re-make them as the
  findings file describes. The sources: AIXM
  `data/src/nats/EG_AIP_DS_20261126_XML/EG_AIP_DS_FULL_20261126.xml`; obstacles
  `data/src/nats/EG_OBS_DS_AREA1_FULL_20261126_XML/EG_OBS_DS_AREA1_FULL_20261126.xml`; VRPs
  `data/src/nats/EG_VRP_DS_AREA1_FULL_20260903_CSV/EG_VRP_DS_AREA1_FULL_20260903.csv`; ENR 5.5
  `data/cache/nats/aip_html/2026-11-26-AIRAC/EG-ENR-5.5-en-GB.html`.
- **Invariant**, to check after every fix that touches the aero build: the undamaged 2026-11-26
  data gives exactly two warnings (RAASAY, CAPE WRATH), 194 CAS regions and 26 hidden ATZs
  (`fullbuild.py build/scratch/review2/out/base`, or `bin/airmap aero-build`). The thresholds below
  were chosen so that the 2026-11-26 data raises none of the new warnings. If a new check fires on
  it, stop and report it; do not loosen the check until it is quiet.
- Points marked **Organiser** are choices to confirm. Build the stated default and list the
  question in HANDOVER.md; do not wait.
- Do not fix anything else you notice. Note it in HANDOVER.md.

## Order

1 changes what is printed on every wind-farm sheet and changes the warning counts the later
fixes test, so it comes first. 2 to 6 are checks on the sources. 7 to 10 are the way to the
page. 11 and 12 are dates and the web. 13 is small fixes.

---

## Fix 1. Only the highest turbine of a wind farm carries figures (finding 2)

**Problem.** `kinds.obstacle_labels` (`airmap/labels/kinds.py`) makes a tier 1 label for every
obstacle on the page. The old QGIS rule labelled only `"farm" = 0 OR "farm_top"`, and PLAN 7.5
(round 1) says so. Over Whitelee (55.674, -4.277) an A4 page gets 692 figures, 604 of them for
turbines whose symbol is hidden in the farm's area, 515 overlapping, and 522 sheet warnings.

**Change.** In `obstacle_labels`, skip a row whose `farm` is not 0 and whose `farm_top` is false.
Keep every other obstacle. The top turbine's figures are its own (`elev_ft`, `agl_ft`), as
before. `wind_farms` sets `farm_top` on the turbine with the highest elevation, which is the
highest AMSL point of the farm.

**Tests.** Three turbine rows with `farm` 3 and one with `farm_top`, plus a mast with `farm` 0:
two labels (the top turbine and the mast). A turbine in no farm (`farm` 0) is labelled.

**Check.** `build/scratch/review2/farm.py` and `farm2.py`: obstacle labels near Whitelee drop
from 692 to the number of non-turbine obstacles plus one per farm; tier 1 problems drop from 522
to a handful. Record both numbers in the commit message.

## Fix 2. A changed shape warns (finding 1)

**Problem.** An arc's direction comes only from how its angles are written (`aixm._sweep` sweeps
`end - start` literally; 33 of the 240 arcs drawn in 2026-11-26 sweep more than 180°). Written
0 to 360 (`dmg.py arcnorm`), 35 airspaces change shape with no warning, and three more ATZs are
hidden. Also, `aixm.polygon` repairs an invalid ring by keeping its largest part and records the
loss only in the report (BIRMINGHAM CTA 8 lost 245 km²). On the 2026-11-26 data the only repair is
SHOEBURYNESS, 0.005 km².

**Change.**
- **2a. Repairs warn.** In `build.airspace_layer`, after `aixm.polygon`, if the repair dropped
  0.05 km² or more (`repairs[-1]` was appended for this airspace), add to `local`: problem
  `"outline crosses itself; <n> parts, <km2> km² left out"`, effect
  `"drawn as its largest part: SHAPE MAY BE WRONG"`. Pass the area lost back from
  `aixm.polygon` (e.g. return it, or read the entry it appended) rather than matching by name.
- **2b. Area against the checked cycle.** New file `reference/airspace_areas.json`:
  `{"checked": "2026-11-26", "areas": {<uuid>: {"name": ..., "km2": ...}}}`, for every airspace
  row the build draws (every row of the `airspace` layer). The `uuid` is unique per volume in
  2026-11-26 (938 drawn-kind volumes, none repeated). Write it with a new command
  `python3 -m airmap.aero.shapes record`, which runs `airspace_layer` and writes the file. In
  `airspace_layer`, for each row drawn: if its uuid is in the file and its geodesic area
  (`aixm.geodesic_area_km2`) differs by more than 2% **and** more than 0.5 km², add to `local`:
  problem `"area <now> km², <then> km² in the cycle checked on <checked>"`, effect
  `"SHAPE MAY BE WRONG: compare with the AIP"`. Its place is the union of the old and new bounds
  if you keep the old bounds in the file (do: store `bbox` too). A uuid not in the file gives no
  item warning. Instead, count them, and if there are any, give one source-wide warning:
  `"<n> airspaces not in the cycle checked on <checked>"`, effect `"drawn; compare with the AIP"`.
- **2c. Long arcs count.** In `sanity.EXPECTED` add `"arcs sweeping over 180°": 33` (count over
  airspaces whose layer is not None), counted in `airspace_layer`. A difference warns source-wide,
  like the other counts. Do **not** let it stop the build (`counts` raises under 50%): give it its
  own warn-only path.
- The file is re-recorded when a new cycle has been checked, like `EXPECTED` (say so in
  HOW_IT_WORKS section 4 and in the file's own comment).

**Organiser.** The 2% / 0.5 km² threshold. Coast-fixed airspace also moves with new OS coastline
data; 2% is meant to absorb that. Also that a cycle's real changes warn on every sheet that
reaches them until the file is re-recorded, as with counts (default: yes).

**Tests.** A real airspace with one arc's `end` normalised (`end % 360`; LEE-ON-SOLENT ATZ has
20.6 → -247.1) gives an issue whose effect has "SHAPE MAY BE WRONG". The same airspace untouched
gives none. A ring made to cross itself with a large lost part warns; SHOEBURYNESS does not. An
airspace with a uuid not in the file gives the source-wide line and no item line. `arcnorm` gives
the long-arc count warning.

**Check.** `fullbuild.py out/arcnorm aixm=a_arcnorm.xml` warns for the 35 changed airspaces
(SOLENT CTA 1, BIRMINGHAM CTR …), for the repairs, and with the long-arc count. The invariant holds
on the undamaged data. `sheetwarn.py`-style check: the Solent sheet's warnings start
`INCOMPLETE SHEET:`.

## Fix 3. Implausible limits warn and are drawn as unknown (finding 4)

**Problem.** `aixm._limit` accepts any FT/FL value with any of SFC/MSL/STD. A base and top
exchanged (`dmg.py limswap`, LONDON TMA 1) makes the airspace "above the chart" and it is not
drawn. FL105 written as `105 FT` (`dmg.py ftfl`) prints "D SFC-105'". No warning either way.
2026-11-26 facts: limit pairs are only (FL, STD), (FT, MSL) and (FT, SFC). No drawn airspace has
its base at or above its top. No FL value is above 660 other than 999 (UNL). The lowest drawn top
is 500 ft (KENNEL FARM hang-glider site).

**Change.** New function `limits_problem(a)` in `airmap/aero/select.py`. It returns a text, or
None, for:
- the unit and reference do not go together (FL needs STD; FT needs MSL or SFC);
- an FL value above 660 other than 999;
- base at or above top, comparing in feet (FL × 100), when both are understood (SFC base counts
  as 0);
- a top under 500 ft that is not a surface reference (`ref` SFC is AGL and allowed).

In `build.airspace_layer`, call it **before** `S.within_chart_limit`. If it returns a problem:
`local.add("AIXM", a.name, problem, "drawn as an unknown area: its limits do not make sense")`,
skip the chart-limit test (show it: when in doubt, shown), and give it layer `S.UNCLASSIFIED`
with the label `? <name> <lower>-<upper>`, whatever kind it was. As with fix 1 of the first plan,
it then stays out of the banding and the ATZ test.

**Tests.** SOLENT CTA 2 with lower and upper exchanged: drawn, unclassified, warned (today it
would be dropped). BRISTOL CTR with upper `Limit(105, "FT", "MSL")`: unclassified, warned,
BRISTOL ATZ not hidden by it. A limit `Limit(55, "FT", "STD")`: warned. KENNEL FARM's 500 ft AGL
top: no warning. The invariant holds.

**Check.** `fullbuild.py` with `a_limswap.xml` and `a_ftfl.xml`: one warning each, LONDON TMA 1
present in the `airspace` layer as unclassified.

## Fix 4. Obstacle values are checked (finding 5)

**Problem.** Heights in metres under an FT unit (`dmg.py metres`), elevation and height exchanged
(`elevagl`), and the lighting flag spelt `Y` (`lit`) all pass with no warning. `obstacles.feet`
also takes a missing unit as FT. 2026-11-26 facts (10,015 obstacles, cranes excluded): median
height 415 ft AGL, median elevation 846 ft, lowest height 328 ft (the dataset's floor), lit share
0.178, and none with height above ground more than 50 ft over its elevation (5 within 50 ft, all
near sea level). The only `lighted` values are YES and NO.

**Change.**
- `obstacles.feet`: a missing `uom` is an error (the item is flagged, OBSTACLE NOT DRAWN, as for
  other bad records), not FT.
- `obstacles._obstacle`: `lighted` must be YES or NO; anything else is flagged for the item, and
  the obstacle is drawn **lit** (the cautious reading: a pilot looks for the light), effect
  `"drawn lit: lighting not understood"`. Group and wind-farm logic already take "lit if any".
- An obstacle whose height above ground is more than 50 ft over its elevation: item warning,
  drawn as published, effect `"drawn as published: height and elevation may be exchanged"`.
- **Whole source** (new `sanity.values(obs)`, called in `build.run` beside the obstacle counts):
  stop the build (`SourceError`) if more than 1% of obstacles are under 300 ft AGL (metres), if
  the median height is outside 300 to 600 ft, or if more than 1% have height over elevation + 50
  (columns exchanged). Warn source-wide if the lit share is outside 0.09 to 0.36. Put these
  bounds beside `EXPECTED`, with the 2026-11-26 values in a comment.

**Organiser.** Stopping for bulk unit or column faults (default: stop; it is a whole source that
cannot be used). Drawing a not-understood lighting flag as lit (default: lit).

**Tests.** In memory, in the style of `tests/test_obstacles.py` and `tests/test_sanity.py`:
heights divided by 3.28 raise; elevation and height exchanged raise; a single obstacle with
height over elevation warns and is drawn; `lighted` "Y" is drawn lit and warned; a missing uom
is not drawn and is named.

**Check.** `fullbuild.py` with `o_metres.xml` and `o_elevagl.xml`: BUILD STOPPED. With
`o_lit.xml`: built, warnings for the lighting flag (one per obstacle is acceptable; they merge by
name), every obstacle lit. Invariant on the undamaged data.

## Fix 5. Site kinds and cable altitudes (finding 9)

**Problem.** (a) `kinds.site_labels` gives a site of unknown kind its name only. Bognor as
"GLIDING SITE … (W)" (`build/scratch/review/s3.html`) has `winch_label` `/2.6` in the build, and
the sheet prints no cable altitude. (b) `enr55.KINDS` tries `\bGLIDER SITE\b` first, so
"HANG GLIDER SITE" (with a space, `dmg.py hangspace`) is read as a glider site. It gets no
"/2.6", and the only warning is the source-wide count line.

**Change.**
- (a) In `site_labels`, for kind `unknown`, add the winch label to the name label on a second line
  when there is one ("BOGNOR REGIS GLIDING SITE\n/2.6"), tier 1 as now. Match what the old QGIS
  expression did for gliders (name, then `\n` and the winch label).
- (b) In `enr55.KINDS`, put a hang-glider pattern **before** the glider one, accepting
  `HANGGLIDER`, `HANG GLIDER`, `HANG-GLIDER` and `PARAGLIDER`
  (`r"\bHANG[\s-]?GLIDER\b|\bPARAGLIDER\b"`). Any name matching more than one kind pattern is
  flagged for the item (`"name matches more than one kind: <kinds>"`, effect
  `"drawn as <kind>: check"`), so a new wording cannot silently pick the first.

**Tests.** (a) A site row of kind unknown with `winch_label` "/2.6" gives one tier 1 label whose
text ends "/2.6". Without a winch label, the name only. (b) "LIMERSTONE DOWN HANG GLIDER SITE" is
`hang_glider` with its "/2.6". "X GLIDER SITE" is glider. A name with both "PARACHUTE" and
"GLIDER SITE" warns. The real ENR 5.5 page gives no new warnings and the same counts.

**Check.** `fullbuild.py out/hang enr55=s_hang.html`: Limerstone Down is `hang_glider` with "/2.6",
and no site-count warning. `unk.py` on a build from `s3.html`: the label text has "/2.6".

## Fix 6. VRPs and MATZ positions are checked (finding 12)

**Problem.** `build._vrps` uses no `sanity.Extent`. With the CSV's latitude and longitude
columns exchanged (`dmg.py vrpswap`), every VRP lands near 51°E, 1°S, and the only sign is a count
line. MATZ positions are not extent-checked either (the position pattern makes a swap fail today,
but a sign or digit change would not).

**Change.** In `_vrps`, read every row, run each position through
`sanity.Extent("VRPs", issues)` **before** the `gb.in_gb` filter, then `extent.finish()`. Pass
`issues` in from `run`. Do the same for MATZ centres in `build.run` after `enr22.parse`. An item
outside the box is "NOT DRAWN" (as for the other sources); over 1% stops the build.

**Tests.** VRP rows with swapped coordinates raise `SourceError`; one VRP out of the box is
flagged and dropped. Same for one MATZ.

**Check.** `fullbuild.py out/vrpswap vrp=v_swap.csv`: BUILD STOPPED with the VRP message.

## Fix 7. Every warning reaches the page, and INCOMPLETE SHEET means what it says (findings 6, 13)

**Problem.** `sheet.warnings_page` puts all of page 2 in one label item. It holds about 64 lines
and clips the rest without notice (`build/scratch/review2/clip.py`: 64 of 150 printed). The review
squares (`chart_sheet.page`) put warnings and notes in one fixed box and have no page 2. Also,
`chart_sheet.incomplete` is true only for "NOT DRAWN" or "SHAPE … WRONG". It is false for: tier 1
labels not printed, airspace without a name, count differences, the MATZ and site table counts,
and an interior ring drawn without its hole.

**Change.**
- **Pages.** Replace `warnings_page` with one that splits the lines into as many pages as needed.
  Work out lines per page from the page height, `WARNING_PT`, `MM_PER_PT` and `LINE_EM`, the
  same allowance `map_room` uses, less one line for safety. Each page is headed "WARNINGS
  CONCERNING THIS SHEET (page n of N)". `warning_lines` returns the full list; the foot says
  "CONTINUED ON PAGE 2" as now.
- **Review squares.** Give `chart_sheet.page` the same: as many warning lines as fit in the
  box, then "CONTINUED ON PAGE 2", and the full list on extra pages, using the same function.
- **INCOMPLETE.** Define one rule in `airmap/issues.py` and use it in `chart_sheet.incomplete`,
  `severity` and the web: incomplete if the effect contains `NOT DRAWN`, `NOT PRINTED` or
  `MAY BE MISSING`, or both `SHAPE` and `WRONG`. Then change the effects so they say so:
  - `sheet_edges.tier1_problems` "not placed": `"'<text>' NOT PRINTED on this sheet"`;
  - `sheet.unnamed_airspace`: `"limits NOT PRINTED on this sheet (<label>)"`;
  - `sanity.WHOLE_SOURCE_EFFECT` and the ENR 2.2 / ENR 5.5 count effects: add
    `"; an item MAY BE MISSING"`;
  - the interior ring (`aixm._airspace`): `"outline drawn without the hole: SHAPE WRONG there"`.
  Keep `severity`'s order: NOT DRAWN and NOT PRINTED 3, SHAPE WRONG 2, MAY BE MISSING 1.

**Tests.** `warning_lines` + the page function with 150 warnings: every item appears on some
page and each page's lines fit its height. A review square's text with 60 warnings: the same.
`incomplete` is true for each of the effects listed above and false for "drawn as a winch site:
check". `tests/test_sheet.py` and `tests/test_label_warnings.py` updated for the new wording.

**Check.** `clip.py` (change it to read every page of `/tmp/p2.pdf`): 150 of 150 items found.

## Fix 8. A tier 1 label placed by breaking a hard limit warns (finding 10)

**Problem.** When no position of a tier 1 label is free, `solve.price` relaxes the limits
("over a symbol", then "off the frame", then "anywhere") and marks only the candidate's `note`.
`sheet_edges.tier1_problems` reports only labels not placed or overlapping, so a figure printed
over a symbol (hiding it) or cut by the frame is silent. Whitelee had 134 before fix 1.

**Change.** In `tier1_problems`, for a placed tier 1 label whose `chosen.note` contains
"over a symbol": problem `"no free place for its label"`, effect `"'<text>' printed over a symbol;
the symbol may be hidden"`. For "off the frame" or "anywhere": effect `"'<text>' cut by the
frame: NOT PRINTED in full"` (incomplete under fix 7). Keep the existing cases.

**Tests.** Labels with chosen notes "over a symbol", "off the frame" and "anywhere" each give one
problem with the right effect. A normally placed label gives none.

**Check.** `farm2.py` (after fix 1): the count of relaxed placements equals the number of these
warnings.

## Fix 9. The map is printed at the height its labels were placed for (finding 11)

**Problem.** `sheet.render` places the labels for the map height left after the warnings in
`extra`. Then `layout_page` works out the height again from the last `found`. They differ when the
second pass finds nothing after the first found something (`extra` becomes `[]`), or when the
third pass finds something different. The printed map is then taller (unlabelled strips at the
top and bottom) or shorter (labels cut at the frame) than the placed one, with no warning.

**Change.** Make the room for warnings only ever grow, and pass the placed height through:
- `render` keeps `room` (lines reserved), starting from the build's warnings. Place for the map
  height that `room` leaves. If the warnings found then need more lines than `room`, set `room`
  to that and place again. Stop when they fit. Because `room` only grows, this ends; cap it at
  5 passes and raise if it has not settled.
- `layout_page` takes the map height (or `room`) from `render` instead of calling `map_room`
  again. The warning box is that tall; if fewer lines are printed, it is partly empty.
  Never change the map height after placing.

**Tests.** With `sheet_edges.build` monkeypatched to return problems [A], then [], then []: the
map height given to `layout_page` equals the height the last `build` call was given.
With [A], [B, C], [B]: the same, and `room` is the larger.

**Check.** Redraw the Solent and Farnborough test sheets
(`bin/airmap sheet --centre 50.85,-1.45 --paper a4 --name solent`; the Farnborough one as in
HANDOVER). `<name>_labels.json` `map_mm` equals the map item's size in the saved `.qgs`.

## Fix 10. A name QGIS did not draw is found, and the PDF check checks everything (findings 3, 14)

**Problem.** Airspace names along an edge (`label_line`) are drawn by QGIS as curved text
(`draw.style_lines`). If QGIS cannot fit the text, it draws nothing. On the tagged Solent sheet
`CTA E 4500'-5500'` (label `e19_13_0`, tier 1, 27 mm stretch) is missing and the sheet does not
warn. The fix-8 read-back of the first plan was removed with the placer. `labels/check_pdf.py`
checks `label_point` only and the first line of each text only. Its unmatched names (Blackfield,
Byfleet, Effingham …) are the PDF's fi/fl/ff ligatures.

**Change.**
- **10a. Find the cause** of the Solent drop first. Render `build/sheet/solent.qgs` with
  `airmap.labels.audit` and compare the stretch the placer chose (`label_line` `e19_13_0`,
  length vs `measure.html_mm("cas", cas_html("CTA", "E", "4500'-5500'"))`, bend vs
  `maxCurvedCharAngleIn/Out` 25°). Fix the placer so that it offers only stretches QGIS can
  draw. Likely: measure with the same HTML QGIS draws, keep more than 4% to spare, and check bend
  with the same rule QGIS uses. Say in the commit what the cause was.
- **10b. Detect anyway.** New `airmap/labels/qgis_check.py`, `unplaced(layers, extent, size_px,
  dpi, crs)`: render only the placer's label layers (`label point`, `label line`) with
  `QgsLabelingEngineSettings.Flag.CollectUnplacedLabels`, as `labels/audit.py` does, and return
  the feature ids (`id` field) QGIS left unplaced. In `sheet.render`, after the labels are
  written, call it. Every unplaced tier 1 label is a sheet problem (`"'<text>' NOT PRINTED on
  this sheet"`). An unplaced airspace name also counts its region as unnamed, so it is named
  inside or warned as now. Do it inside the loop of fix 9 so the room is made. Same in
  `chart_sheet.placed_layers` (review squares) and `tiles.draw` (fix 12).
- **10c. `check_pdf`.** Check `label_line` as well, and every line of each text, not only the
  first (airspace limits, obstacle "(AGL)", ICAO and elevation). Normalise ligatures
  (`unicodedata.normalize("NFKC", ...)`) on both sides before comparing. Match each label to the
  nearest span with its text, not any span within 3 mm. Keep it a separate command.

**Tests.** 10b: a project with one `label_line` feature on a line far too short for its text:
`unplaced` returns its id. A line long enough: nothing. 10c: `check` on a tiny PDF made in the
test with "Blackfield" set in Fira finds the name.

**Check.** Redraw the Solent sheet: either `4500'-5500'` is printed (`pdftotext … | grep -c
"4500'-5500'"` ≥ 1), or the sheet warns that it is not. `audit` on both sheets shows no dropped
`label line` without a matching sheet warning. `check_pdf solent` and `check_pdf
scratch_farnborough`: no ligature names unmatched.

## Fix 11. The sheet's dates are the aero build's (finding 7)

**Problem.** `sheet.data_dates` and `tiles.notices` read the AIRAC date from
`data/manifest.json` when the sheet is drawn. After `airmap fetch` of a new cycle without
`aero-build`, a sheet prints the new date and no OUT OF DATE over the old cycle's airspace. The
build reads the newest file on disk (`aixm.source()` and others: `sorted(glob)[-1]`), which need
not be the manifest's.

**Change.**
- `build.run` records in `report.json` `sources` the file actually read for each source
  (`aixm.source().name`, `obstacles.source().name`, the VRP CSV, the ENR 2.2 and 5.5 pages' AIRAC
  folder) beside the manifest's dates.
- `sheet.data_dates` takes the dates from `report.json`. If the manifest's NATS sources differ
  from the report's (date or file), `sheet.render` and `tiles.make` **stop** with
  `"the aeronautical build is from <report date>, the data fetched is <manifest date>: run
  bin/airmap aero-build"`. If `report.json` is missing or has no sources, stop likewise.

**Organiser.** Stop rather than warn (default: stop; nothing is lost by running `aero-build`).

**Tests.** `data_dates` with a report and manifest that agree gives the report's date. With a
manifest one cycle newer: raises with that message. With no report: raises.

**Check.** Copy `data/manifest.json`, set `nats_aip.effective` one cycle later, point
`sheet.MANIFEST` at the copy in a short script, and call `sheet.data_dates()`: it raises.

## Fix 12. The web viewer carries the placer's warnings (finding 8)

**Problem.** `tiles.draw` only logs `edges.label_problems` and ignores `edges.unnamed`.
`notices()` runs before the labels are placed, so the viewer never hears of them. The viewer's
status line shows only "WARNING: n items …", and "INCOMPLETE MAP" sits first in the closed Notices
panel; `n` counts that line and the "others" line too. The viewer also gives the bare tile
address, which carries no warnings and no OUT OF DATE.

**Change.**
- `tiles.draw` returns the placer's problems (`label_problems`, the unnamed airspace as
  `sheet.unnamed_airspace` builds them, and fix 10b's unplaced labels). `tiles.make` calls
  `notices(bbox, extra=problems)` after `draw`. `notices` appends them to the warnings.
- `notices` returns `incomplete` (bool) and the list of warnings, kept separate from the
  "others" sentence, which is its own field. In `deploy/web/index.html` the status line starts
  "INCOMPLETE MAP:" when `incomplete` is true, counts only real warnings, and opens the Notices
  panel (`<details open>`) when there is any warning. Keep the "No map is shown without the
  notices" rule. Update `tests/test_tiles.py` (`test_the_viewer_asks_only_for_what_the_tile_build_writes`)
  for the new fields.
- **Organiser:** the bare tile address. Default: the viewer no longer shows the XYZ address;
  `deploy/README.md` keeps it, with its warning that it carries no notices. The other choice is to
  leave it.

**Tests.** `notices` with an extra problem: it is among the warnings, and `incomplete` is true
for a "NOT PRINTED" effect. The viewer test checks the new fields exist in what the build writes.

**Check.** `bin/airmap tiles --bbox=-2.2,50.5,-0.7,51.2 --name solent --skip-build`, then
`build/web/solent/publish/airmap-info.json` lists the placer's problems (if any) and the
`incomplete` field. Look at it locally (HANDOVER has the command): the status line and the open
panel.

## Fix 13. Small fixes (finding 15)

One commit for all, each with a test.
- `reference/coast_checked.yaml`: entries also record `chord_m`. `coast.is_checked` matches
  only if the chord is within 200 m too. Update the file's comment.
- `Issues.add`: when it merges a second problem into an item, count the items merged and show
  `"<item> (<n> items)"` when more than one, so "unnamed" obstacles say how many.
- `run.place_page`: a missing `terrain.gpkg` or `landmarks.gpkg` is a sheet problem
  (`"spot heights NOT PRINTED: no terrain built"`), not silent. `--skip-terrain` with no terrain
  stays an error as now.
- `run._airspace`: on the last pass, regions found unnamed are still warned (they are, if 150 mm²
  or more). Leave the logic, but add a test that a region found only on the fifth pass is
  reported in `unnamed`.
- `draw.style_points` and `style_lines`: an ELSE labelling rule that draws `"text"` in the
  "unknown" colour, so a future style key with no rule is drawn, not dropped. Test: a style key
  not in `formats.KEYS` still gets a rule.

## Afterwards

- Run the invariant on the undamaged data. Rebuild the Solent sheet, the Farnborough test sheet,
  the eight review squares (`bin/airmap --sh "python3 -m airmap.render.chart_sheet"`) and the
  Solent tiles (`--skip-build`). Run `audit` and `check_pdf` on both sheets.
- Re-run every damaged copy in `build/scratch/review2/` and `build/scratch/review/` through
  `fullbuild.py` and record the results in PLAN 7.5 under a "Safety fixes 2" heading, as the first
  plan's were recorded.
- Correct the untrue claims listed in TASK_B_RUN2_FINDINGS.md: PLAN 7.5 round 1 (true again after
  fix 1; leave it), PLAN 7.5 fix 8 (say the read-back is now `labels/qgis_check.py`),
  HOW_IT_WORKS section 4 (the "QGIS did not place" row, page 2, the box check covering VRPs and
  MATZ, unknown sites printing their cable altitude, the new checks of fixes 2 to 4 and 11 in the
  "stops" paragraph and the table). PLAN 5.6 "Warn or stop": add the shape, limit and value checks.
- HANDOVER.md: the organiser questions from fixes 2, 4, 11 and 12, with the defaults built.
- Archive this file to `docs/archive/` with a one-line status at the top, as the first plan was.
- Then the **third task B run**, shorter, over these fixes only: a new prompt beside
  docs/TASK_B_RUN2.md, run on Opus in a new session, on a new tag. Nothing is announced until a
  run finds nothing serious.
