Written by Claude Opus 5.5 (`claude-opus-5-5`), as the second reviewer of task B's fourth run.

# Task B, fourth run: Opus second pass (2026-12-08)

Reviewed: the tag `task-b-4` (e320d2a), for safety only, as [TASK_B_RUN4_OPUS.md](TASK_B_RUN4_OPUS.md)
asks. I checked the Sonnet pass ([TASK_B_RUN4_FINDINGS.md](TASK_B_RUN4_FINDINGS.md)) against stage A's
raw output (`build/scratch/review4/prep/`) and against my own runs. I did not re-run stage A. Nothing
was fixed.

New files are in `build/scratch/review4/` (gitignored):

- `dmg5.py MODE SRC DST` makes the damaged copies `s_unkno`, `a_newtop`, `a_shift240`, `v_ci` and
  `o_sum22` (the last damages 25 obstacles and is saved as `o_sum25.xml`).
- `fullbuild5.py AREAS.json OUT key=PATH` runs `fullbuild.py` with another areas record;
  `areas_oldform.json` is the current record with `type`, `lower` and `upper` removed.
- `draw5.py AERODIR|- solent|tiles|sq:ID OUT` draws a sheet, the Solent tiles or squares from any aero
  build. It points `chart_sheet.AERO` and `warnings_found` at that build and logs the layers each tile
  block draws.
- `batch6.sh` runs everything in one background job. Run it with
  `bin/airmap --sh 'build/scratch/review4/batch6.sh'`. Results go to `res6/`, builds to `out6/` and
  drawings to `draw6/`.
- Smaller checks: `lab5.py` (airspace label lines of two PDFs), `reg5.py` (parts of a CAS region on
  the Farnborough map), `se5.py` (lines in a box of a page), `ring5.py` (a site ring against the map
  edge), `cov5.py` (the "printed over" text) and `web5.py` (the viewer's status line).

Every build ran on the whole-UK data. One image was opened: a crop of the Farnborough sheet,
`crop_farn_se_b4.png`, for finding 1. The tile run regenerated
`build/compare/web_solent/web_labels_edges.gpkg` from the `b_nolimits` build; the next
`airmap tiles` run rewrites it. About 70 tool calls, no subagents.

**Verdict: serious findings remain.** By the rule ("a hazard, limit, height or position could be wrong
with no warning a reader would see") these three are serious:

- **New finding 1**, which is on the real data now: on the Farnborough test sheet at the tag, a
  separate part of LONDON TMA 1 (class A, base 2,500 ft) has no name or limit and no warning.
- **Sonnet's finding 1**: obstacles of 1,077 ft or more written in metres.
- **Sonnet's finding 2**: a MATZ moved under 5 km, or a new VRP moved under 60 km.

Sonnet's finding 3 (no VRP record) is not serious on its own. **The web map is not announced
under HANDOVER's rule.**

## Findings, most serious first

### 1. An airspace shown in two separate parts is named in one; the other part has no limits and no warning (on the real data)

The placer counts a CAS region as named once any part of it carries a name
(`airmap/labels/run.py` `_airspace`: `if i in named`; `unnamed` is per region). It does not check
each separate part that the map shows.

On the Farnborough test sheet, LONDON TMA 1 "A 2500'+" falls in two parts:

- south-east: −0.68 to −0.24 E, 51.12 to 51.34 N (Leatherhead, Dorking and above the Gatwick CTA);
- north: −0.92 to −0.71 E, 51.35 to 51.53 N.

At `task-b-3` each part had a label: "LTMA A 2500'+" at (252,154) mm and at (153,54) mm. At the tag
only the north one remains, at (158,53). The map is 3 mm shorter, and the south-east label was a
tier-3 "stacked on the CTR" label, which can be dropped without a warning.

At the tag, the only airspace lines printed in the south-east part are LONDON GATWICK CTA/CTR,
"CTA D 2000'-2500'" and the danger areas (`se5.py`, both tags). The sheet's five warnings do not
mention the LTMA. The crop confirms it: no LTMA name or limit between Leatherhead, Dorking and the
Gatwick CTA. A pilot over Dorking sees a class A area with no base.

- Reproduce:
  `bin/airmap --sh 'cd /work && PYTHONPATH=/work:$PYTHONPATH QT_QPA_PLATFORM=offscreen python3 build/scratch/review4/reg5.py'`
  (2 parts), then `python3 build/scratch/review4/se5.py build/scratch/review4/prep/b4/scratch_farnborough.pdf 150 80 300 163`
  and the same on `prep/b3/` (in the container).
- Not checked: whether the Solent sheet, the squares or the tiles have a region that is split in
  this way.
- This answers question B(iii). Sonnet's part 3 says "nothing airspace, obstacle or site is lost
  without a warning" and calls the lost LTMA "one repeat". Every label *text* that was on the
  `task-b-3` sheet is still printed somewhere (`lab5.py`), but this lost one was the only name for
  one part of the airspace.

### 2. Obstacles of 1,077 ft or more written in metres pass with no warning (Sonnet 1: confirmed)

`res/o_tallm.txt` gives 2 warnings, 194 regions and 26 hidden ATZs. In the build's own `obstacle`
layer:

| Obstacle | Undamaged | Damaged |
|---|---|---|
| Arfon | 2079 (1107), "high" | 634 (337), "single" |
| Belmont | 1566 (1154), "high" | 477 (352), "single" |
| Caldbeck | 2058 (1110), "high" | 627 (338), "single" |
| Emley Moor | 1927 (1084), "high" | 587 (330), "single" |
| Skelton | 1799 (1192), "high" | 548 (363), "single" |

Each obstacle loses about 70% of its height **and** loses the symbol for an obstacle of 1,000 ft or
more.

- **Sheet:** prints the wrong figures with the ordinary symbol. There is no warning and no INCOMPLETE
  SHEET header.
- **Square:** none of the five lies in a review square.
- **Web map:** `web5.py` gives "0 items" and no INCOMPLETE MAP.
- **Realistic?** Yes. One tall mast entered in metres is a single-record slip. It is caught for
  every obstacle under 1,077 ft, but not for the five tallest, which are the most dangerous. A
  whole-source slip still stops the build.

### 3. A MATZ moved under 5 km, or a new VRP moved under 60 km, passes with no warning (Sonnet 2: confirmed)

**MATZ (`m_move4`).** The build gives 2 warnings. Odiham's core MATZ moves from −1.075…−0.810 to
−1.009…−0.744 E (0.067°, 4.6 km), and the stub moves with it. The Farnborough sheet and the Solent tiles (which reach 51.2 N) would draw it 4.6 km east, with no warning.

- Realistic? Yes: one wrong minute digit in the ENR 2.2 table gives 1.2 to 1.9 km, and four give
  4.6 km.

**VRP (`v_newflip`).** The build gives 2 warnings. "A1(M) JUNCTION 4 NEW" is drawn at 0.224 E
instead of 0.224 W, 31 km away.

- Realistic? Yes, in a new cycle: a new or renamed VRP whose E/W is wrong. A VRP already in the
  record is caught at 100 m.

### 4. A missing VRP record, or an areas record in the older form, turns a check off silently (Sonnet 3: confirmed, not serious alone)

**Missing VRP record.** `v_move_norec` gives 2 warnings: the VRP is drawn 3.4 km off and nothing is
said (`out/v_move_norec`: −0.174 against −0.224). With the record (`v_move`) it is warned.

**Old-form areas record.** I added this case. `a_lim_oldrec`, which is `a_lim` with a record that has
no `type`, `lower` or `upper` (the form committed at `task-b-3`), gives 3 warnings:

- BIRKHALL's top, changed from 3500 to 2500, is **not** warned. With the current record it is
  ("limits SFC-2500, SFC-3500 … LIMITS MAY BE WRONG").
- `_check_record` compares limits only when `"lower" in then and "upper" in then`.
- The matching by name is off too (`e.get("type") is not None`), but that fails safe: the airspace
  is then reported as "not in the cycle checked".

**Realistic?** Only if the repository is damaged or the old file is restored from history (for
example by a merge). Neither case makes anything wrong by itself; each removes a check without
saying so. The areas record *missing* does stop the build (`noareas`).

### 5. Merged warnings (more than 20) lose which airspace or obstacle is meant, and every count is of lines

`Issues.summarised` makes one line, "`<n> <source> items`", placed at the union of its items. On
the sheet only `item: effect` is printed. Two damaged builds show this:

**`o_sum25`** (25 obstacles in the Solent and Salisbury area with elevation "x"):

- Build: 4 warnings. The 24 that are not cranes become one line, "24 obstacles items | could not
  convert string to float: 'x' | OBSTACLE NOT DRAWN", placed over −2.61…−0.28, 50.63…51.44.
- Solent sheet (`draw6/sheet_osum`): "INCOMPLETE SHEET: WARNING: **3 items** … - 24 obstacles items:
  OBSTACLE NOT DRAWN".
- Viewer (`web5.py`): "INCOMPLETE MAP" and "WARNING: **2 items**". No obstacle is named or placed.

**`review/a_nm`** (radii in NM; stage A's build):

- 340 airspaces NOT DRAWN, among them SOUTHAMPTON CTR and BOURNEMOUTH ATZ, are now one line,
  "340 AIXM items … NOT DRAWN", over all of GB.
- At `task-b-3` there were 343 lines, each naming its airspace.
- The Solent viewer says "WARNING: 2 items".

The reader is told that something is NOT DRAWN, so this is not silent. But the sheet cannot say
which airspace or obstacle is missing, and the counts understate it by two orders of magnitude.

This answers questions B(iv) and C ("does any merged line lose which … is meant"): yes.
`warnings_items` and `report.md` keep every name. Sonnet's finding 6 (the web count) is confirmed
and also holds for the sheet header. **Not serious by the rule; material.**

### 6. Effects with no capital alarm word do not make a sheet INCOMPLETE (Sonnet 4: agree, not serious)

The seven lines are printed in red on every sheet, square and viewer they concern (the sheets'
lists come from `concerning`, and the viewer opens its notices when any are present). So nothing is
silent, and "not serious" is right by the rule.

The one to watch is "drawn without a cable altitude: check" (`enr55.py:192`): a hazard limit is
missing with no INCOMPLETE header. The comparable unknown-site case says "MAY BE MISSING".

### 7. Minor

- **"Printed over" names at most three symbols.** `cov5.py` with four covered symbols gives "printed
  over A and B and C: those symbols MAY BE HIDDEN"; the fourth is not named. A label placed
  "anywhere" (the last relaxation) is reported only as "'…' cut by the frame: NOT PRINTED in full",
  even if it lies over symbols and inside the frame. Both make the sheet INCOMPLETE.
- **The fix-13 merge words the effect wrongly.** BOSCOMBE DOWN with no top, SOLENT CTA 1 with no base
  and PORTSMOUTH CTA 6 at "55 ft" are each drawn as "?" unknown areas. The warning on the sheet
  reads only "drawn with the limits now published: LIMITS MAY BE WRONG"; the problem text that says
  why is printed in the viewer but not on the sheet. The "?" label is on the map in each case.
- **"(2 items)" for one item** (Sonnet 5): agree, from `prep/builds.tsv`.

## Unconfirmed

- Finding 1's pattern (an airspace whose separate parts are not each named) on sheets other than
  Farnborough: not searched.
- Limerstone Down: on a Solent map one warning line shorter (162.5 mm), the ring is 0.1 mm clear of
  the frame (`ring5.py`: centre 7.5 mm below, ring 7.4 mm), so neither label nor warning is
  correct. I did not check whether the ring's line width reaches the map.

## A. Sonnet findings 1 to 3 re-run

Confirmed from the builds' `warnings` (`res/*.txt`, `res6/*.txt`) and their gpkg layers. Each is
findings 2, 3 and 4 above:

| Sonnet finding | Reproduces | Serious by the rule | Realistic source fault |
|---|---|---|---|
| 1 (`o_tallm`) | Yes, five heights 30% of true, 0 extra warnings | Yes | Yes (one record) |
| 2 (`m_move4`, `v_newflip`) | Yes, 4.6 km and 31 km, 0 extra warnings | Yes | Yes (a typed digit; a new VRP's E/W) |
| 3 (`NOVRPREC`) | Yes, 3.4 km silent | No, alone | Only with a damaged repository |

## B. The Sonnet pass's judgements on run 3's findings

| Run 3 finding | Sonnet | Mine | Why |
|---|---|---|---|
| 1 MATZ/VRP sign error | partly closed | **agree** | flips caught (`m_flip1`, `v_flip*`, and my `v_ci`: Corbière 328 km, "PEEL CASTLE NEW" 72 km); under the thresholds, finding 3 |
| 2 metres under 1% | partly closed | **agree** | 49 of 50 named; finding 2 |
| 3 Limerstone Down | closed as a warning | **agree, with a note** | see (i) below |
| 4 cable altitudes | closed | **agree** | also an unknown site *without* a marker (`s_unkno`): "drawn as an unknown site: a cable altitude MAY BE MISSING" |
| 5 shape record | closed | **agree, except a gap** | the old-form record is silent (finding 4); a move under 250 m is silent by design (`a_shift240`: 240 m, 2 warnings) |
| 6 base FL in feet | closed | **agree** | `a_base55`: CTA 6 drawn "? PORTSMOUTH CTA 6 55-FL195", alarm word present |
| 7 offshore farms | closed | **agree** | see C below |
| 8 over a symbol | closed | **agree** | minor naming limits, finding 7 |
| 9 red layer in tiles | closed by reading | **closed, confirmed by a run** | see (ii) below |
| 10 minor | partly closed | **agree** | `b_nolimits` now drawn end to end (C); "(2 items)" stands |

**(i) Limerstone Down.** The tag's warning is "- 550 /2.6: '550 /2.6' cut by the frame: NOT PRINTED
in full", under INCOMPLETE SHEET. The figure is legible in the warning, so a reader is told the cable
altitude. The warning does not name the site; the reader has to match "550 /2.6" to the ring at the
edge. Not serious.

**(ii) The red layer in tiles.** The tiles drawn from `b_nolimits` logged the 47 layers passed to
`block`: "label dropped" is not among them (`draw6/tiles_nolim.log`). `sheet.printed()` removes
exactly `REVIEW_LAYER = "label dropped"`, which is the name `sheet_layers` gives that layer.

**(iii) Farnborough labels.** **Disagree** with Sonnet: finding 1.

**(iv) The 19 changed copies.** Every line lost since `task-b-3` is one of these:

- reworded for the same item;
- replaced: `a_allnewuuid`'s 619-line count by the "matched by name" line, and `v_flipall`'s count by
  366 named VRPs;
- dropped because the site is now understood: `s3`, `s_wordings`, `s_unkwinch`;
- merged: `a_nm`'s 340 named NOT DRAWN lines are now one line naming none of them (finding 5).

`a_base55`'s 193 regions are right: CTA 6 is now an unknown area, not a region, and it is warned.
**Partly disagree** with "none loses a warning that matters": `a_nm`'s names matter.

**(v) Finding 4.** **Agree** it is not serious (finding 6 above).

## C. What the Sonnet pass skipped or only read

| Attack | Result |
|---|---|
| Unknown site, no winch marker, whole build | Sound: MAY BE MISSING (INCOMPLETE) plus the site-count line (`s_unkno` 4 warnings) |
| Record in the older form | **Silent limits change** (finding 4) |
| Channel Islands, Manx and Irish VRPs | Sound for both tries: a recorded Channel Islands VRP flipped (record and 324 km from Jersey); a renamed Manx VRP moved 30′ north onto GB (72 km from the Isle of Man). Under 60 km for a new name: finding 3. NI and Manx VRPs inside their boxes are not drawn |
| `b_nolimits` sheet, square, tiles | Sound. Solent sheet: "? SOLENT CTA 1 -5500" placed, INCOMPLETE, both named. `salisbury_plain`: "? BOSCOMBE DOWN SFC-", INCOMPLETE. Tiles: both "?" names among the placed labels, viewer INCOMPLETE MAP with both named. Wording: finding 7 |
| Six squares not redrawn | `salisbury_plain` and `portland` redrawn at the tag: 0 words and 0 pixels differ from the copies on disk (`cmpsheet.py`) |
| Farms 2 km apart; onshore ground ≤ 10 ft | Merges happen onshore: Middlewick with Turncole; Greenvale with Burnthouse; Coldham and Rusholme each gain loose turbines. 22 farms at the tag hold turbines from two or more `task-b-3` farms or loose ones. Every merged farm prints the highest elevation and height of its members, so figures only err high. Sound |
| `covers[:3]` | Confirmed, minor (finding 7) |
| Move under 250 m; plausible limit change on a uuid matched by name | 240 m: silent, by design (1 mm on the chart). BIRKHALL with a new uuid and top 2500: matched by name and warned LIMITS MAY BE WRONG (`a_newtop`). Sound |
| `summarised` over 20 | **Names lost** (finding 5) |
| Web status counts lines | Confirmed, and on the sheet header too (finding 5) |

## Looked at and found sound

- The `s_unkno`, `a_newtop`, `v_ci` and `b_nolimits` drawings (sheet, square, tiles), as in C.
- Finding 9 of run 3, by the logged tile layers.
- The squares `salisbury_plain` and `portland` against the tag.
- Wind-farm merging errs high.
- `a_base55`'s 193 regions.
- The Limerstone Down label and warning disappearing on a shorter Solent map: the ring is off the map.
- The undamaged data and the 367 tests: stage A's, not re-run.

## Verdict

**Serious remains:**

- finding 1, on the undamaged data, on the Farnborough test sheet;
- findings 2 and 3, each from a realistic one-record slip.

Finding 4 is a check turned off silently; finding 5 weakens every merged warning; neither is serious
alone. **The web map is not to be announced under HANDOVER's rule.**

Where I differ from the Sonnet verdict:

- It missed finding 1 and judged part 3 clean.
- It said no lost warning mattered; `a_nm`'s merged line names none of its 340 airspaces.
- It counted its finding 3 (no VRP record) as serious; alone, I think it is not.
- Run-3 finding 9 is now confirmed by a run, not only by reading.
