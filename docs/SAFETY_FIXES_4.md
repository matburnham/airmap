# Safety fixes from the fourth task B run

Status: planned 2026-12-08; **amended the same day** (see "Decision: no snapshot checks of the
published data"); not built. Fixes 3 and 5 are dropped and fix 4 is changed; the rest stand.

**Where the findings are.**

- The Opus second pass: [TASK_B_RUN4_FINDINGS_OPUS.md](TASK_B_RUN4_FINDINGS_OPUS.md). "Finding N"
  below means one of these.
- The Sonnet pass: [TASK_B_RUN4_FINDINGS.md](TASK_B_RUN4_FINDINGS.md). "Sonnet N" below means one
  of these.

**What each fix gives.** What is wrong, what to change, the cautious behaviour, the tests and how
to check it.

**How to build them.** In a new session, in the order below, **strictly one commit per fix**.

## Decision: no snapshot checks of the published data (organiser, 2026-12-08)

**What was asked.** Fixes 3, 4 and 5 as first planned each kept a record of the last checked cycle
(`reference/obstacle_heights.json`, `reference/matz_centres.json`, and a VRP name list) and warned
when the new cycle differed.

**Why not.**

- The AIP is regulated data and should be right. A snapshot comparison assumes the *publisher* may
  have moved a mast or a MATZ. Nobody has seen that happen; the faults came from reviewers who
  damaged copies of the data on purpose (task B).
- It cannot tell a real change from a fault. Every AIRAC cycle moves, adds and renames things, so
  each cycle would warn on every sheet that reaches a legitimate change until someone re-records.
  A warning that is always on is ignored, and the one that matters is lost among them.
- It adds files to maintain, a re-recording step, and questions for the organiser at every cycle.

**What stays: checks that a source was read correctly.** These ask "is this plausible, and does
another source agree?", not "is it the same as last time?":

- the stop checks (a source that parses to nothing, under half its count, outside the box, with
  units or columns that are plainly wrong in bulk);
- the checks of one source against another (a MATZ centre against its aerodrome, a VRP against its
  aerodrome);
- warnings for what our code does not understand.

**What this leaves unchecked, said plainly** (and written in HOW_IT_WORKS section 4):

- A single obstacle written in metres whose height in feet is over 1,077 (five on 2026-11-26) still
  passes. It would print at about 30% of its height. This is a fault in the published file, not in
  our reading of it, and no check inside one record can see it.
- A MATZ centre moved under 2 km, and a VRP moved under 60 km and not near its aerodrome, pass.
- A reader of the sheet is told, as for every chart, to check against the AIP.

**What is not changed here.** `reference/airspace_areas.json`, `reference/vrp_positions.json` and
`reference/coast_checked.yaml` are snapshot-type records that earlier plans built. They are kept
for now. **Organiser question:** keep them, or remove them in the same spirit? Fix 6 only makes
them fail loudly if missing, so they cannot be off silently.

## Before you start

**Read first:**

- PLAN.md 2.4, 5.6 and 7.5 (from "Safety fixes" on), and docs/HOW_IT_WORKS.md section 4.
- [docs/archive/SAFETY_FIXES_3.md](archive/SAFETY_FIXES_3.md). Its "Before you start" rules all
  still hold: warn, do not stop, for an item; never silently; a whole source that cannot be used
  stops; one commit per fix, staging only its files; documentation changed in the same commit as
  the code that makes it true or untrue.
- Both findings files.

**Tests.**

- The whole suite: `bin/airmap --sh "QT_QPA_PLATFORM=offscreen python3 -m pytest -q tests"`.
  367 pass at `task-b-4`. Run it before each commit.
- Write tests in the style of `tests/test_issues.py`, `tests/test_labels_kinds.py` (a
  `FakePage`) and `tests/test_label_warnings.py`.

**Commits.** Each message starts "Safety fixes 4, fix N:".

**Damaged copies.** All are gitignored, in `build/scratch/review4/`:

- `dmg4.py MODE SRC DST`, modes `o_tallm`, `m_move4`, `v_newflip`, `v_move`, `a_lim`, `a_remove`,
  `a_rename`, `a_dup`, `s_unk`, `s_hgw`.
- `dmg5.py MODE SRC DST`, modes `s_unkno`, `a_newtop`, `a_shift240`, `v_ci`, `o_sum22`, which
  writes 25 obstacles and is run as `o_sum25.xml`.
- Build runners:
  - `fullbuild4.py NOVRPREC|NOAREAS|NONE OUT key=PATH`: the build with a record file made
    unreadable;
  - `fullbuild5.py AREAS.json OUT key=PATH`: the build with another areas record;
    `areas_oldform.json` is the current record with `type`, `lower` and `upper` removed.
- Drawing and checking scripts:
  - `draw5.py AERODIR|- solent|tiles|sq:ID OUT`: a sheet, the Solent tiles or squares from any
    aero build;
  - `reg5.py`: the parts of a CAS region on the Farnborough map;
  - `se5.py PDF X0 Y0 X1 Y1`: the printed lines in a box;
  - `lab5.py OLD NEW`: airspace label lines compared;
  - `web5.py AERODIR…`: the viewer's status line;
  - `cov5.py`: the "printed over" text;
  - `ring5.py QGS…`: a site ring against the map edge.
- Run builds as in `batch6.sh`, with
  `PYTHONPATH=/work:/work/build/scratch/review2:$PYTHONPATH QT_QPA_PLATFORM=offscreen` in the
  container.

**Invariant.** After every fix that touches the aero build, the undamaged 2026-11-26 data gives:

- exactly two warnings (RAASAY, CAPE WRATH);
- 194 CAS regions;
- 26 hidden ATZs.

New thresholds below were measured on that data so that none of the new checks fires on it. If one
does, stop and report it.

**Re-recording.** No fix adds a reference file now (fixes 3 and 5 are dropped). If one is re-recorded, diff it first.

**Organiser.** Points marked **Organiser** are choices to confirm. Build the stated default and list
the question in HANDOVER.md.

**Anything else you notice:** do not fix it; note it in HANDOVER.md.

## Order

- **1** corrects documentation.
- **2** is the serious finding that stands: an airspace part with no name (finding 1).
- **3 and 5** are dropped, and **4** is changed to one cross-source limit (see the decision above).
- **6** makes every record file that remains required.
- **7 and 8** make warnings say what they concern: merged lines and alarm words.
- **9 to 12** are the minor findings, one each.

## Fix 1. Documentation that is untrue or silent now

**Problem.** Sonnet part 4 found these:

- HANDOVER "Where we are" still says the third run is to do.
- HANDOVER says the eight review squares and the Solent tiles were drawn with `task-b-3`. Stage A
  redrew some at the tag and rebuilt `build/aero/`.
- HOW_IT_WORKS section 4 does not mention the VRP and MATZ position checks or their thresholds,
  nor that a VRP not in `reference/vrp_positions.json` is checked only against its aerodrome.
- `deploy/README.md` says the review was run three times.

**Change.**

- Correct each of these to what is true at this commit.
- Add rows to HOW_IT_WORKS section 4's first table: "A MATZ or VRP position" (what happens now), and
  "An obstacle of 1,077 ft or more written in metres" (passes; the limit, and why: the decision
  above). Fix 4 changes the MATZ row in its own commit.
- Add the same limit to KNOWN_ISSUES.md.

**Check.** Read each changed sentence against the code (`grep` the constant or function it names).

## Fix 2. Every separate part of an airspace on the map is named (finding 1)

**Problem.**

- `labels/run.py` `_airspace` counts a CAS region as named once any placed `cas_edge` or
  `cas_inner` label names it (`_named`, `if i in named`). `unnamed` is decided per region too.
- Where the frame cuts a region into separate parts, only one part need carry the name.
- On the Farnborough test sheet at `task-b-4`, the south-east part of LONDON TMA 1 "A 2500'+"
  (−0.68 to −0.24 E, 51.12 to 51.34 N) has no name or limit, and there is no warning. A pilot over
  Dorking sees a class A area with no base.

**Change.**

- In `_airspace`, take each region's `poly.intersection(inside)` apart into its separate polygons.
  Ignore parts under `kinds.SMALL_MM2`.
- `_named(lab, regions)` returns (region, part) pairs, using the same test as now, applied to the
  part.
- The loop that adds inside names works per part, not per region:
  - an unnamed part gets `kinds.area_label(page, f"i{i}p{k}", …, part, tier, "cas_inner")`;
  - the tier is 1 if the part is at least `kinds.FLOOR_MM2`, else 2.
- `unnamed` lists each part of `FLOOR_MM2` or more that is still unnamed. The existing sheet
  warning ("limits NOT PRINTED on this sheet") then names the airspace once per such part. Its
  problem says "one of its <n> parts on this sheet".
- `cas_stacked` labels do not count as naming, as now.
- This applies to sheets, review squares and tiles alike: they all place through `_airspace`.

**Tests.**

- A `FakePage` with one region cut by the frame into two parts, and an edge label on one: the other
  part gets an inside label.
- The same with no room in the second part: one "NOT PRINTED" warning for it.
- A region in one part: unchanged.

**Check.**

- Redraw the Farnborough test sheet. `se5.py` over 150 to 300 × 80 to 163 mm must list an
  "LTMA … 2500'+" line in the south-east part. Use `reg5.py` for the parts.
- Redraw the Solent sheet and the two squares stage A drew (`iow_west`, `bristol`). `audit` and
  `check_pdf` on both sheets. List any new warnings: each must be a real unnamed part.
- Write a short script that, for each sheet and square, lists every region part of `FLOOR_MM2` or
  more and whether a placed label lies in it. Run it on all eight squares and both sheets; there
  must be no part without a label or a warning.

## Fix 3. Dropped: tall obstacles against the checked cycle (finding 2)

**Not built, by decision** (above). The finding stands as a known limit: an obstacle of 1,077 ft or
more written in metres passes (`o_tallm`). Written in HOW_IT_WORKS section 4 and KNOWN_ISSUES in
fix 1's commit, so the limit is stated, not hidden.

## Fix 4. MATZ centre against its aerodrome: a limit that fits the data (finding 3)

**Problem.**

- The check compares a MATZ centre with the aerodrome of the same name, from another source, and
  warns above `MATZ_CENTRE_KM = 5`.
- `m_move4` (Odiham's centre 4′ of longitude east, 4.6 km) builds with no warning.
- Measured on 2026-11-26 (27 MATZs): 25 are within 250 m of their aerodrome; Middle Wallop is
  947 m and Leuchars 1,480 m. So 200 m would warn on two MATZs on every sheet; 2 km warns on none.

**Change.** Lower `MATZ_CENTRE_KM` to 2. No record file, no snapshot. Update the comment beside it
with the measured figures and the date.

**Organiser.** 2 km. A MATZ centre wrong by under 2 km passes, and is the only case this leaves
unchecked.

**Tests.**

- Real page: no problem.
- Odiham moved 4.6 km: one problem.
- A MATZ 1.9 km from its aerodrome: none; 2.1 km: one.

**Check.**

- `fullbuild.py OUT enr22=m_move4.html`: 3 warnings, one naming Odiham.
- `m_flip1`, `m_20w`: as before.
- Invariant.

## Fix 5. Dropped: a VRP not in the record warns (finding 3)

**Not built, by decision** (above). A VRP is still checked against its aerodrome at 60 km. A VRP
that is both new and wrongly placed by under 60 km passes: stated in HOW_IT_WORKS section 4.

## Fix 6. Every record file is required, in its current form (finding 4)

**Problem.**

- `_vrps` does `shapes.load_vrps() or {}`, so a missing VRP record turns the position check off
  silently (`fullbuild4.py NOVRPREC`: a VRP 3.4 km off, 2 warnings).
- An areas record in the form committed at `task-b-3` (entries with no `type`, `lower` or `upper`)
  turns the limits check and matching by name off silently (`a_lim_oldrec`: BIRKHALL's top changed,
  not warned).
- A missing areas record already stops the build.

**Change.**

- `shapes.load_vrps` raises `SourceError("<file> is missing or
  unreadable: <what> cannot be checked")` as the areas loader does.
- The areas loader also stops when any entry lacks one of `type`, `name`, `lower`, `upper`, `ident`,
  `km2` or `bbox`: `"<file> is in an older form: re-record it with python3 -m airmap.aero.shapes
  record"`.
- Each loader checks its own required keys the same way.
- HOW_IT_WORKS section 4's list of stops names both files.

**Tests.** For each record: missing stops, unreadable stops, and an entry missing a key stops. The
committed files load.

**Check.**

- `fullbuild4.py NOVRPREC …` stops.
- `fullbuild5.py build/scratch/review4/areas_oldform.json …` stops.
- Invariant.

## Fix 7. Merged warnings say which items, and every count is of items (finding 5, Sonnet 6)

**Problem.**

- `Issues.summarised` merges more than 20 items with one problem and effect into
  "`<n> <source> items`", placed at the union of their places.
- The sheet prints `item: effect`, so it names none of them. `o_sum25` gives "24 obstacles items:
  OBSTACLE NOT DRAWN", and `a_nm` gives "340 AIXM items … NOT DRAWN" over all of GB.
- The sheet header ("WARNING: <n> items in the source data …", `chart_sheet.py:126`) and the
  viewer's status line (`deploy/web/index.html:56`) count lines ("3 items", "2 items").

**Change.**

- Merge per sheet, not per build:
  - `chart_sheet.warnings_found()` reads `report["warnings_items"]` (falling back to `warnings`);
  - `concerning()` filters by each item's own place;
  - a new `issues.summarise(dicts, limit=20)` then merges what concerns that sheet.
- A merged line's item is `"<n> <source> items: <name>, <name>, … and <k> more"`: the first 10
  distinct names, and the place each one has is still used for filtering. `report["warnings"]`
  stays as now, for `report.md`.
- The sheet header, the review square's notes and `tiles.notices` count items. A merged line
  counts as its n. `notices` returns `"items": <count>`, and `index.html` prints that instead of
  `c.warnings.length`.
- Wording: "WARNING: <n> items in the source data …". Sheet problems (labels) are counted the same
  way.

**Tests.**

- 25 items with one problem and effect, 5 of them on the sheet: 5 lines, header 5.
- 25 items on the sheet: one line naming 10 of them, "and 15 more", header 25.
- Two groups: two lines.

**Check.**

- `draw5.py build/scratch/review4/out6/o_sum25 solent OUT`: the header counts 24 or more, and the
  line names obstacles.
- `web5.py` on `o_sum25` and `prep/o4/out/review_a_nm`: the counts are of items.
- `o_lityes`: the sheet's line names 10 obstacles, and the count is that sheet's share.

## Fix 8. Effects that say something may be missing or wrong carry an alarm word (finding 6, Sonnet 4)

**Problem.** These effects say a height, limit or cable altitude may be wrong or missing, but have
no alarm word, so they do not make a sheet INCOMPLETE:

- `build/obstacles.py:86` "height and elevation may be exchanged";
- `enr55.py:192` "drawn without a cable altitude: check";
- `enr55.py:223` "drawn with the cable altitude as '/?'";
- `build.py:188, 195, 232` "drawn as an unknown area …: its limits are not known", "its class is
  not known" and "its limits do not make sense";
- `select.py:86` "drawn as an unclassified area, if within the chart limit".

**Change.** Reword each so it carries the alarm in capitals:

- "HEIGHTS MAY BE WRONG";
- "cable altitude MAY BE MISSING";
- "cable altitude NOT PRINTED";
- "LIMITS MAY BE WRONG" for the unknown-area and unclassified cases, keeping what is drawn
  ("drawn as an unknown area: …").

Grep `airmap/` for every other effect string and list any that say "may", "check" or "not" in
lower case. Change those that say a fact may be wrong; list the rest in the commit.

**Tests.** `issues.incomplete()` is True for each new effect.

**Check.**

- `o_groupex`: the sheet starts INCOMPLETE SHEET.
- `b_nolimits`: unchanged count.
- Invariant (none of these fires on the real data).

## Fix 9. "Printed over" names every symbol it covers (finding 7)

**Problem.**

- `sheet_edges.tier1_problems` names `covers[:3]`, so a fourth covered symbol is not named
  (`cov5.py`).
- A label placed "anywhere" is reported only as "cut by the frame: NOT PRINTED in full", even when
  it is inside the frame and over symbols.

**Change.**

- Name up to five covered symbols, then "and <k> more symbols".
- For "anywhere", give `solve` the same `covers` (it already computes them for every relaxation).
- Say the label is cut by the frame only if a part lies outside it, and the symbols it covers if
  it covers any. Both effects keep their alarm words.

**Tests.** `cov5.py`'s two cases as unit tests: four symbols named; "anywhere" inside the frame
names its symbols and does not say "cut by the frame".

**Check.** The Solent and Farnborough sheets: the warnings are unchanged, or more specific.

## Fix 10. An airspace drawn as an unknown area says so after a limits change (finding 7)

**Problem.**

- Where a limits problem and a changed limit join, fix 13 of the third plan shows only the more
  serious effect.
- BOSCOMBE DOWN with no top, SOLENT CTA 1 with no base and PORTSMOUTH CTA 6 at "55 ft" are each
  drawn as "?" unknown areas. Their sheet warning reads "drawn with the limits now published:
  LIMITS MAY BE WRONG", which says the opposite.

**Change.** After fix 8 both effects carry an alarm. When they join, show both ("drawn as an
unknown area: LIMITS MAY BE WRONG; limits changed from the cycle checked"), as `Issues.add`
already does for equally serious effects. Check that `severity` ranks them equal.

**Tests.** One airspace with no base and a record of 1500-5500: the effect names the unknown area.

**Check.** `draw5.py prep/o4/out/review3_b_nolimits solent OUT`: the SOLENT CTA 1 line says it is
drawn as an unknown area.

## Fix 11. "(2 items)" is shown only for two items (Sonnet 5)

**Problem.**

- `issues.flag` passes no `key`, so a VRP or MATZ flagged twice, at two places, shows "(2 items)".
- Examples: `v_flip1` BEAULIEU (DISUSED AD), `v_flip_in` A31 TONGHAM ROUNDABOUT, `m_20w` Barkston
  Heath.

**Change.** Give `flag` a `key` argument. `_vrps` and `enr22.check_centres` pass the item's name, so
two problems of one VRP or MATZ are one item. Unnamed obstacles keep the place as their key.

**Tests.**

- One VRP with both problems: no "(n items)".
- Two VRPs of one name at two places: "(2 items)".

**Check.** `v_flip1`, `v_flip_in`, `m_20w`: no "(2 items)".

## Fix 12. A figure cut by the frame is named by its feature (Opus part B (i))

**Problem.** On the Solent sheet at the tag, the warning is "- 550 /2.6: '550 /2.6' cut by the
frame: NOT PRINTED in full". It does not say which site the figure belongs to.

**Change.**

- In `tier1_problems`, the item is the feature's name when the label carries one: `lab.attrs`
  `name` for sites and aerodromes, the obstacle's remark for obstacles. Otherwise it is the label
  text, as now.
- The problem keeps the text ("its figure '550 /2.6' …").

**Tests.** A cut site label: the item is the site's name.

**Check.** The Solent sheet, if Limerstone Down still reaches it: "LIMERSTONE DOWN …: '550 /2.6'
cut by the frame".

## Afterwards

**Rebuild and check.**

- Run the invariant on the undamaged data.
- Rebuild:
  - the Solent sheet and the Farnborough test sheet;
  - **all eight** review squares: `bin/airmap --sh "python3 -m airmap.render.chart_sheet"`;
  - the Solent tiles, with `--skip-build`.
- Run `audit` and `check_pdf` on both sheets. Run fix 2's part-naming script on every sheet and
  square drawn.

**Re-run every damaged copy** through `fullbuild.py`:

- runs 1 to 3 (`review3/rerun_all.sh`, `run3.sh`);
- run 4's `dmg4.py` and `dmg5.py` copies (`batch4.sh`, `batch5.sh`, `batch6.sh`).

**Record and hand over.**

- Record the results in PLAN 7.5 under "Safety fixes 4".
- HANDOVER.md: the organiser questions (the 2 km MATZ limit; keep or remove the existing snapshot records), and anything noticed and not fixed.
- Archive this file to `docs/archive/` with a one-line status at the top.

**Then the fifth task B run.**

- Over these fixes only, plus a search for split, unnamed airspace on every sheet and square.
- A new prompt, docs/TASK_B_RUN5.md, in the style of TASK_B_RUN4.md.
- Run it on **Opus** in a new session, on a new tag `task-b-5`.
- Nothing is announced until a run finds nothing serious.
