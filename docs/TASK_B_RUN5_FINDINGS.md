Written by Claude Opus 5.5 (`claude-opus-5-5`), as task B's fifth run.

# Task B, fifth run: findings (2026-12-09)

Reviewed: the tag `task-b-5` (44f2853, made at the start of this run on HEAD), for safety only, as
[TASK_B_RUN5.md](TASK_B_RUN5.md) asks. `git log task-b-4..task-b-5` is 16 commits: the plan, fixes 1, 2,
4 and 6 to 12 (one commit each), the decision, a HOW_IT_WORKS refresh, the run 4 findings and the
handover. Nothing was fixed.

New files are in `build/scratch/review5/` (gitignored):

- `base/`: the undamaged 2026-11-26 data built at the tag (`fullbuild.py`). Everything below was drawn
  from it, because `build/aero/` dates from 2026-12-08 20:42 (stage A of run 4, before the fixes).
- `parts8.py farn|solent|squares|tiles` (`parts8.sh`): a stricter fix 2 check than `parts7.py`. A part
  of 150 mm² or more counts as named only if 25% of a placed label lies in it (or its leader's tip
  does) **and** QGIS drew that label; otherwise it must be in `unnamed`. Results `parts8_*.txt`.
- `blocks8.py BLOCK OVERLAP`: the Solent tile area placed in blocks (`sheet_edges.build_blocks`, the
  national path), checked on the **whole** map the same way. Results `blocks8_200.txt`, `blocks8_160.txt`.
- `test_probe_fix2.py`: fix 2's own fake page with a 0.4 mm and a 0.6 mm gap, a ring cut in two, and
  parts just over `SMALL_MM2` and `FLOOR_MM2`.
- `effects.py`: every effect string in `airmap/` (AST scan), classed by `issues.incomplete`.
- `probe7.py`: `concerning` and `warning_blocks` on made-up warnings (21 across a sheet edge, names that repeat).
- `warn8.py AERODIR…`: the warning block each sheet prints, and the viewer's status line, for any build.
- `m_19.html`, `m_21.html`, `m_24.html`, `m_noad.html`, `m_two.html` (ENR 2.2 copies);
  `areas_*.json`, `vrp_*.json` (record files); `fullbuild8.py AREAS|- VRPREC|- OUT key=PATH`;
  `batch8.sh` (results `res8/`). `checks.sh` runs `audit` and `check_pdf`; `words.py` compares the
  words of two PDFs; `tiles8.sh` draws the Solent tiles.

Every build ran on the whole-UK data. I opened no image and used no subagent. About 100 tool calls.

**Verdict: nothing serious remains by the rule.** Run 4's serious finding (the unnamed LTMA part) is
closed, and fix 2 held on every sheet, square, the Solent tiles and block placement. The other two
run 4 serious findings are now accepted limits, documented as the decision says. What is left
(findings 1 to 3) is a warning that says too little, or a check turned off by a damaged repository.
Each is warned about or needs a damaged repository, so none is serious by the rule. Finding 1 is the
one I would fix before announcing.

## Findings, most serious first

### 1. One MATZ with two problems shows only the more serious effect: the sheet says "STUB NOT DRAWN", not that the MATZ may be 5 km out

`Issues.add` joins two problems of one item and keeps only the effect of the higher `severity`
("NOT DRAWN" is 3, "WRONG" is 2). Fix 10 made the limits case show both effects by making both
"WRONG". The same join still drops the position effect for a MATZ:

- `m_two.html` is `m_move4` (Odiham's centre 4′ east, 4.6 km) plus Odiham's stub cell made
  unreadable ("O93" for "093").
- The build gives 3 warnings, and the Odiham line is
  "Odiham (2 items) | stub not understood …; centre 5 km from Odiham | **STUB NOT DRAWN**".
- **Solent and Farnborough sheets** (`warn8.py`): "INCOMPLETE SHEET … - Odiham (2 items): STUB NOT
  DRAWN". Nothing on the sheet says the MATZ itself is drawn at a position that may be 5 km wrong.
  The problem text, which says it, is printed only in the viewer and in `report.md`.
- It also shows "(2 items)" for one MATZ. The stub flag (`enr22._row`, and the two "SHAPE MAY BE
  WRONG" remark flags) passes no `key`, so its key is the bbox, while `check_centres` passes
  `key=z.name`. Fix 11 covered only the extent check and the centre check.

**Why not serious:** the reader is warned about Odiham and the sheet is INCOMPLETE. But the warning
points them at the stub, not at the core MATZ position. It needs two faults in one row.
**Material.** No damaged copy of runs 1 to 4 produces such a pair.

- Reproduce: `fullbuild8.py - - OUT enr22=build/scratch/review5/m_two.html` (`res8/m_two.txt`), then
  `warn8.py OUT`.

### 2. An empty VRP record turns the VRP position check off with no warning (fix 6 got round)

`shapes._read` stops for a missing, unreadable or old-form record, but not for an empty one.

- `vrp_empty.json` (`{"checked": "2026-09-03", "positions": {}}`) with `v_move.csv`: **2 warnings**.
  A1(M) JUNCTION 4 is drawn 3.4 km off, unsaid. With the real record the same copy warns (`v_move` 3).
- `vrp_short.json` (A1(M) JUNCTION 4's entry removed): 2 warnings. This is the accepted limit "a VRP
  not in the record is checked only against its aerodrome", so it is not a finding. It shows that a
  truncated record is silent too.
- By contrast an empty **areas** record stops ("missing or unreadable"), and an entry missing a key
  stops for both files (`areas_nokey`, `vrp_nokey`). A torn file (`vrp_bad.json`) stops.

**Realistic?** Only with a damaged repository, as run 4's finding 4. HOW_IT_WORKS says "a check that
is off silently is worse than none", and this is one. **Not serious alone.**

### 3. "(2 items)" is still shown for one airspace

Fix 11 gave keys to VRPs and MATZs only. An airspace that the parser flags, and that the record
check then flags again ("drawn in the cycle checked, not drawn now"), has two places, so two keys.

- `a_nm` (re-run at the tag): 334 of its 343 items say "(2 items)", e.g. "SOUTHAMPTON ATZ (2 items)"
  and "SOUTHAMPTON CTR (2 items)", each one airspace.
- On the Solent sheet the merged line reads "21 AIXM items: SOUTHAMPTON ATZ (2 items), COMPTON ABBAS
  ATZ (2 items), … and 11 more: NOT DRAWN: shape not understood". The header says 22. The reader
  cannot tell whether 21 or 42 airspaces are missing; every name is given, so nothing is hidden.
  **Minor.**

### 4. Minor

- **A part named only by a touch of 0.5 mm.** `_named` counts a part as named when a label's box,
  grown by 0.5 mm, touches it. With fix 2's fake page, two parts of one region 0.4 mm apart and an
  edge name inside the first: the second is counted named and gets no inside name. At 0.6 mm it gets
  one (`test_probe_fix2.py`). **Not seen on any real page:** `parts8.py` found no part on either
  sheet, any square or the tiles that is named only by a touch.
- **"Cut by the frame" for a label wholly inside it.** `Candidate.off` is `not page.inside(box)`, and
  `page.inside` keeps 1.5 mm (`frame_clear_mm`) from the frame. A label placed "anywhere" inside
  that margin is warned "NOT PRINTED in full" when it is printed in full. It errs on the safe side;
  PLAN 7.5's "'anywhere' inside the frame no longer says cut by the frame" is true only beyond 1.5 mm.
- **Merged names that repeat.** `summarise` names the first 10 *distinct* names. 25 items with five
  names give "25 obstacles items: WIND TURBINE 0, …, WIND TURBINE 4" with no "and k more"
  (`probe7.py`). The count is right; the list reads as complete. Obstacles are named by designator,
  so this needs airspace or site names.
- **A MATZ off the chart is also "centre 1302 km from …"** (`m_20w`), as HANDOVER already notes.

## Unconfirmed

- A national tile build. `blocks8.py` tried block placement only on the Solent area (12 blocks of
  200 and of 160 mm). In `build_blocks` an unnamed part is reported by the block that owns its
  centroid. Whether a part reaching into the overlap can be owned by neither block was not found by
  reasoning or by the run (0 bad), but only one area was tried.

## 1. Are run 4's findings closed?

The undamaged data at the tag gives **2 warnings (RAASAY, CAPE WRATH (SOUTH EAST)), 194 CAS regions,
26 hidden ATZs** (`base/`). **393 tests pass** (2 min 16 s).

| Run 4 finding | Now | From |
|---|---|---|
| Opus 1: a split LTMA part with no name or warning | **Closed** | Farnborough sheet at the tag prints a new "LTMA A 2500'+" (`words.py` against `prep/b4`; `audit`: 236 label points, was 235). `parts8.py`: 40 parts of 150 mm² or more on its three passes, each holding a drawn label |
| Opus 2 / Sonnet 1: `o_tallm` | **Open, accepted** (decision) | 2 warnings, as PLAN says; the limit is written in HOW_IT_WORKS 4 and KNOWN_ISSUES |
| Opus 3 / Sonnet 2: `m_move4`, `v_newflip` | **MATZ closed** above 2 km; **VRP open, accepted** | `m_move4` 3 ("centre 5 km from Odiham", on both sheets and the viewer); `m_21` and `m_24` warn; `m_19` passes (the accepted 2 km limit); `m_noad` warns "centre not checked: POSITION MAY BE WRONG". `v_newflip` 2 |
| Opus 4 / Sonnet 3: a record missing or in the older form | **Partly closed** | missing (`x_norec`, `x_noareas`), old form (`x_oldform`), a key missing (`areas_nokey`, `vrp_nokey`), torn (`vrp_bad`) and an empty areas record all stop. An **empty VRP record** does not (finding 2) |
| Opus 5 / Sonnet 6: merged lines name nothing; counts of lines | **Closed** | `o_sum25`: 9 obstacles on Solent, 6 on Farnborough, each named; the viewer says 12 items in 12 lines. `o_lityes` on Farnborough: "31 obstacles items: UK0230A062F, … and 21 more" and "96 …", header 128. `a_nm`: names 10, "and 11 more", header 22 (but finding 3) |
| Opus 6 / Sonnet 4: effects with no alarm word | **Closed** | `effects.py`: every effect that says a height, limit, class, cable altitude or shape may be wrong carries a capital alarm. `o_groupex` lines say "HEIGHTS MAY BE WRONG". The rest are in part 2 |
| Opus 7: "printed over" limited to 3 symbols; "anywhere" said "cut" | **Closed** (one edge, finding 4) | `_named_symbols` names 5 then "and k more symbols"; `off` decides "cut" |
| Opus 7: fix-13 merge wording | **Closed for limits** (finding 1 for a MATZ) | `b_nolimits`: both sheets print "SOLENT CTA 1: drawn as an unknown area: LIMITS MAY BE WRONG (they do not make sense); drawn with the limits now published: LIMITS MAY BE WRONG" |
| Opus 7 / Sonnet 5: "(2 items)" for one item | **Partly closed** | `v_flip1`, `v_flip_in`, `m_20w` no longer show it. `m_two` (a MATZ) and `a_nm` (airspace) do: findings 1 and 3 |
| Opus B(i): Limerstone Down's figure not named | **Closed** | Solent: "LIMERSTONE DOWN HANGGLIDER SITE, ISLE OF WIGHT: '550 /2.6' cut by the frame: NOT PRINTED in full" |

**`rerun7.sh`**: I re-ran it (73 builds, about 50 min). `res7/SUMMARY.txt` is **identical, line for
line,** to the one the fix session left (copy in `review5/SUMMARY_before.txt`). Every figure PLAN 7.5
quotes matches: `m_move4` 3, `a_lim` 4, `a_remove` 5, `a_rename` 4, `a_dup` 6, `a_newtop` 4,
`a_shift240` 2, `o_sum25` 4, `o_tallm` 2, `v_newflip` 2, `v_ci` 5, `s_unk` 5, `s_unkno` 4, `s_hgw` 2;
`a_atzmove` 4, `a_ctrshift` 3, `a_arcpair_newuuid` 5, `a_arcnorm_newuuid` 40, `b_nolimits` 4,
`v_flipall` 366, `o_metres200` 51, `o_lityes` 5, `m_flip1` 3, `m_20w` 3. The three record cases stop.
The summary has **68** copies (57 built, 11 stopped), not the "70" PLAN says.

## 2. Can each fix be got round?

| Fix | Attack | Result |
|---|---|---|
| 2 | Every sheet, square, the tiles (`parts8.py`) | Farnborough: LTMA 1 split, 13 to 14 parts per pass, 0 bad. Solent: 7 parts, 0 bad. Eight squares: 17 parts (Bristol CTA 2 split), 0 bad. Solent tiles: 25 parts, 0 bad. QGIS left **no** label unplaced on any of them. No part is named only by a touch |
| 2 | Block placement (`blocks8.py`, 200/60 and 160/40 mm) | 25 parts on the whole map, each named; 0 unnamed. Unconfirmed beyond Solent |
| 2 | A U; a ring cut in two; a part just over `SMALL_MM2`; just over `FLOOR_MM2`; a touch of 0.5 mm | U and ring: the second part is named inside, or one warning "one of its 2 parts". Just over SMALL: a tier 2 inside name, no warning if dropped (by design: only parts ≥ 150 mm² must be named). Just over FLOOR: warned. Touch: finding 4 |
| 4 | 1.9 km, 2.1 km (and 2.4 km); no aerodrome of its name | 1.9 passes (accepted); 2.1 and 2.4 warn "centre 2 km"; `m_noad` warns "centre not checked" |
| 6 | Each record missing, unreadable, empty, one entry short, a key missing | All stop except: **empty VRP record** (finding 2); a VRP or area entry removed (the item is then "not in the record": VRP checked against its aerodrome only, accepted; area warned "not in the cycle checked", `areas_short` 3) |
| 7 | 21 items across the sheet edge; names that repeat; viewer against header; `report.md` | 21 of 30 on the sheet: one line naming 10 "and 11 more", header 21, "9 other warnings". Repeats: finding 4. Viewer `items` = header count (`o_sum25` 12, `b_nolimits` 2). `report.md` has the merged list and then "Every warning: n", one line per item |
| 8 | Every effect in `airmap/` with "may", "check" or "not" in lower case | All that say a value may be wrong carry a capital alarm. Left without one, each safe: "drawn: check whether it belongs on the chart" and "drawn: check the FL55 minimum altitude" (`select.py`; the airspace is drawn, and an unusable base is also an unknown area, "LIMITS MAY BE WRONG"); "drawn lit: lighting not understood"; "drawn as a winch site: check"; "the reviewed exception is not applied"; "drawn if possible; its … limit prints as '?'" (the same airspace also gets "LIMITS MAY BE WRONG (not known)"). "**NO MATZ IS DRAWN**" (`enr22.py:155`) has capitals but no alarm word. It cannot reach a sheet: 0 MATZs stops the build (`sanity.counts`) |
| 9, 12 | Over six symbols; cut and over a symbol; obstacle with no remark; site with no name | Five named then "and k more symbols"; both effects said; no remark: the figure ("470 (441): '470 (441)' cut by the frame"); a site always has a name in the data (0 without). Farnborough names one figure by its remark "Highrise" |
| 10, 11 | Limits not sensible plus a changed limit; two VRPs of one name; one MATZ with two problems | `b_nolimits`: both effects shown. Two VRPs of one name have keys `(name, lon, lat)`, so two items (by reading). One MATZ with two problems: **finding 1** |

## 3. What did the fixes break?

From `base/`, compared by script with stage A's `task-b-4` outputs (`review4/prep/b4/`):

- **Solent sheet**: words only at `task-b-4`: "550 /2.6:" and the date. Words only at the tag:
  "LIMERSTONE DOWN HANGGLIDER SITE, ISLE OF WIGHT:" and the date. `audit` identical; `check_pdf`:
  202 labels, the same two lines outside their box ('550', '/2.6'), warned.
- **Farnborough sheet**: gained "LTMA A 2500'+" and "Highrise:"; lost "695 (604):" (the warning's
  item, now named). `audit`: one label point more. `check_pdf`: 246 labels, the same four lines
  outside their box ('470 (441)', '695 (604)'), each warned.
- **Squares** (bristol, iow_west; the only `task-b-4` copies kept): iow_west 0 words differ;
  bristol gained "BRISTOL CTA D 1500'-FL105" (a part newly named) and lost the ground names "End",
  "North". All eight squares were drawn; `parts8.py` found no part without a name.
- **Solent tiles**: 392 tiles, **0 differ** byte for byte. `airmap-info.json` gains `"items": 0` only.
- **Tests**: 393 passed.

## 4. Claims

True as checked: PLAN 7.5's results for each fix and every damaged-copy figure; HOW_IT_WORKS 4's
rows for the MATZ centre (2 km, Leuchars 1.5 km), the VRP position, the tall obstacle, the merged
line, the record stops; KNOWN_ISSUES' `o_tallm` row; the code comment beside `MATZ_CENTRE_KM`;
`deploy/README.md` ("run four times … serious findings remained after the fourth", true until this
run); HANDOVER's 393 tests.

Untrue or stale:

- **KNOWN_ISSUES has no row for the MATZ (under 2 km) or VRP (under 60 km) limit.** PLAN 7.5, HANDOVER
  and TASK_B_RUN5.md each say these limits are written "in HOW_IT_WORKS 4 and KNOWN_ISSUES". Only
  HOW_IT_WORKS has them.
- **HOW_IT_WORKS 4 says a record that is "missing, unreadable or in an older form" stops** and that "a
  check that is off silently is worse than none". An empty VRP record does not stop (finding 2). It
  also describes the VRP record's form by the areas record's keys (`type`, `name`, … `bbox`); a VRP
  entry is a `[lon, lat]` pair.
- **PLAN 7.5 "All 70 damaged copies"**: `SUMMARY.txt` has 68.
- **PLAN 7.5, fix 9**: "'anywhere' inside the frame no longer says 'cut by the frame'": not within
  1.5 mm of it (finding 4).
- **PLAN 7.5, fix 11**: "one VRP or MATZ is one item": not for a MATZ whose stub or remark is flagged
  (finding 1).
- **HOW_IT_WORKS does not say a name is needed per part** (fix 2). The table row still reads per
  airspace. LABELS.md does not mention it either. An omission, not an untruth.
- **HANDOVER**: "`build/aero/` (rebuilt at `task-b-4`)" is true. But the sheets, squares and tiles
  "redrawn on 2026-12-09" were drawn from that build, made before fixes 4, 8, 10 and 11 changed the
  build's warnings. On the undamaged data this changes nothing; I drew from my own build at the tag.
  Their file times are 2026-12-08 23:42 to 23:43. To-do 5 still says "the other six squares are from
  before fix 23", against "all eight review squares … were redrawn" above it.
- HOW_IT_WORKS 4 quotes "shape may be wrong" for an arc that does not join; the code says "SHAPE MAY
  BE WRONG". Trivial.

## Looked at and found sound

- Fix 2 on both sheets, all eight squares, the Solent tiles and block placement, with a stricter
  test than the fix's own and with QGIS's read-back; the U, the ring and the floor cases.
- Fix 4's threshold, exact at 2 km, and the no-aerodrome case.
- Fix 6's stops for every record fault except the empty VRP record.
- Fix 7's per-sheet merging, item counts on the sheet, square and viewer, and `report.md`'s full list.
- Fix 8: no effect that says a value may be wrong lacks a capital alarm.
- Fixes 9, 10 and 12 as worded; fix 11 for VRPs and the MATZ extent and centre checks.
- The undamaged data (2, 194, 26), the 393 tests, every damaged copy of runs 1 to 4, and the
  unchanged tiles.

## Verdict

**Nothing serious remains** by the rule ("a hazard, limit or height could be missing or wrong on a
printed sheet, a review square or the web map with no warning a reader would see"):

- No damaged copy, and nothing on the real data, leaves an airspace, obstacle or site wrong or
  missing without a warning on the sheet, square or viewer that reaches it. The exceptions are the
  three limits the organiser accepted on 2026-12-08: `o_tallm`, a MATZ under 2 km, a VRP under 60 km
  not in the record.
- Run 4's serious finding (the unnamed LTMA part) is closed, and its pattern was searched for on
  every sheet, square and tile set and not found.

Before announcing, I recommend fixing **finding 1**: let the joined effect keep the position alarm
when one problem of an item says WRONG and another NOT DRAWN, and key the stub and remark flags by
the MATZ's name. Also fix **finding 2**: an empty record stops. Findings 3 and 4 and the claims are
small. By HANDOVER's rule, the web map may be announced.
