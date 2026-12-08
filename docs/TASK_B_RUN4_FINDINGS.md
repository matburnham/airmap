# Task B, fourth run: findings (2026-12-08)

Reviewed: the tag `task-b-4` (e320d2a). Stage A (Sonnet) made the tag on HEAD, which is the commit
after the last code commit (f4c7c30, fix 23); `git log task-b-3..task-b-4` is 27 commits: the plan,
fixes 1 to 23, three documentation commits and the run-3 findings. No commit after fix 23 changes
code. Nothing was fixed. Stage A's raw output is in `build/scratch/review4/prep/` (`RESULTS.md`);
I judged it and did not re-run it. One thing to know: stage A **replaced `build/aero/`** with a
build of the tag and redrew `build/sheet/`, `build/chart/` (two squares only: iow_west, bristol)
and `build/web/solent/`, so those now differ from what HANDOVER says (see "Claims").

My new damaged copies and scripts are in `build/scratch/review4/`: `dmg4.py MODE SRC DST` (modes
`v_newflip`, `v_move`, `m_move4`, `o_tallm`, `a_lim`, `a_remove`, `a_rename`, `a_dup`, `s_unk`,
`s_hgw`), `fullbuild4.py NOVRPREC|NOAREAS|NONE OUT key=PATH` (`fullbuild.py` with a record file made
unreadable), `batch4.sh`, `batch5.sh`; results in `res/NAME.txt`, builds in `out/NAME/`. Each is a
whole-UK `fullbuild.py` run. Run them in the container: `bin/airmap --sh 'build/scratch/review4/batch4.sh'`.

The undamaged 2026-11-26 data gives exactly 2 warnings (RAASAY, CAPE WRATH (SOUTH EAST)), 194 CAS
regions and 26 hidden ATZs at the tag, as at `task-b-3` (`prep/base_main.txt`, `base_b3.txt`). No
new check raises a false alarm on it. 367 tests pass (`prep/pytest_b4.txt`).

**Verdict: the third run's findings are closed or safe except the ones below. Three narrow gaps
remain that, by the rule in HANDOVER, count as serious (findings 1 to 3): a height or a position
can be wrong with no warning. Each needs a damaged source of a particular kind; none shows on the
real data or on any damaged copy of runs 1 to 3 that is a whole-source fault. The organiser decides
whether that is "serious" for the announcement; I recommend a small fifth plan for 1 to 3 first.**

## Findings, most serious first

### 1. Obstacles of 1,077 ft or more written in metres pass with no warning

Fix 5 warns for an obstacle under the dataset's 328 ft floor and the whole-source stops need 1%.
A height in metres is under 328 only below 328 m (1,077 ft). The five tallest obstacles on
2026-11-26 are above that. PLAN 7.5 says so ("one is over 328 ft in metres; 5 such obstacles"), but
it is still open.

- `dmg4.py o_tallm` (the 5 obstacles whose `verticalExtent` is 1,077 ft or more, elevation and
  extent turned to metres under a FT unit): **built, 2 warnings (the usual two), 194 regions, 26
  hidden ATZs.** Each of the five prints at 30% of its height. Nothing else compares them (the
  elevation is above the height, both in metres).
- Reproduce: `python3 build/scratch/review4/dmg4.py o_tallm data/src/nats/EG_OBS_DS_AREA1_FULL_20261126_XML/EG_OBS_DS_AREA1_FULL_20261126.xml o_tallm.xml`,
  then `fullbuild.py OUT obs=o_tallm.xml` (`res/o_tallm.txt`). The other 49 of the `o_metres200`
  copy's 50 are each warned ("51 warnings" at the tag; `prep/builds.tsv`).

### 2. A MATZ moved under 5 km, or a VRP not in the record moved under 60 km, passes with no warning

The fixed thresholds are `MATZ_CENTRE_KM = 5`, `VRP_AERODROME_KM = 60` and `VRP_MOVED_M = 100`
(against a record of VRP positions). A VRP whose name is not in `reference/vrp_positions.json` (a
new or renamed VRP, which is what a new cycle brings) is checked only against its aerodrome, and
60 km is more than the furthest real one (51.7 km).

- `dmg4.py v_newflip` (A1(M) JUNCTION 4 renamed "A1(M) JUNCTION 4 NEW", longitude 0°13'28"W
  written E: moved about 30 km east, to the far side of Greenwich): **built, 2 warnings.** The same
  flip on the unrenamed name is caught (the record).
- `dmg4.py m_move4` (Odiham's centre `0005634.11W` written `0005234.11W`: 4.6 km east): **built, 2
  warnings.** The MATZ is drawn 4.6 km from its aerodrome, silently. (The sign flips of run 3 are
  caught: `m_flip1` "centre 132 km from Odiham", `v_flip1`, `v_flip_in`, `v_flipall` 366 lines.)
- Reproduce: `dmg4.py v_newflip data/src/nats/EG_VRP_DS_AREA1_FULL_20260903_CSV/EG_VRP_DS_AREA1_FULL_20260903.csv v_newflip.csv`;
  `fullbuild.py OUT vrp=v_newflip.csv`. `dmg4.py m_move4 data/cache/nats/aip_html/2026-11-26-AIRAC/EG-ENR-2.2-en-GB.html m_move4.html`; `fullbuild.py OUT enr22=m_move4.html`.

### 3. A missing or unreadable `reference/vrp_positions.json` gives no warning

`airmap/aero/build.py` `_vrps` does `shapes.load_vrps() or {}`, so no record means the "100 m from
its recorded position" check is simply not made. The areas record, by contrast, stops the build
(`noareas.txt`: "BUILD STOPPED: SourceError reference/airspace_areas.json is missing or unreadable").

- `fullbuild4.py NOVRPREC OUT vrp=v_move.csv` (A1(M) JUNCTION 4 moved 3.4 km): **2 warnings**. The
  same copy with the record (`NONE`) gives "VRPs | A1(M) JUNCTION 4 | 3450 m from its position in the VRP file …
  POSITION MAY BE WRONG" (3 warnings).
- Only the damaged-repository case; the file is committed. It makes finding 2's 60 km gap the only
  check for every VRP when it is lost.

### 4. Effects with an alarm in lower case, or none, do not make a sheet INCOMPLETE

Fix 2's rule is capitals only (`issues.ALARMS`, `\bWRONG\b`). Seven effects that tell the reader
something is not as published are in neither form (`issues.incomplete()` gives False for each; run
against the strings in the code):

- "drawn as published: height and elevation may be exchanged" (`build/obstacles.py:86`; the
  `o_groupex` copy has 80 of them): a printed height may be wrong.
- "drawn without a cable altitude: check" (`enr55.py:192`): a cable altitude is missing.
- "drawn as an unknown area over the airspace below it; its limits are not known" / "its class is
  not known" (`build.py:188, 195`) and "drawn as an unknown area: its limits do not make sense"
  (`build.py:232`) and "drawn as an unclassified area, if within the chart limit" (`select.py:86`):
  an airspace is drawn with no usable limits.
- "drawn with the cable altitude as '/?'" (`enr55.py:223`) is printed as "/?" and so visible.

The warnings are still listed on every sheet that reaches them, so nothing is silent; but a sheet
with only these has no INCOMPLETE SHEET header, against HOW_IT_WORKS ("said when any effect says
…") and the intent of fix 2. Not serious: the line is printed.

### 5. "(2 items)" is still shown for one item

Fix 18's count uses the place by default (`issues.flag` passes none). A VRP flagged twice (moved
from its record, and far from its aerodrome) or a MATZ flagged twice, at two different bounds, is
shown as "(2 items)":

- `v_flip1.csv` (BEAULIEU (DISUSED AD)): "VRPs | BEAULIEU (DISUSED AD) (2 items)"; the source has one
  such row. `v_flip_in.csv`: "A31 TONGHAM ROUNDABOUT (2 items)" (one row).
- `m_20w.html` (Barkston Heath): "ENR 2.2 | Barkston Heath (2 items)" (one MATZ).
- Reproduce: `prep/builds.tsv`, or `fullbuild.py OUT vrp=build/scratch/review3/v_flip1.csv`.

The count is wrong the other way from run 3's (which also over-counted). Minor: nothing is hidden.

### 6. The web status line counts lines, not items

`deploy/web/index.html:56` writes "WARNING: n items concerning this map were not fully understood"
with `c.warnings.length`; since fix 23 a line can stand for thousands ("8230 obstacles items"). Not
reached on the Solent tiles (0 warnings, 2 "others"); minor.

## Unconfirmed (not reproduced in about 5 calls)

- `kinds`/`solve`: "printed over …" names at most 3 symbols (`covers[:3]`); a 4th covered symbol is
  not named though "those symbols MAY BE HIDDEN" is still said. By reading only.
- The placer and tiles on `b_nolimits` were tried only through `farm4.py` at Boscombe Down (no
  error); no full sheet, square or tile set was drawn from that build.
- Two onshore farms 1 to 2 km apart on ground at or under 10 ft (the Fens) now link at 2 km, as the
  offshore ones do (`WIND_LINK_SEA_M` applies to any turbine with ground ≤ 10 ft): only the highest
  of a merged group carries figures. Not tried.
- The sea-level test of fix 14 for an obstacle with no elevation or height (not tried).

## 1. Are the third run's findings closed?

From stage A's raw output (`prep/repro_raw.txt`, `builds.tsv`) and my reading of it.

| Run 3 finding | Now | What is left |
|---|---|---|
| 1 MATZ or VRP sign error | **Partly closed** | `m_flip1` warned (centre 132 km from Odiham, bounds cover both places: [-1.52, 51.59, 1.52]); `v_flip1`, `v_flip_in` warned; `v_flipall` 366 lines, each VRP named. Below the thresholds, and a VRP not in the record: findings 2 and 3 |
| 2 Metres under 1% | **Partly closed** | `o_metres200`: 49 of the 50 warned, each naming its height; `o_metres20`, `o_metres2` still stop. The 5 tallest: finding 1 |
| 3 Site ring on the sheet, centre off it (Limerstone Down) | **Closed as a warning** | Solent: the ring and symbol reach the map; "550 /2.6" is cut by the frame and warned "NOT PRINTED in full"; the sheet starts INCOMPLETE SHEET. `check_pdf` agrees (2 lines outside their box, both warned). The figure is still not legible on that sheet |
| 4 Cable altitudes, wordings | **Closed** | `sitelab.py` on `s_wordings`, `s_microwinch`: HANG-GLIDING and PARAGLIDING are hang-glider sites with "550 /2.6", "666 /2.7"; GLIDING CLUB is a glider; EAST FORTUNE (W) microlight prints "/2.2"; COLEMORE and NETHERAVON "/?". My `s_hgw` ("HANG GLIDER SITE (W)", "PARAGLIDER SITE (W AND T)") prints "550 /2.6", "666 /2.7"; `s_unk` (unknown sites with a marker) prints "BOGNOR REGIS FLYING FIELD /2.6", "LASHAM FLYING FIELD /3.7" and warns "with its cable altitude". Unknown with no marker: not built (by reading: "a cable altitude MAY BE MISSING", INCOMPLETE) |
| 5 Shape record: moves, new uuids, a missing file | **Closed** | `a_atzmove` (both ATZs named, 1948 and 1970 m), `a_ctrshift` (299 m), `a_arcpair_newuuid` (both named), `a_arcnorm_newuuid` 40 warnings, `a_allnewuuid` one "matched by name" line; `noareas` stops. Below 250 m or inside the 2% area is documented |
| 6 Base FL written in feet | **Closed** | `a_base55`: "base 55 ft is above the surface and under 500 ft: a flight level written in feet?" and the changed limits |
| 7 Offshore farms | **Closed** | Walney 366 turbines, 364 in farms, 8 figures, 0 placer warnings (was 72, 36); Rampion 3 figures, 0 warnings; Whitelee 42 figures, 3 warnings, all named |
| 8 "Over a symbol" | **Closed** | Names the symbol ("the aerodrome symbol of ODIHAM", "the VRP marker of A31 TONGHAM ROUNDABOUT", "an obstacle symbol (539 (360))") and "MAY BE HIDDEN" makes INCOMPLETE; Solent and Farnborough sheets start INCOMPLETE SHEET |
| 9 Red "label dropped" in tiles | **Closed by reading** | `tiles.py` uses `sheet.printed()`; I did not open a tile (no pixel count shows it) |
| 10 Minor | **Partly closed** | no limit: BOSCOMBE DOWN warned (`b_nolimits` 4 warnings; placer no error); ENR pages of mixed cycles stop (`dates3`: "differs: nats_aip_html ENR 5.5"); one MATZ outside the box warns NOT DRAWN (`m_20w` 3 warnings, 194, 26); `check_pdf` whole-line matching by reading; 27 and 150 warnings all printed (`clip3.py`: 27 of 27 on 4 pages, 150 of 150 on 4 pages); lighting 5 warnings. "(2 items)": finding 5 |

The nine untrue claims: see part 4.

### Every damaged copy, run 1 to 3, through `fullbuild.py` at the tag

All 50 copies and both tags are in `prep/builds.tsv` and `builds3.tsv`. The 31 unchanged ones
(same summary at both tags) are in `RESULTS.md` section 3. The 19 that differ, at `task-b-3` then
`task-b-4` (warnings, regions, hidden ATZs):

| Copy | task-b-3 | task-b-4 |
|---|---|---|
| (undamaged) | 2, 194, 26 | 2, 194, 26 |
| review2/a_arcnorm | 38, 191, 28 | 39, 191, 28 |
| review2/o_lit | 1787, 194, 26 | 3, 194, 26 |
| review3/a_arcnorm_newuuid | 12, 191, 28 | 40, 191, 28 |
| review3/a_arcpair_newuuid | 4, 195, 25 | 5, 195, 25 |
| review3/a_atzmove | 2, 194, 26 | 4, 194, 26 |
| review3/a_base55 | 2, 195, 26 | 3, 193, 26 |
| review3/a_ctrshift | 2, 193, 26 | 3, 193, 26 |
| review3/b_nolimits | 3, 194, 26 | 4, 194, 26 |
| review3/m_20w | stopped (1 of 27 outside) | 3, 194, 26 |
| review3/m_flip1 | 2, 194, 26 | 3, 194, 26 |
| review3/o_littrue, o_lityes | 10018, 194, 26 | 5, 194, 26 |
| review3/o_metres200 | 2, 194, 26 | 51, 194, 26 |
| review3/s_unkwinch | 4, 194, 26 | 3, 194, 26 |
| review3/s_wordings | 6, 194, 26 | 2, 194, 26 |
| review3/v_flip1, v_flip_in | 2, 194, 26 | 3, 194, 26 |
| review3/v_flipall | 3, 194, 26 | 366, 194, 26 |
| review/a_nm | 343, 108, 0 | 4, 108, 0 |
| review/s3 | 4, 194, 26 | 2, 194, 26 |

Stopped at both tags: `o_elevagl`, `o_metres`, `o_metres2`, `o_metres20`, `v_swap`, `a_ns`, `o_ns`,
`o_swap`. `a_base55` has 193 regions against 194 undamaged: its limits are now the published
(damaged) ones, warned LIMITS MAY BE WRONG. `a_nm` (108 regions, 0 hidden ATZs) is warned by
4 lines, among them the count lines. Every difference except `a_base55`'s regions is warnings
gained or merged; none loses a warning that matters. The 4 `s_unkwinch`/`s_wordings`/`s3` drops are
the warnings that no longer apply.

## 2. Can each fix be got round?

New copies are `dmg4.py`; results from `res/`.

| Fix | Attack | Result |
|---|---|---|
| 3 MATZ centre | 4.6 km move; no aerodrome of that name | 4.6 km silent (finding 2); a name not in the list warns "centre not checked" by reading |
| 4 VRP | new name flipped (30 km); record missing; moved 3.4 km | silent (finding 2); silent (finding 3); warned with the record. Channel Islands, Manx and Irish VRPs: `v_flipall` has 404 VRPs, 366 lines (all GB ones named); the non-GB ones are looked up (`ads_all`) but not drawn. Not tried separately |
| 5 Obstacles | metres ≥ 1,077 ft; exactly 328 ft; group exchange | silent (finding 1); 328 passes by construction (`< 328`) and is printed as given; `o_groupex` 80 lines (finding 4) |
| 6 Symbol at the edge | Limerstone Down on Solent; Farnborough '470 (441)', '695 (604)' | warned NOT PRINTED, INCOMPLETE; all corners and edges by reading (`reaches` is a box test: a symbol outside a corner still counts as reaching, which adds a label, never drops one) |
| 7, 8 Sites | `s_hgw`, `s_unk`, `s_wordings`, `s_microwinch` | all print their cable altitude; see part 1 |
| 9 to 13 Shape and limits record | `a_lim` (BIRKHALL top 3500 to 2500; PORTSMOUTH CTA 6 base FL55 to FL65); `a_remove` (BLACKBUSHE ATZ gone); `a_rename` (new uuid and name); `a_dup` (LEE-ON-SOLENT ATZ twice, both new uuids) | BIRKHALL "limits SFC-2500, SFC-3500 … LIMITS MAY BE WRONG"; CTA 6 at FL65 is no longer drawn (above the chart limit) and the record names it "drawn in the cycle checked, not drawn now: MAY BE MISSING"; BLACKBUSHE "MAY BE MISSING" plus the ATZ count line; the renamed one "not in the cycle checked … SHAPE AND LIMITS MAY BE WRONG" and the old one MAY BE MISSING; the duplicates: one "matched by name", one "not in the cycle checked", plus the ATZ and arc count lines. Missing record: stops. A record without `type`/`lower`/`upper`: not tried; by reading the limits comparison is skipped silently (`"lower" in then`), but the committed file has all 619 with all three. Just under 250 m, and an area change under 2% and 0.5 km²: silent by design |
| 14 Offshore farms | Walney, Rampion, Whitelee | see part 1; two farms 2 km apart merging: unconfirmed |
| 15 Over a symbol | named; INCOMPLETE on sheet, square and web | the sheet and square use `issues.incomplete`; the viewer reads `c.incomplete` from `tiles.py`, which calls the same rule. No effect in the code has an alarm word in lower case (grep). Seven effects have none: finding 4 |
| 16, 17 Tiles, no limit | no top: BOSCOMBE DOWN; no base: SOLENT CTA 1 | `b_nolimits` builds with both named; the placer did not fail (A4 at Boscombe, by `farm4.py`); tiles not built from it |
| 18 Item count | one item flagged at two places | still "(2 items)": finding 5 |
| 19 ENR pages | mixed cycles | stops (`dates3`: "differs: nats_aip_html ENR 5.5") |
| 20 Outside the box | one MATZ; every item | `m_20w` warns; `o_swap`, `v_swap`, `a_ns` stop |
| 21 `check_pdf` | a label cut by the frame; a short text that is another label's | cut label found (2 on Solent, 4 lines on Farnborough). Whole-line matching: `find()` takes spans equal to the line, else whole-word containment within 3 mm of the label's box; the nearest equal span is used and outside the box is reported |
| 22 Square's box | 27 and 150 warnings | 27 of 27 on 4 pages, 150 of 150 on 4 pages; page 1 holds the INCOMPLETE line and "CONTINUED ON PAGE 2" |
| 23 Summarised | merged line reaches every sheet its items concern; web reads `warnings` | the merged line's place is the union of its items' (None if any has none, which concerns every sheet); sheets, squares and the web read `warnings` (`chart_sheet.warnings_found`), `report.md` lists every item from `warnings_items` |

## 3. What did the fixes break?

`prep/cmp_out.txt`, `textdiff.txt`, `checkpdf_*.txt`, `audit_*.txt`, word counts from `pdftotext -raw`
(the multiset of words lost and gained, which does not depend on where a label moved).

- **Solent sheet**: 33 words only at `task-b-3`, 42 only at the tag. Words lost on the map are
  ground names near the edges (Bramdean, Brook, Milford, Medina, Rookley, Yar, Head, Hill, River,
  Christchurch Bay, M3) because the map is a little shorter again (the new INCOMPLETE line); the old
  "FARNBOROUGH CTA E" warning text is gone with its reworded replacement ("printed over the sheet's
  keep-clear area and the site symbol of GLIDDEN FARM MICROLIGHT SITE … MAY BE HIDDEN"). Gained:
  obstacle figures "1298" and "(751)", the "550 /2.6 cut by the frame" warning and the INCOMPLETE
  line. Nothing airspace, obstacle or site is lost without a warning.
- **Farnborough test sheet**: map 159.4 mm high (was 162.5). Lost words: 3 "over a symbol" warnings
  (now reworded and named), road numbers, place names (Rushmoor, Deepcut, Hazeley), one repeat of an
  LTMA name (at the bottom edge: b3 `LTMA` (252,153); the other LTMA names stay at (138,103) and
  (157,52)) and one "2500'+". `labels/audit.py`: 0 dropped label line, 0 dropped label point at both
  tags (Farnborough 1 'M3' dropped road at both). `check_pdf`: 245 labels, 4 lines outside their
  box ('470 (441)', '695 (604)', each both lines "not printed"), both warned in the sheet.
- **Squares** (iow_west, bristol): 0 words differ, 24,771 pixels in the notes box only (wrapping,
  fix 22). The other six squares were not redrawn.
- **Tiles** (Solent): 93 of 392 differ (zoom 12: 40, 11: 26, 10: 15, 9: 8, 8: 4), `wind_farm` 409 to
  399 rows. `airmap-info.json`: `incomplete: false`, 0 warnings, 2 others, at both tags. I did not
  look at an image; the difference is by count only.
- **gpkg**: every layer has the same feature count except `wind_farm` (409 to 399).
- **Tests**: 367 passed (`pytest_b4.txt`).

## 4. Claims

Checked against the code and the outputs. The nine untrue claims of run 3 are **all fixed**:
FL in feet (HOW_IT_WORKS table now says a base or a top under 500 ft; code `MIN_TOP_FT` and the
base rule agree); "HANG GLIDER SITE" (now says it matches one pattern); over a symbol (names the
symbol, MAY BE HIDDEN, INCOMPLETE); unknown site cable altitude (with a winch marker, else MAY BE
MISSING); "a changed shape warns" (area, bounds, limits, uuid or name; "what it does not see"
stated); `o_lit`, "two unnamed regions" and the HANDOVER "placer on" wording are no longer there;
`deploy/README.md` says three runs, which is true until this one.

True as checked: PLAN 7.5 "Safety fixes 3" results for `a_atzmove` 4, 194, 26; `a_ctrshift` 3,
193; `a_arcpair_newuuid` 5; `a_arcnorm_newuuid` 40; `a_allnewuuid` 3; `a_base55` 3; `b_nolimits` 4;
`m_flip1` and `m_20w` 3; `v_flip1`, `v_flip_in` 3; `v_flipall` 366; `o_metres200` 51 (49 named, 5
such over 328 ft in metres; my `o_tallm` is those 5); `o_lityes`, `o_littrue` 5; `s_wordings` 2;
`s_microwinch` 4; 367 tests; HOW_IT_WORKS section 4's stops and INCOMPLETE rule (the words are
`ALARMS` and `\bWRONG\b`); the Solent and Farnborough sheet results.

Untrue or stale:

- HANDOVER "Where we are": "the third, shorter task B run over those fixes is still to do (to do 1)"
  is a leftover; run 3 is done and this is run 4.
- HANDOVER "Where we are" and to do 5: "the eight review squares … and the Solent tiles were
  redrawn on 2026-12-07 with the code of `task-b-3`": six squares date from 2026-12-08 01:41
  (`ls -l build/chart`), two (iow_west, bristol), the Solent sheet, the Farnborough sheet and the
  Solent tiles were redrawn by stage A at the tag on 2026-12-08 20:4x. "`build/aero/` … current with
  the code" is now true for a different reason (stage A rebuilt it).
- HOW_IT_WORKS section 4 does not mention the VRP and MATZ position checks, their thresholds (5 km,
  60 km, 100 m) or that a VRP not in `reference/vrp_positions.json` is checked only against its
  aerodrome. It also does not say a missing `vrp_positions.json` is silent. Omissions, not untruths.
- HOW_IT_WORKS: "INCOMPLETE SHEET … is said when any effect says …, in capitals": true; the table
  rows for a height over its elevation, an unknown area and a missing cable altitude read as if
  they were alarms (they are "warned" but do not make the sheet INCOMPLETE): finding 4.
- `deploy/README.md` "run three times": true now; it will be four after this run.

## Looked at and found sound

- Undamaged data: 2 warnings, 194, 26 at both tags; 367 tests.
- Fixes 1 and 2 (claims; one INCOMPLETE rule), fix 9 (missing areas record stops; `noareas.txt`),
  fixes 10 to 13 on `a_lim`, `a_remove`, `a_rename`, `a_dup`, `a_atzmove`, `a_ctrshift`,
  `a_arcpair_newuuid`, `a_arcnorm_newuuid`, `a_allnewuuid`, `a_base55`, `b_nolimits`.
- Fix 3 and 4 on every sign flip of run 3 (`m_flip1`, `v_flip1`, `v_flip_in`, `v_flipall`).
- Fix 5 on `o_metres200` (49 of 50) and all whole-source stops; fix 6 on the Solent and Farnborough
  sheets (warned, not silent); fixes 7 and 8 by `sitelab` on eight site wordings; fix 14 at Walney,
  Rampion and Whitelee; fix 15 (named symbols); fixes 16 to 23 as in part 2.
- The sheets and squares: no airspace, obstacle or site label is lost without a warning (`audit`
  0 dropped; the `check_pdf` outside-box labels are all warned).

## Not attempted

An unknown site with no winch marker built end to end; Channel Islands, Manx and Irish VRPs alone;
a record file from an older version; a tile set or full sheet from `b_nolimits`; the six other
review squares; two farms 2 km apart (unconfirmed list). I opened no image and spawned no
subagents. About 60 tool calls.
