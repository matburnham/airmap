> Archived 2026-12-06: all nine fixes built; task B still to be run again. Results in PLAN 7.5 "Safety fixes". Kept as the record of what each fix was meant to do.

# Safety fixes from the review of rounds 6 to 13

Status: all nine fixes built 2026-12-06, one commit each; results in PLAN.md 7.5 ("Safety fixes"). Task B is to be run again before anything is published. The review (docs/OPUS_TASK.md task B) looked for
ways a printed sheet could leave out or misdraw airspace, obstacles or sites without telling
the reader. This file is the work plan for fixing what it found. Each fix below says what
is wrong, what to change, what the cautious behaviour is, and how to check it.

## Before you start

- Read PLAN.md 2.4, 5.6 and 7.5 and docs/HOW_IT_WORKS.md section 4. The standing rule is
  **warn, do not stop** for unfamiliar items (organiser, round 6), **but never silently**,
  and a whole source that cannot be used still stops the build.
- "Cautious" means: when in doubt, show more and warn. Never let something the build did not
  understand remove or change something it did understand.
- The reproductions use damaged copies in `build/scratch/review/` (gitignored), made with
  `damage.py`. Run any of them with
  `bin/airmap --sh "PYTHONPATH=/work:\$PYTHONPATH python3 build/scratch/review/<script> <args>"`.
  `S` below is `data/src/nats/EG_AIP_DS_20261126_XML/EG_AIP_DS_FULL_20261126.xml`. If the
  damaged copies have been deleted, re-make them as each fix describes; they are not needed
  for the unit tests.
- Write unit tests in the style of `tests/test_issues.py`: change a real parsed feature in
  memory (`_with(...)`, monkeypatched `aixm.parse`), not a damaged file.
- One commit per fix, staging only the files you changed. Run the whole test suite before
  each commit (`bin/airmap --sh "python3 -m pytest -q tests"`).
- After fixes 1 to 3, run `bin/airmap aero-build`. The undamaged 2026-11-26 data must
  give **no warnings**, the same 26 hidden ATZs, and the same `cas_region` count (194).
- Points marked **Organiser** are choices to confirm. Build the stated default and list the
  question in HANDOVER.md; do not wait.

## Order

1, 3 and 2 change what is drawn and come first. 4 changes how warnings reach the page and
needs the location data that fix 4a adds. Then 5, 6, 7, 9. 8 is the largest and comes last.

---

## Fix 1. An unreadable airspace base must not remove the airspace beneath it

**Problem.** A CAS volume whose lower limit was not understood gets `lower = "?"` and
`lower_ft = None`. Two places then treat it as the surface:

- `_priority` in `airmap/aero/bands.py` uses `a["lower_ft"] or 0`, so the volume ranks
  lowest and governs every region it overlaps.
- `within_cas` in `airmap/aero/build.py` uses `a["lower_ft"] or 0`, so it fills every
  height slice above the surface, and ATZs beneath it stay hidden.

Reproduced: LONDON TMA 3 with `uom="M"` on its lower limit (`a2.xml`). The Stansted CTR, CTA 1
and CTA 3 regions disappear (194 regions become 183), replaced by one "A ?+" region with
no surface tint. The Stansted ATZ stays hidden. The sheet warns only about LTMA 3.

**Change.**
- In `airspace_layer`, a CAS volume whose lower **or** upper limit has `uom == "?"` is
  given layer `S.UNCLASSIFIED`, not `S.CAS`. Label `? <name> <lower>-<upper>`, as for other
  unclassified airspace. Warning effect: `"drawn as an unknown area over the airspace below
  it; its limits are not known"`. It then stays out of `all_cas`, the banding and
  `within_cas`, and is drawn with the magenta dashed "unknown" style on top.
- Defence in depth: in `within_cas`, skip any span whose `lower_ft` or `upper_ft` is None
  (unless `lower == "SFC"`, which is understood). Do not use `or 0` for a lower limit.
- In `bands._priority`, raise an error if `lower_ft` is None and `lower != "SFC"`. After the
  change above that cannot happen, and if it ever does the build should stop, not guess.

**Tests.**
- Solent CTA 2 with `lower=Limit(0.0, "?", "?")`: its layer is `unclassified`, and
  Southampton ATZ is **not** hidden.
- LONDON TMA 3 the same: `bands.build` keeps the regions named LONDON STANSTED CTR, CTA 1
  and CTA 3.
- `within_cas` given a span with `lower_ft=None` does not count it.

**Check.** `run_air.py build/scratch/review/a2.xml 'STANSTED|LONDON TMA 3' 0.235,51.885`
shows the CTR region, and `regions.py build/scratch/review/a2.xml STANSTED` lists the
CTR, CTA 1, 2 and 3.

## Fix 2. A source that comes out empty or misplaced must stop the build

**Problem.** If the AIXM namespace changes, or the obstacle file's namespace changes, the
parsers find nothing: 0 features, 0 warnings, and the sheet shows no airspace or no
obstacles. If latitude and longitude are swapped, every obstacle lands near 51°E, 1°N.
`gb.in_gb` still accepts them, because it only rejects points inside the Northern
Ireland, Isle of Man and Channel Islands boxes, so no obstacle appears on any sheet. The
count checks (`_checks`) only print to the console, and there are no counts for obstacles,
CAS, ATZs or VRPs.

**Change.**
- New `airmap/aero/sanity.py` with two checks, both run in `build.run`:
  - **Extent.** Every parsed point, and the bounds of every parsed polygon, must lie in a
    generous box round the British Isles and their airspace: lon -12 to 4, lat 48 to 62.
    One feature outside the box: an issue for that item, which is not drawn. More than 1% of
    a source outside the box: raise. That is a whole-source failure (likely a swapped axis
    order or a wrong CRS).
  - **Counts.** For each source and main layer: airspace by layer (cas, atz, danger,
    restricted, prohibited), obstacles, MATZ, sites by kind, aerodromes, VRPs. Keep the
    2026-11-26 counts in one table (extend `EXPECTED` in `build.py`, or move it to
    `sanity.py`). Zero, or under 50% of the expected count: raise, naming the source. Any
    other difference: an issue with source-wide effect `"counts differ from those checked
    on 2026-11-26: compare the source"`, which goes on every sheet (see fix 4). This
    replaces the console-only "counts differ" line.
- Update `EXPECTED` when a new cycle is checked, recording the date.
- docs/HOW_IT_WORKS.md section 4: say what stops and what warns.

**Organiser.** The 50% threshold for stopping, and whether a count difference should go on
the sheet (default: yes, on every sheet, until `EXPECTED` is updated).

**Tests.** Feed `sanity` an empty obstacle list (raises), obstacles with swapped
coordinates (raises), one obstacle out of the box (issue, dropped), and a count 10% short
(issue).

**Check.** `obs.py build/scratch/review/o_swap.xml` and `o_ns.xml`, then
`sheetwarn.py build/scratch/review/a_ns.xml`: each should now end in an error through the
build path. Run the whole `build.run` with the source monkeypatched, since `obs.py` calls
only the parser.

## Fix 3. Controlled airspace of a class the chart does not draw

**Problem.** The `cas_edge` and `cas_band` styles have rules for classes A, C, D and E only
(`airmap/render/aero_style.py`). QGIS does not draw a feature that matches no rule. A CAS
volume with class G, B, F, an empty class, or an unknown letter loses its own boundary and
band, without a warning. The region and its label remain ("G SFC-2000'"), and `within_cas`
still counts it, so ATZs beneath it stay hidden. Reproduced: Southampton CTR with class G
(`a3.xml`) and with no class (`a4.xml`).

**Change.**
- In `airspace_layer`: if `_label_classes(a)` is empty or contains anything outside
  `{"A", "C", "D", "E"}`, flag it (`"class <x> not expected for controlled airspace"`) and
  give it layer `S.UNCLASSIFIED`, as in fix 1. Its label keeps the class as published,
  e.g. `? SOUTHAMPTON CTR G SFC-2000'`.
- Renderer guard, for every rule-based layer that carries safety information (airspace,
  cas_edge, cas_band, atz_dot, prd_band, matz_union, site, site_ring, obstacle, aerodrome):
  add an ELSE rule (`QgsRuleBasedRenderer.Rule` with `setIsElse(True)`) that draws in
  `AC["unknown"]`, so a value with no rule is drawn conspicuously, not left out.
  Exception: where a layer uses rules only to place labels, the ELSE rule should be
  invisible but must still be present.
- A test that, for each of those layers in `build/aero/aero.gpkg` (skip when not built), every
  feature matches some rule other than the ELSE rule. Evaluate the rule expressions with
  `QgsExpression` against each feature, inside the toolchain container. That catches new
  attribute values the styles do not know about.

**Tests.** Southampton CTR with `classes=["G"]` and with `classes=[]`: layer
`unclassified`, a warning, and Southampton ATZ not hidden.

## Fix 4. Warnings on a sheet: the ones that matter there, all of them, one per item

**Problem.** The sheet prints the first 8 warnings for the whole country, in file order,
including items never drawn (runway designators, Northern Ireland ATZs). The rest are
"in build/aero/report.md", which someone holding the paper cannot read. One fault can take
two slots (Solent CTA 2: a bad unit, then "without a usable base"). Reproduced: a changed
radius unit (`a_nm.xml`) gives 1,241 warnings, and the 8 shown are irrelevant.

**4a. Give each issue a place and a relevance.**
- `Issue` gains `bbox` (lon/lat bounds, or None for a source-wide problem). `Issues.add`
  takes it.
- AIXM: `aixm.parse` should not flag directly. Collect each airspace's problems on the
  `Airspace` (a `problems` list), and set `segments=None` when the shape cannot be read.
  Compute the bbox from any vertex or arc centre that could be read; if none could, None.
  `airspace_layer` then decides:
  - If the selection layer is None (not a chart feature: runways, drone zones, etc.), the
    problems are dropped. They may be written to report.md under "not drawn anyway", but
    they are not warnings.
  - If the airspace is wholly outside GB, the same.
  - If it is above the chart limit with understood limits, the same.
  - Otherwise: **one** issue per airspace, problems joined with "; ", and the effect of the
    most serious (NOT DRAWN, then SHAPE WRONG, then the rest).
  - `within_chart_limit` still decides with what it has. An unreadable lower limit counts
    as "may be on the chart".
- ENR 2.2, ENR 5.5, obstacles and coast: pass the item's position or bounds. Table-level
  problems (counts, missing table) get `bbox=None`.

**4b. Show on each sheet what concerns it.**
- `sheet.warning_lines` and `chart_sheet.warning_text` take the sheet's lon/lat bounds,
  padded by 10 km. They show every source-wide issue and every issue whose bbox meets the
  bounds. They also say, in one line, how many other warnings concern the rest of GB.
- Show **all** relevant warnings. If they do not fit within the room fix 8's sheet change
  set aside (about 12 lines on A4), print as many as fit, followed by "CONTINUED ON PAGE 2",
  and add a second page to the PDF listing them all. Never print "see report.md" as the
  only place an on-sheet warning appears.
- If any relevant warning's effect contains "NOT DRAWN" or "SHAPE WRONG", start the
  warning text with `INCOMPLETE SHEET:`.
- Web viewer (`airmap/web/tiles.py`): keep the national list but filter it to the tiled
  area the same way.

**Tests.** `warning_lines` with issues inside, outside and source-wide; with 30 relevant
issues (all listed across the two pages); duplicate problems for one airspace give one line.
`airspace_layer` with a runway-type airspace whose radius unit is unknown gives no warning.

**Check.** `sheetwarn.py build/scratch/review/a_nm.xml` (pass sheet bounds for the Solent).
Its first lines should be Solent-area items (e.g. ATZs and danger areas around the
Solent), not Kemble or Belfast.

## Fix 5. MATZ and site rows that cannot be read must be named

**Problem.** In `enr22.parse`, any row with fewer than 8 cells or no recognised position is
skipped as a header. A MATZ whose position format changes disappears, and the only warning
is a count. If a new MATZ appears in the same cycle, the count matches and nothing is warned
(Barkston Heath reproduced, `matz.py ... pos` and `pos+dup`). `enr55.parse` likewise skips
rows without `TXT_NAME`.

**Change.**
- ENR 2.2: treat a row as a header only if it is one: it has `<th>` cells, or every cell is
  a column number (digits) or empty. Any other row that fails `POS` or has fewer than 8
  cells is flagged with its first cell as the item: `"MATZ row not understood"`, effect
  `"MATZ NOT DRAWN"`. Keep the count check as well.
- ENR 5.5: a row with any `PAIR` tokens but no `TXT_NAME` is flagged with the tokens it
  does have (e.g. a position), effect `"SITE NOT DRAWN"`. Header rows have no `PAIR` tokens.

**Tests.** The real ENR 2.2 page with Barkston Heath's position reformatted (as `matz.py`
does, in memory): one issue naming "Barkston Heath". Plus a duplicated row: the issue is
still raised.

## Fix 6. Site markers and kinds the parser does not know

**Problem.** Winch status comes from the exact markers `W`, `W AND T`, `W & T`. A site
marked "(WINCH)" or "(W/T)" is treated as aerotow-only: no cable altitude is printed, and
there is no warning (Bognor, `s1.html`). The parentheses in site names also hold place
names ("NR ASHBOURNE", "GLEBE FARM"), so not every unknown marker is a problem. A site of
unknown kind (`s3.html`, "GLIDING SITE") is warned about but not drawn.

The 2026-11-26 markers are: AD, W AND T, W, MIL, T, W & T, TRAINING UNUSUAL ACT
AERODROME, and place names.

**Change.**
- Split each marker into words. If a marker is not one of the known markers but contains
  any of `W`, `T`, `WINCH`, `WINCHING`, `TOW`, `AEROTOW`, `AUTOTOW`, `AUTO`, flag it:
  `"launch marker not understood: (<marker>)"`. Be cautious: set `winch = True` if it
  contains `W`, `WINCH`, `WINCHING`, `AUTO` or `AUTOTOW`. The cable altitude (or "/?") is
  then printed. Effect: `"drawn as a winch site: check"`.
- Unknown kind: draw it, do not drop it. New kind `"unknown"`, drawn with the site ring
  (1 NM) in `AC["unknown"]`, a "?" and its name. Effect: `"drawn as an unknown site"`.
  **Organiser**: confirm the symbol. The present behaviour (not drawn) was a documented
  choice in HOW_IT_WORKS section 4, so change that table too.

**Tests.** "(WINCH)", "(W/T)" and "(AUTOTOW)": winch, with a warning. "(GLEBE FARM)": no
warning. "GLIDING SITE": kind unknown, kept, with a warning.

## Fix 7. Coast boundaries that need checking reach the sheet until checked

**Problem.** The general coast walker gives results flagged `check`: a sea crossing between
land masses, or a path 4 to 20 times the chord. These are drawn, and listed only in
report.md. The old code kept the chord beyond 4 times the chord. Today RAASAY (sea
crossing, 1183 m) and CAPE WRATH (SOUTH EAST) (96.7 km against a 17.6 km chord) are in
this state. In the review's tests, the walker gave the right shape when the compass word
was dropped, reworded or flipped.

**Change.**
- New `reference/coast_checked.yaml`: entries of `airspace`, `note`, `coast_m` (rounded to
  100 m) and `checked` (date and by whom). It records a review, not a shape, like
  `remark_starts` in the MATZ overrides.
- In `build.airspace_layer`, a coast case with `check` set and no matching entry is an
  issue with the airspace's bbox: `"boundary follows the coast for <coast_m> km against a
  <chord_m> km straight line"`, effect `"drawn along the coast: CHECK AGAINST THE AIP"`. An
  entry whose `coast_m` no longer matches (within 200 m) does not count as matching.
- **Organiser**: check RAASAY and CAPE WRATH (SOUTH EAST) against the current chart. Add
  them to the file only when the organiser confirms. Until then they will warn, which is
  correct.

**Tests.** A coast case with `check` and no entry gives an issue. With a matching entry, no
issue. With an entry whose length differs by 1 km, an issue.

## Fix 8. Make sure every airspace on a sheet is actually named

**Problem (not reproduced, by reading the code).** `sheet_edges.inner_names` assumes an
airspace is named if a label line of 50 mm or more lies in it on the sheet. QGIS may still
not place that label. CAS line labels do not allow overlap, and the label spike in
docs/LABELS.md found QGIS dropping 7 of 8 water names. Regions showing under 600 mm²,
and regions with no room for a name box, get no name and no notice.

**Change.**
- After rendering a sheet's map, read the placed labels back: render the map item with
  `QgsMapRendererSequentialJob` (or the layout's own export) and use
  `takeLabelingResults().allLabels()`. Collect the CAS regions on the sheet that have no
  placed label (line, point or inner) whose position lies in them. Name those with
  `_place` (inner names, forced to show: `AllowOverlapAtNoCost`), and render once more.
- A region on the sheet of 150 mm² or more still without a name after that: a sheet
  warning, `"<name>: limits not printed on this sheet (<label>)"`.
- **Organiser**: the 150 mm² floor (600 today); smaller slivers at the frame stay unnamed.
- If the label placer in docs/LABELS.md is built, it makes this check simpler: the build
  knows every placed label. Then keep the warning and drop the second render.

**Tests.** A unit test of the "which regions are unnamed" step, given regions and placed
label points. Then render the Solent sheet and the Farnborough test sheet: no warnings of
this kind, or the ones listed are real gaps to show the organiser.

## Fix 9. Small fixes

- `obstacles.parse` and `aixm.parse`: also catch `TypeError` (a nil value, e.g.
  `<aixm:elevation xsi:nil="true"/>` gives `float(None)`; reproduced with `o_nil.xml`, which
  stops the whole build). An obstacle with no elevation or height is flagged with its
  position, effect `"OBSTACLE NOT DRAWN"`. **Organiser**: alternatively draw it with "?"
  heights; the default is not drawn, warned, as for other bad obstacle records.
- `Issues.add`: deduplicate by item and source as well as by the whole issue, joining the
  problems (needed by fix 4 for parsers other than AIXM).

## Afterwards

- Rebuild: `bin/airmap aero-build` (no warnings on 2026-11-26 data), the Solent sheet, and
  the review squares. Compare against the current PDFs: nothing should change but the
  warning area.
- Re-run every reproduction in `build/scratch/review/` and record the results in PLAN.md
  7.5 under a "Safety fixes" heading.
- Update docs/HOW_IT_WORKS.md section 4 (both tables), PLAN.md 5.6 (warn or stop), and
  HANDOVER.md (the organiser questions marked above).
- Task B in docs/OPUS_TASK.md should be run again after these fixes, before anything is
  published.
