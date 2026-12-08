# Safety fixes from the third task B run

Status: built 2026-12-08, 23 commits "Safety fixes 3, fix N"; results in PLAN 7.5 (was: planned 2026-12-07). The findings are in
[TASK_B_RUN3_FINDINGS.md](TASK_B_RUN3_FINDINGS.md) ("finding N" below; "claim N" is the Nth
item of its part 4, "Claims that are untrue"). Each fix says what is wrong, what to change, the
cautious behaviour, the tests and how to check it. Build them in a new session, in the order
below, **strictly one commit per fix**: no fix shares a commit with another, even where two
touch the same file.

## Before you start

- Read PLAN.md 2.4, 5.6 and 7.5 (from "Safety fixes" on), docs/HOW_IT_WORKS.md section 4,
  docs/archive/SAFETY_FIXES.md and docs/archive/SAFETY_FIXES_2.md (their rules still hold) and the
  findings file.
- The standing rules: **warn, do not stop** for an item that is not understood; **never
  silently**; a whole source that cannot be used **stops** the build. "Cautious" means: show more
  and warn. Never let something not understood remove or change something that was understood.
- Commands run in the toolchain container: `bin/airmap aero-build`, and anything else with
  `bin/airmap --sh "<command>"`. The whole test suite:
  `bin/airmap --sh "QT_QPA_PLATFORM=offscreen python3 -m pytest -q tests"` (296 pass at the tag
  `task-b-3`). Run it before each commit.
- One commit per fix, staging only the files you changed (`git add <files>`, never `-A`). The
  commit message starts "Safety fixes 3, fix N:". End it with the attribution line the session
  gives you. If a fix turns out to need a change that belongs to another fix, stop and say so;
  do not fold two fixes together.
- A fix that makes a documentation claim true or untrue changes that claim **in the same commit**
  (HOW_IT_WORKS section 4, PLAN 5.6). Which fix corrects each of the nine claims is in the table
  under fix 1.
- Tests in the style of `tests/test_issues.py` (change a real parsed feature in memory, not a
  damaged file), `tests/test_labels_kinds.py` (a `FakePage`, rows of attributes and points in mm)
  and `tests/test_label_warnings.py`. Tests that need QGIS take the `qgis_app` fixture.
- **Damaged copies.** Run 3's copies and scripts are in `build/scratch/review3/` (gitignored):
  `dmg3.py MODE SRC DST` (modes: `arcpair`, `arcpair_newuuid`, `allnewuuid`, `arcnorm_newuuid`,
  `atzmove`, `ctrshift`, `vertex`, `base55`, `nolimits`, `agltop`, `metres<N>`, `lityes`,
  `littrue`, `groupex`, `s_wordings`, `s_microwinch`, `s_unkwinch`, `v_flip1`, `v_flip_in`,
  `v_flipall`, `m_flip1`); `run3.sh` and `rerun_all.sh`; `sitelab.py OUT NAME…`, `farm3.py LAT
  LON`, `clip3.py N sheet|<square>`, `dates3.py`, `resheet3.py`, `cmpsheet.py`, `cmptiles.py`.
  `build/scratch/review2/fullbuild.py OUT key=PATH` (keys `aixm`, `obs`, `enr22`, `enr55`, `vrp`)
  runs `build.run()` with one source swapped, writing to OUT. Run them as
  `bin/airmap --sh 'PYTHONPATH=/work:/work/build/scratch/review2:$PYTHONPATH QT_QPA_PLATFORM=offscreen python3 build/scratch/review2/fullbuild.py build/scratch/review3/out/<name> aixm=build/scratch/review3/a_atzmove.xml'`.
  Runs 1 and 2's copies are in `build/scratch/review/` and `build/scratch/review2/`. If any have
  gone, re-make them as the findings files describe.
- **Invariant**, to check after every fix that touches the aero build: the undamaged 2026-11-26
  data gives exactly two warnings (RAASAY, CAPE WRATH), 194 CAS regions and 26 hidden ATZs
  (`fullbuild.py build/scratch/review3/out/base`, or `bin/airmap aero-build`). Thresholds below
  were measured on that data (VRPs: the 2026-09-03 file) so that none of the new checks fires. If
  one does, stop and report it; do not loosen the check until it is quiet.
- **Re-recording the checked cycle.** Fixes 4, 11 and 13 add fields to the reference files. After
  each, run `python3 -m airmap.aero.shapes record` on the 2026-11-26 data and commit the
  re-recorded file with the fix. Diff it first: only the new fields may change.
- Points marked **Organiser** are choices to confirm. Build the stated default and list the
  question in HANDOVER.md; do not wait.
- Do not fix anything else you notice. Note it in HANDOVER.md.

## Order

1 corrects documentation that no fix changes. 2 widens the INCOMPLETE rule that the later
effects rely on. 3 to 5 are the serious source checks (findings 1 and 2). 6 to 8 are the labels
and sites (findings 3 and 4). 9 to 13 are the airspace record (findings 5 and 6). 14 to 16 are
what is printed and drawn (findings 7 to 9). 17 to 23 are the minor findings (10), one each.

| Finding | Fixes |
|---|---|
| 1 MATZ or VRP sign | 3, 4 |
| 2 Obstacles in metres under 1% | 5 |
| 3 Ring on the sheet, centre off | 6 |
| 4 Cable altitudes | 7, 8 |
| 5 Shape check | 9, 10, 11 |
| 6 Base FL in feet | 12, 13 |
| 7 Offshore turbines | 14 |
| 8 Over a symbol | 2, 15 |
| 9 Tiles draw "label dropped" | 16 |
| 10 Minor (7 items) | 17 to 23 |
| Part 4, claims 1 to 9 | 1, 8, 11, 12, 15 (table under fix 1) |

---

## Fix 1. Documentation that is untrue now (part 4)

**Problem.** Nine claims are untrue at `task-b-3`. Four describe behaviour a later fix changes;
those are corrected by that fix. Five are untrue whatever is built:

| Claim | Where | Corrected by |
|---|---|---|
| 1 "FL written in feet" in the limits row | HOW_IT_WORKS 4 | fix 12 |
| 2 "HANG GLIDER SITE" matches two kinds and is warned | HOW_IT_WORKS 4 | **this fix** |
| 3 Over a symbol is "NOT PRINTED" | HOW_IT_WORKS 4 | fix 15 |
| 4 Unknown site prints "its cable altitude when it has one" | HOW_IT_WORKS 4 | fix 8 |
| 5 "A changed shape warns" | HOW_IT_WORKS 4, PLAN 5.6 | fix 11 (after 10) |
| 6 `o_lit.xml`: "every obstacle lit" | PLAN 7.5, Safety fixes 2, item 4 | **this fix** |
| 7 Farnborough test sheet has two unnamed regions, warned | PLAN 7.5, Safety fixes, item 8 | **this fix** |
| 8 Review squares redrawn 2026-12-06; squares and tiles not rebuilt after round 14 | HANDOVER | **this fix** |
| 9 The safety review "has not been run again since the fixes" | deploy/README.md | **this fix** |

**Change.**
- HOW_IT_WORKS 4, the "two kinds" row: "A site name matching more than one kind pattern | Drawn as
  the first kind, warned. "HANG GLIDER SITE" matches only the hang-glider pattern".
- PLAN 7.5 Safety fixes 2, item 4: "`o_lit.xml`: built, 1787 warnings (one per obstacle whose flag
  was changed); those obstacles drawn lit, the `NO` ones unlit".
- PLAN 7.5 Safety fixes, item 8: replace "The Farnborough test sheet has two, now warned …" with
  what is true since round 14: "The Farnborough test sheet had two (CTA 3 and CTA 6); since round
  14 they are named turned or beside the zone, and it has none."
- HANDOVER "Where we are" and to do 5: the eight review squares and the Solent tiles were redrawn
  on 2026-12-07 with the code of `task-b-3`.
- deploy/README.md: "The safety review (task B) has been run three times (PLAN 7.5). Serious
  findings remained after the third; do not give the address to anyone until a run finds nothing
  serious (HANDOVER)." Keep it true whatever the next run finds: no count of fixes.

**Tests.** None (documentation only).

**Check.** Read each changed sentence against the findings file. `git diff --stat`: only
HOW_IT_WORKS.md, PLAN.md, HANDOVER.md and deploy/README.md.

## Fix 2. One INCOMPLETE rule for every alarm word (findings 5 and 8)

**Problem.** `issues.incomplete` is true only for NOT DRAWN, NOT PRINTED, MAY BE MISSING, or
SHAPE with WRONG. The new effects below say a position, a height or limits may be wrong, or that
a symbol may be hidden; under today's rule a sheet carrying only those would not start
INCOMPLETE SHEET.

**Change.** In `airmap/issues.py`, one list:
`ALARMS = ("NOT DRAWN", "NOT PRINTED", "MAY BE MISSING", "MAY BE HIDDEN", "HARD TO READ")`, and
the word `WRONG` in capitals (`re.search(r"\bWRONG\b", effect)`). `incomplete` is true when any
is in the effect. `severity`: 3 for NOT DRAWN or NOT PRINTED; 2 for WRONG; 1 otherwise. Say in the
module docstring that alarm words are written in capitals and lower-case text never counts.
HOW_IT_WORKS 4, the INCOMPLETE sentence: list the words.

No effect changes in this fix: today every effect with WRONG also has SHAPE, and the lower-case
"may be hidden" and "may be hard to read" stay unalarmed until fix 15.

**Tests.** `incomplete` true for "drawn at the published centre: POSITION MAY BE WRONG", "the
symbol MAY BE HIDDEN", "MAY BE HARD TO READ" and every effect true before; false for "drawn as an
unknown site" and "may be wrong" in lower case. `severity` of each as above.

**Check.** Invariant. The two RAASAY and CAPE WRATH effects are unchanged.

## Fix 3. A MATZ centre is checked against its aerodrome (finding 1)

**Problem.** A MATZ centre whose longitude sign is wrong stays inside the box (`m_flip1.html`:
Odiham drawn near Maidstone, no warning). Nothing compares the centre with the aerodrome, which
the build has from another source. 2026-11-26: every MATZ centre is within 1.5 km of the
aerodrome of the same name (Leuchars 1.5, Middle Wallop 0.9, the rest 0.2 or less); names match
once case and spaces are folded ("Ternhill", "Tern Hill").

**Change.**
- In `build.run`, move `AD.combine()` and its extent and GB filters above `enr22.parse`. Nothing
  else changes order.
- New `enr22.check_centres(zones, ads, issues)`: for each zone, find the aerodrome whose name
  folded (upper case, letters only) equals the zone's. If none: problem `"no aerodrome named
  <name> in the aerodrome list: centre not checked"`. If one and it is more than
  `MATZ_CENTRE_KM = 5` away: problem `"centre <d> km from <aerodrome>"`. Either way the effect is
  `"drawn at the published centre: POSITION MAY BE WRONG"`, placed at the union of
  `around(centre, MATZ_REACH_KM)` and `around(aerodrome, MATZ_REACH_KM)` (or the centre alone), so
  the sheets at both places carry it. The MATZ is drawn as published: neither position is known
  to be right.

**Tests.** The real ENR 2.2 page with the real aerodromes: no problem. Odiham's longitude made
east: one problem whose place covers both Hampshire and Kent. A zone renamed so no aerodrome
matches: one problem.

**Check.** `fullbuild.py out/m_flip1 enr22=m_flip1.html`: three warnings, one naming ODIHAM;
the Solent sheet's warnings (`warnsheet`-style, or a sheet over Odiham) start INCOMPLETE SHEET.
Invariant.

## Fix 4. VRP positions are checked against their aerodromes and the checked file (finding 1)

**Problem.** A VRP whose longitude sign is wrong is drawn far away with no warning
(`v_flip1.csv`, `v_flip_in.csv`, `v_flipall.csv`). `_vrps` also reads a column `Aerodrome`
that the CSV does not have (it is `Associated Aerodrome`, with `ICAO Code`), so the `aerodrome`
attribute is always empty. 2026-09-03 file: 404 VRPs; for 362 the `ICAO Code` (one code, or a
list such as `EGLF, EGKK`) names aerodromes in the build, and the furthest is 51.7 km from the
nearest of them (SCARP ISLAND, EGPO). The codes not in the build are EGAA, EGAC, EGAE, EGNS and
`EGJB, EGJJ`, all outside GB. A sign error near Greenwich moves a VRP only 3 to 11 km (BURGESS
PARK, LONDON EYE), which no aerodrome distance can catch, so known VRPs are compared with the
checked file as well.

**Change.**
- `_vrps(issues, ads)`: read `Associated Aerodrome` into `aerodrome` and split `ICAO Code` on
  commas. Pass `ads` from `run`.
- **Aerodrome distance.** For each VRP in GB: if none of its codes is in `ads`, problem `"its
  aerodrome <codes> is not in the aerodrome list: position not checked"`; if the nearest is more
  than `VRP_AERODROME_KM = 60`, problem `"<d> km from <aerodrome>"`. Effect
  `"drawn as published: POSITION MAY BE WRONG"`, placed round the VRP and the aerodrome.
- **Checked positions.** New `reference/vrp_positions.json`:
  `{"checked": "<VRP file date>", "positions": {<name>: [lon, lat]}}` (5 decimals), written by
  `python3 -m airmap.aero.shapes record` beside the areas. A VRP whose name is recorded and that
  lies more than `VRP_MOVED_M = 100` from it: problem `"<d> m from its position in the VRP file
  of <checked>"`, effect as above, placed round both positions. A name not recorded is checked by
  aerodrome only. Compare before the `gb.in_gb` filter, so a VRP moved out of GB is named too.
- Fill the `aerodrome` attribute. Check that nothing printed changes because of it (`cmpsheet.py`
  on the Solent sheet).

**Organiser.** The reference files now hold positions derived from NATS data (the areas file
already holds bounds), in a public repository. Default: yes, as derived values, not the NATS
file. Also the 60 km and 100 m thresholds.

**Tests.** The real CSV: no problem. BEAULIEU (DISUSED AD) with `W` made `E`: two problems
joined (distance and position). BURGESS PARK made east: the position problem only. A VRP with an
unknown code in GB: one problem. A new name 10 km from its aerodrome: none.

**Check.** `fullbuild.py` with each of `v_flip1.csv`, `v_flip_in.csv` and `v_flipall.csv`:
each moved VRP named (the Irish, Manx and Channel Island ones by "not in the aerodrome list" as
well). Invariant (the 2026-09-03 file must give nothing).

## Fix 5. An obstacle under the dataset's floor is warned (finding 2)

**Problem.** `sanity.values` stops the build when more than 1% of obstacles are under 300 ft
above ground. Under 1% nothing is said, though the dataset's floor is 328 ft and no real obstacle
is under it (`o_metres200.xml`: 50 obstacles in metres, built with no warning, each printed at
30% of its height).

**Change.** In `obstacles._obstacle`, an obstacle whose height above ground is under
`DATASET_FLOOR_FT = 328`: problem `"height <agl> ft is under the dataset's 328 ft floor: in
metres?"`, effect `"drawn as published: HEIGHTS MAY BE WRONG"`, at its place. Keep the
whole-source stop.

Note in the commit, without fixing: an obstacle 1,077 ft or more high written in metres is still
over 328 and passes. Count those on 2026-11-26 and give the number.

**Tests.** One obstacle with height 107: drawn, warned. One with 328: no warning. The whole
real file: none.

**Check.** `fullbuild.py out/metres200 obs=o_metres200.xml`: 50 item warnings, each at its
place. `o_metres20.xml` still stops. Invariant.

## Fix 6. A symbol that reaches the map is labelled (finding 3)

**Problem.** The placer labels a site, obstacle, aerodrome or VRP only if its point is on the page
(`page.on_page`). A symbol whose point is just off the map is drawn in part with nothing beside it,
and no warning. On the Solent sheet Limerstone Down's ring shows at the bottom edge without
"550 /2.6".

**Change.**
- `Page.reaches(x, y, r)`: the point is within `r` mm of the page. Keep `on_page`.
- `site_labels`: `r` is the ring's radius (`SITE_RING_MM / 2`) for kinds with a ring, the
  symbol's half-size for the others. `obstacle_labels`: twice the symbol size
  (`OBSTACLE_MM[cls]`), the height it stands above its point. `aerodrome_labels` and
  `vrp_labels`: the symbol's half-size from `airmap/dimensions.py`.
- Nothing else: candidates outside the frame are already removed by `price` (`page.inside`). If a
  tier 1 label has none left it is relaxed and warned ("cut by the frame: NOT PRINTED in full")
  or not placed and warned ("NOT PRINTED"). So a symbol at the edge is either labelled inside the
  frame or warned.

**Tests.** A site 2.8 mm below the frame (ring radius about 3.7 mm) gives its figure label, with
a candidate inside the frame. A site 5 mm below gives none. An obstacle 1 mm to the right of the
frame gives a label.

**Check.** Redraw the Solent sheet (`resheet3.py solent`) and the Farnborough test sheet:
Limerstone Down's "550 /2.6" is printed, or the sheet warns of it. `cmpsheet.py` against the
fix-5 sheets: list every label added or moved, and check that each added one belongs to a symbol
at the edge. `audit` and `check_pdf` on both.

## Fix 7. Every site with a cable altitude prints it (finding 4)

**Problem.** `site_labels` prints figures only for glider, hang-glider, unknown and
aerodrome-mark sites. A winch marker on a microlight or parachute site gives a cable altitude in
the build (`winch_label`) that is never printed, and no warning (`s_microwinch.html`: EAST
FORTUNE MICROLIGHT SITE (W) has "/2.2"). The "/?" warning ("drawn with the cable altitude as
'/?'") is then untrue too.

**Change.** In `site_labels`, after the cases for each kind: any other site with a `winch_label`
gets a figure label of that text, tier 1, around its symbol (`C.around_symbol`, as T and U marks).

**Tests.** A microlight row with `winch_label` "/2.2": one tier 1 label "/2.2". A parachute row
with "/?": one label "/?". A microlight row without: no label.

**Check.** `fullbuild.py out/microwinch enr55=s_microwinch.html`, then `sitelab.py` for EAST
FORTUNE, COLEMORE COMMON and NETHERAVON: "/2.2", "/?", "/?". Redraw the Solent sheet: unchanged
(no microlight winch site in 2026-11-26).

## Fix 8. Site wordings, and what an unknown site's warning says (finding 4, claim 4)

**Problem.** `enr55.KINDS` accepts HANG GLIDER, HANG-GLIDER and PARAGLIDER, not HANG-GLIDING,
HANG GLIDING or PARAGLIDING, and the glider pattern needs "GLIDER SITE", so "GLIDING SITE" and
"GLIDING CLUB" are unknown. A hang-glider site is always a winch site (PLAN 2.4), so as unknown it
loses its cable altitude, and the warning, "drawn as an unknown site", does not say so.

**Change.**
- Hang-glider pattern:
  `r"\bHANG[\s-]?GLID(?:ER|ING)\b|\bPARA[\s-]?GLID(?:ER|ING)\b"`.
- Glider pattern: `r"(?<!HANG )(?<!HANG-)(?<!PARA )(?<!PARA-)\bGLID(?:ER|ING) (?:SITE|CLUB)\b"`.
  Leave the two-kind flag as is.
- The unknown-site effect: when it prints a cable altitude (it has a `winch_label`),
  `"drawn as an unknown site, with its cable altitude"`; otherwise
  `"drawn as an unknown site: a cable altitude MAY BE MISSING"`.
- HOW_IT_WORKS 4: the unknown-site row (claim 4) says both cases.

**Tests.** LIMERSTONE DOWN HANG-GLIDING SITE and DEVILS DYKE PARAGLIDING SITE are `hang_glider`
with a cable altitude. LASHAM GLIDING CLUB (W AND T) is glider with its "/3.7". "X GLIDER SITE"
stays glider and "X HANG GLIDER SITE" stays hang-glider. The real ENR 5.5 page: the same counts
(81, 76, 28, 12) and no new warning. An unknown site with no winch label: the MAY BE MISSING
effect, and `incomplete` true.

**Check.** `fullbuild.py out/wordings enr55=s_wordings.html` and `sitelab.py`: Limerstone Down
"550 /2.6", Devils Dyke "666 /2.7", Lasham "/3.7", no "unknown site" warning, no site-count
warning. Invariant.

## Fix 9. No record of the checked cycle stops the build (finding 5)

**Problem.** A missing or unreadable `reference/airspace_areas.json` gives one line, "no record
of the airspace areas checked", not INCOMPLETE. Every shape check is then off, on every sheet.

**Change.** In `airspace_layer`, if the reference is None or has no `areas`, raise
`sanity.SourceError("reference/airspace_areas.json is missing or unreadable: airspace shapes
cannot be checked")`. `shapes.record` passes its own reference and is not affected. Remove the
old line. HOW_IT_WORKS 4, the "stops" paragraph: add it.

**Tests.** `airspace_layer` with `reference={}`: raises. With the real file: does not.

**Check.** Rename the file aside, run `fullbuild.py`: BUILD STOPPED with that message. Put it back.
Invariant.

## Fix 10. An airspace that moves warns (finding 5)

**Problem.** The shape check compares areas only. An airspace moved whole keeps its area
(`a_atzmove.xml`: LEE-ON-SOLENT and BLACKBUSHE ATZs 2 km east; `a_ctrshift.xml`: SOUTHAMPTON CTR
300 m north): built, no warning. The file holds each airspace's `bbox`, which is not compared.

**Change.** In `airspace_layer`, beside the area test: if any edge of the drawn bounds differs
from the recorded `bbox` by more than `shapes.MOVED_M = 250` (1 mm on the chart; convert degrees
with the latitude): problem `"outline moved: its bounds differ by up to <m> m from the cycle
checked on <checked>"`, effect `"SHAPE MAY BE WRONG: compare with the AIP"`, placed at the union
of both bounds. One item with the area problem if both fire (they join in `Issues`).

**Organiser.** 250 m. Coast-fixed airspace also moves with new OS coastline data.

**Tests.** LEE-ON-SOLENT ATZ moved 2 km east in memory: one problem, place covering both. Moved
200 m: none. Untouched: none.

**Check.** `fullbuild.py` with `a_atzmove.xml` (two warnings, both ATZs) and `a_ctrshift.xml`
(SOUTHAMPTON CTR). `a_vertex.xml`: still warned (area or bounds). Invariant.

## Fix 11. Airspace not in the record is matched by name, and named if it cannot be (finding 5, claim 5)

**Problem.** A row whose uuid is not in the file is not checked; the only sign is one line
"<n> airspaces not in the cycle checked", which names nothing, has no place and is not
INCOMPLETE (`a_arcpair_newuuid.xml`: LEE-ON-SOLENT ATZ 39.8 to 3.3 km², unnamed;
`a_arcnorm_newuuid.xml`: 27 reshaped airspaces unnamed). Also, an airspace in the record that is
no longer drawn is not noticed at all.

**Change.**
- Record each airspace's `type` in the file as well (re-record).
- In `airspace_layer`, a row whose uuid is not in the file is matched by `(type, name)` among
  the recorded entries whose uuid was not drawn this run. If exactly one matches, run the area and
  bounds tests (and fix 13's) against it, and count it. If none or several: problem `"not in the
  cycle checked on <checked>"`, effect `"SHAPE AND LIMITS MAY BE WRONG: compare with the AIP"`,
  at its bounds.
- After the loop, each recorded entry matched by neither uuid nor name: problem `"drawn in the
  cycle checked on <checked>, not drawn now"`, effect `"MAY BE MISSING: compare with the AIP"`, at
  its recorded bounds. (This also catches a limit typed so that the airspace is above the chart
  limit and dropped.)
- The old count line goes. If any rows were matched by name, one line, no place: `"<n>
  airspaces matched by name: their identifiers differ from the cycle checked on <checked>"`,
  effect `"checked by name"` (no alarm word: the shapes were checked).
- Before writing it: count `(type, name)` pairs that repeat in the file. If any do, add the lower
  limit to the key and say so in the commit.
- HOW_IT_WORKS 4 and PLAN 5.6 (claim 5): say what the shape check now compares (area, bounds,
  match by uuid then name, airspace no longer drawn) and what it does not (a change inside the
  bounds that keeps the area within 2%).

**Organiser.** A cycle's withdrawn airspace and new airspace warn (MAY BE MISSING, MAY BE WRONG)
on every sheet that reaches them until the file is re-recorded. Default: yes, as for area changes.

**Tests.** A real airspace with a new uuid and its shape untouched: no item problem, the
"matched by name" line. The same with one arc reversed: the area problem, named. A new name and
uuid: the "not in the cycle" problem, `incomplete` true. A recorded airspace removed from the
parse: the "not drawn now" problem at its recorded bounds.

**Check.** `fullbuild.py` with `a_arcpair_newuuid.xml` (LEE-ON-SOLENT ATZ and SOLENT CTA 2
named), `a_arcnorm_newuuid.xml` (the same airspaces named as `review2/a_arcnorm.xml`, SOLENT CTA
1 among them), `a_allnewuuid.xml` (only the "matched by name" line). Invariant.

## Fix 12. A base that should be a flight level warns (finding 6, claim 1)

**Problem.** `select.limits_problem` catches a top under 500 ft that is not above ground, not a
base. `a_base55.xml` (PORTSMOUTH CTA 6: `55 FL STD` written `55 FT MSL`) is labelled "A 55'+"
with no warning. 2026-11-26 has no CAS base above the surface and under 500 ft MSL.

**Change.** In `limits_problem`: a lower limit in FT, reference MSL, above 0 and under
`MIN_TOP_FT` (500): `"base <v> ft is above the surface and under 500 ft: a flight level written in
feet?"`. It then draws as unknown, like the other limit problems. Apply it to every drawn layer;
if the invariant breaks, stop and report which airspace (the standing rule). HOW_IT_WORKS 4, the
limits row (claim 1): "a top or a base under 500 ft that is not at or above the surface (FL
written in feet)".

**Tests.** PORTSMOUTH CTA 6 with lower `Limit(55, "FT", "MSL")`: unclassified, warned. Lower
`Limit(0, "FT", "SFC")`: no problem. Lower 500 ft MSL: no problem.

**Check.** `fullbuild.py out/base55 aixm=a_base55.xml`: one warning, PORTSMOUTH CTA 6
unclassified. Invariant.

## Fix 13. Limits are compared with the checked cycle (finding 6)

**Problem.** Fix 12 catches one way of writing a limit wrongly. A plausible wrong limit (2500 for
3500, FL65 for FL55) is drawn and printed with no warning; nothing compares limits with the
cycle that was checked.

**Change.** Record each airspace's `lower` and `upper` in the chart's short form (`_short`:
"SFC", "1500", "FL55", "UNL") (re-record). In `airspace_layer`, for a row matched by uuid or
name: if either differs, problem `"limits <now>, <lower>-<upper> in the cycle checked on
<checked>"`, effect `"drawn with the limits now published: LIMITS MAY BE WRONG; compare with the
AIP"`, at its bounds.

**Tests.** SOLENT CTA 2 with its base 2000 changed to 2500: one problem. Untouched: none.
`a_base55`-like change: fix 12's problem and this one, joined into one item.

**Check.** `fullbuild.py` with `a_base55.xml`, `review2/a_limswap.xml` and `review2/a_ftfl.xml`:
each airspace warned with both texts. Invariant.

## Fix 14. Offshore wind turbines form farms (finding 7)

**Problem.** Turbines link into a farm within `WIND_LINK_M` (1000 m). Offshore spacing is wider,
so Walney's 60 turbines are in no farm: 72 obstacle figures, 28 overlapping, 36 placer warnings,
many identical.

**Change.**
- First measure, on 2026-11-26: the nearest-neighbour spacing of turbines whose ground
  (elevation minus height) is 10 ft or less (offshore or on the shore), per cluster, and the
  smallest gap between two such clusters that are separate farms by name or remark. Record both in
  the commit.
- In `obstacle_groups`, two turbines link within `WIND_LINK_SEA_M` when both have ground of
  `SEA_GROUND_FT = 10` or less; otherwise within `WIND_LINK_M` as now. Set `WIND_LINK_SEA_M` from
  the measurement: enough to join each offshore farm's turbines. Two neighbouring farms joining is
  acceptable (the highest turbine carries the figures either way); say if it happens.

**Tests.** A row of turbines 1,500 m apart at ground 0 form one farm; the same at ground 400 ft
do not. One onshore turbine 1,500 m from an offshore farm does not join it.

**Check.** `farm3.py 54.04 -3.52` (Walney): figures and placer warnings before and after, in the
commit. `farm3.py` at Whitelee (55.674, -4.277): 41 figures, 2 warnings as before. Rampion: no
new warning. Invariant.

## Fix 15. "Printed over a symbol" names the symbol and is INCOMPLETE (finding 8, claim 3)

**Problem.** Fix 8 of the second plan gives `"'<label>' printed over a symbol; the symbol may be
hidden"`. It names no symbol (on the Farnborough sheet, Odiham's aerodrome), repeats the label
text that is already the item (HANDOVER noticed this), and has no alarm word, so it is not
INCOMPLETE. "May be hard to read" (an overlap) is likewise not INCOMPLETE.

**Change.**
- `run.place_page` and `run.place_vrps` (`airmap/labels/run.py`): keep, beside each box in
  `fixed`, what it is: the scene's hard boxes (`scene.symbols` keeps each box's kind and name, so
  `hard_boxes` can return them), markers, keep-clear boxes ("the sheet's keep-clear area"), site
  and VRP points with their names, graticule figures, and `extra_fixed` from
  `sheet_edges.build_blocks` ("a label of the next block"). Pass `[(box, what)]` to
  `solve.price`, which uses the boxes as now.
- `solve.price`: when it relaxes to "over a symbol", set on each kept candidate `c.covers`: what
  of the fixed boxes it overlaps.
- `sheet_edges.tier1_problems`: for "over a symbol", problem `"no free place for its label"`,
  effect `"printed over <what>: that symbol MAY BE HIDDEN"` (e.g. "printed over the aerodrome
  symbol of ODIHAM"). For an overlap, problem `"its label overlaps <other label>"` if the solver
  knows it, effect `"MAY BE HARD TO READ"`. The item stays the label's text; the effect does not
  repeat it.
- HOW_IT_WORKS 4, the placer row (claim 3): NOT PRINTED for a label not placed, not drawn by QGIS
  or cut by the frame; MAY BE HIDDEN for a symbol under a label; MAY BE HARD TO READ for an
  overlap. All INCOMPLETE.

**Organiser.** A symbol that may be hidden, and two labels that overlap, make the sheet
INCOMPLETE. Default: yes (a reader is told to look).

**Tests.** A label relaxed over a site point: the effect names the site and is `incomplete`. An
overlapping label: "MAY BE HARD TO READ", `incomplete`. A label placed normally: no problem.
`tests/test_label_warnings.py` updated for the wording.

**Check.** Redraw the Farnborough test sheet: the FARNBOROUGH CTA warning names Odiham's symbol
and the sheet starts INCOMPLETE SHEET. Whitelee (`farm2.py`): the 2 relaxed placements name what
they cover.

## Fix 16. The web tiles leave out the review layer (finding 9)

**Problem.** `tiles.draw` renders every layer of `sheet.sheet_layers`, including "label
dropped", which the sheet and the review squares leave out by name. The tiles show red "…(cas_edge,
no position)" text (tile 12/2039/2725).

**Change.** New `sheet.printed(layers)`: the layers without "label dropped". Use it in
`sheet.render`, `chart_sheet.page` and `tiles.draw` instead of the three checks by name.

**Tests.** `printed` on a list of stand-in layers named as `sheet_layers` names them: "label
dropped" removed, the others kept in order.

**Check.** `bin/airmap tiles --bbox=-2.2,50.5,-0.7,51.2 --name solent --skip-build`;
`cmptiles.py` against the `task-b-3` tiles: the differing tiles differ only where red text was.
Look at tile 12/2039/2725.

## Fix 17. A danger, restricted or prohibited area with no limit (finding 10)

**Problem.** `limits_problem` ignores a missing limit and only CAS is checked for one
(`_cas_or_unknown`). `b_nolimits.xml` (BOSCOMBE DOWN, D120, no top): no warning; then
`kinds.prd_text` raises a TypeError (`None / 1000`) on every sheet, square or tile set that
reaches it.

**Change.** In `limits_problem`, a missing lower or upper limit on any drawn layer: `"no <lower |
upper> limit"`; it draws as unknown with its "?" label. `prd_text`: an `upper_ft` of None gives
"?" rather than raising, so one bad row can never stop the placer.

**Tests.** A danger area with `upper` None: unclassified, warned. `prd_text` with `upper` "" and
`upper_ft` None: returns a text with "?". `zone_labels` on such a row: no exception.

**Check.** `fullbuild.py out/nolimits aixm=b_nolimits.xml`: BOSCOMBE DOWN warned. Draw the
salisbury_plain review square from that build (or run the placer over D120): no TypeError.
Invariant.

## Fix 18. "(n items)" counts items, not places (finding 10)

**Problem.** `Issues.add` counts the distinct places an item was added for, so one airspace with
two problems at different places is "SOLENT CTA 2 (2 items)".

**Change.** `Issues.add(..., key=None)`: the count is of distinct keys; the default key is the
bbox, as now (unnamed obstacles are separate items at separate places). `Pending.release` passes
one key per release, so the problems of one airspace count once.

**Tests.** One `Pending` with two problems at two places, released: no "(2 items)". Two obstacles
named "unnamed" at two places: "(2 items)".

**Check.** `fullbuild.py` with `a_arcpair.xml` and `review2/a_arcnorm.xml`: no "(2 items)" on
SOLENT CTA 2 or BIRMINGHAM CTA 8. Invariant.

## Fix 19. Each ENR page is of the build's cycle (finding 10)

**Problem.** `check_build_is_current` tests the AIRAC folder with a substring of
`"<ENR 2.2 folder>, <ENR 5.5 folder>"`, so a build whose ENR 2.2 is of the new cycle and ENR 5.5
of the old passes (`dates3.py`).

**Change.** `build._sources` records the pages separately: `nats_aip_html["pages"] = {"ENR
2.2": <folder>, "ENR 5.5": <folder>}` (keep `read` for the report). `check_build_is_current`
stops unless every page's folder equals the manifest's `airac_folder`; a report without `pages`
stops as a report from before fix 11 of the second plan does.

**Tests.** Pages of one cycle: passes. ENR 2.2 new, ENR 5.5 old: raises, naming ENR 5.5. No
`pages`: raises.

**Check.** `dates3.py`: the mixed case now stops; every other case as before.

## Fix 20. One item outside the box of a small source warns, not stops (finding 10)

**Problem.** `Extent.finish` stops when more than 1% of a source is outside the box. For the 27
MATZ, one is over 1%, so one bad row stops the whole build, contrary to "warn for an item".

**Change.** Stop only when more than 1% **and** more than one item are outside. The one item is
already flagged NOT DRAWN. HOW_IT_WORKS 4, the "stops" paragraph: "over 1% (and more than one)".

**Tests.** 1 of 27 outside: warned, no stop. 2 of 27: stops. 4 of 404: warned. 5 of 404: stops.

**Check.** A copy of ENR 2.2 with one centre moved to 20 W: built, that MATZ NOT DRAWN and
warned. `review2/v_swap.csv` still stops. Invariant.

## Fix 21. `check_pdf` matches whole lines (finding 10)

**Problem.** `check_pdf.check` matches a point label's line to any span that contains it
(`item in t`), so "CTA" or "1576" can match another label's span. The build does not run it,
but its answers are relied on.

**Change.** A span matches a line if they are equal after `norm`. Only if no span is equal, a span
that contains the line **as whole words** and lies within 3 mm of the label's box counts (QGIS may
set two lines of one label as one span). Otherwise "not printed".

**Tests.** A tiny PDF made in the test with "FARNBOROUGH CTA" set far from a label "CTA": the
label is "not printed". With "CTA" set in its box: matched. "1576" against a span "11576": not
matched.

**Check.** `check_pdf` on the Solent and Farnborough sheets: the counts of labels checked (206,
246, or as changed by fixes 6 and 15) and nothing outside its box; list any label that is now
"not printed" and say why.

## Fix 22. The review square's warnings are wrapped as QGIS sets them (finding 10)

**Problem.** `chart_sheet.page` wraps the box text at a width worked out from `CHAR_EM`, about 62
characters, but QGIS wraps the 6 pt bold text again at about 55. The box's line count is then
wrong; at 27 warnings everything was still printed, by margin, not by design.

**Change.** Wrap by measured width: a function in `airmap/labels/measure.py` that breaks text into
lines whose width, measured with the same font as the box (Fira Sans 6 pt bold, `QFontMetricsF`),
is at most the box width less 1 mm. Use it for the square's warnings and notes, and count lines
from it. Then check the sheet's foot and warning pages with `clip3.py` at their fullest: if QGIS
re-wraps there too, use the same function there, in this commit.

**Tests.** (QGIS) a paragraph of capitals wrapped to 40 mm: every line measures 40 mm or less, and
joining the lines gives the paragraph.

**Check.** `clip3.py 27 iow_west` and `clip3.py 150 iow_west`: every item found, and the box's
lines as counted equal the lines QGIS printed (`pdftotext -layout`).

## Fix 23. Many identical warnings are printed once (finding 10)

**Problem.** Lighting flags in lower case (`o_lityes.xml`, `o_littrue.xml`) give 10,018 warnings,
one per obstacle, so a sheet carries pages of identical lines.

**Change.** `Issues.summarised(limit=20)`: items of one source with the same problem and effect,
more than `limit` of them, become one line: item `"<n> <source> items"` (e.g. "10018 obstacles
items"), the problem and effect, placed at the union of their places. `build.run` writes
`report["warnings"]` from it and keeps every item in `report["warnings_items"]`; `report.md` lists
both. Sheets, squares and tiles read `warnings` as now. Problems that differ (each naming its own
height or distance) are not merged.

**Organiser.** The limit of 20.

**Tests.** 25 items with one problem and effect: one line, "25", place the union. 19: 19 lines.
Two groups with different effects: two lines.

**Check.** `fullbuild.py` with `o_lityes.xml` and `o_littrue.xml`: one warning line for the
lighting flag (plus the lit share line if it fires), every obstacle drawn lit. `o_metres200.xml`:
still 50 lines (their problems differ). Invariant.

## Afterwards

- Run the invariant on the undamaged data. Rebuild the Solent sheet, the Farnborough test sheet,
  the eight review squares (`bin/airmap --sh "python3 -m airmap.render.chart_sheet"`) and the
  Solent tiles (`--skip-build`). Run `audit` and `check_pdf` on both sheets.
- Re-run every damaged copy of runs 1, 2 and 3 through `fullbuild.py` (`review3/rerun_all.sh`
  and `review3/run3.sh`) and record the results in PLAN 7.5 under "Safety fixes 3", as the
  earlier plans' were recorded.
- HANDOVER.md: the organiser questions from fixes 4, 10, 11, 15 and 23, with the defaults built;
  anything noticed and not fixed.
- Archive this file to `docs/archive/` with a one-line status at the top, as the second plan was.
- Then the **fourth task B run**, shorter again, over these fixes only: a new prompt
  docs/TASK_B_RUN4.md beside TASK_B_RUN3.md, run on Opus in a new session, on a new tag
  `task-b-4`. Nothing is announced until a run finds nothing serious. The worktree at
  `/home/mat/dev/airmap2-b2` can be removed then, or kept for the comparison.
