# Task B, third run: findings (2026-12-07)

Reviewed: the tag `task-b-3` (92da05e, made at the start of this run on HEAD), for safety only, as
[TASK_B_RUN3.md](TASK_B_RUN3.md) asks. `git log task-b-2..task-b-3` holds the 13 fixes (fixes
10 to 13 in one commit), the run-2 findings, the fix plan and three documentation commits; no
code changed after the last fix commit (66c25e7). Nothing was fixed.

New damaged copies and scripts are in `build/scratch/review3/` (gitignored). `dmg3.py MODE SRC
DST` makes a copy (modes are listed in the file); `run3.sh` and `rerun_all.sh` run the new and the
old copies through `build/scratch/review2/fullbuild.py` (results in `run3.txt`, `rerun.txt`);
`clip3.py N sheet|<square>` lays out a real sheet or review square with N warnings and reads every
page; `farm3.py LAT LON` counts obstacle figures and placer warnings on an A4 sheet; `sitelab.py
OUT NAME…` prints what the placer would print for a site; `dates3.py` tries the date stop;
`cmpsheet.py` and `cmptiles.py` compare outputs. Run them as in run 2, e.g.
`bin/airmap --sh 'PYTHONPATH=/work:/work/build/scratch/review2:$PYTHONPATH QT_QPA_PLATFORM=offscreen python3 build/scratch/review3/<script> ...'`.
The `task-b-2` outputs used in part 3 were drawn in a worktree at that tag
(`/home/mat/dev/airmap2-b2`, data hard-linked; remove with `git worktree remove`) and copied to
`build/scratch/review3/b2_*`.

The undamaged 2026-11-26 data gives exactly 2 warnings (RAASAY, CAPE WRATH), 194 CAS regions and
26 hidden ATZs through `fullbuild.py`. No new check raises a false alarm on it. 296 tests pass.

**Verdict: serious findings remain (1 to 5). By the rule in HANDOVER, the web map is not
announced.** Findings 1, 2 and 4 need a damaged or unusual source; finding 3 is on the current
Solent sheet now.

## Findings, most serious first

### 1. A MATZ or VRP whose longitude sign is wrong is drawn far away, with no warning

Fix 6 checks positions against the box 16 W to 8 E, 48 to 63 N. A west longitude read as east
stays inside the box for almost all of England, so nothing fires, and nothing compares a MATZ
centre with its aerodrome.

- `dmg3.py m_flip1` (ENR 2.2: Odiham's centre `0005634.11W` written `E`): the whole Odiham MATZ,
  core and stubs, is drawn at 0.94 E 51.23 N (near Maidstone) and is gone from Hampshire. Build: 2
  warnings, 194 regions, 26 hidden ATZs, the same as undamaged.
- `dmg3.py v_flip_in` (A31 TONGHAM ROUNDABOUT, a Farnborough VRP, read as 0°44'32"E): drawn in
  Kent. No warning.
- `dmg3.py v_flip1` (BEAULIEU (DISUSED AD) read as 1°30'E): drawn in the Channel off Boulogne
  (`gb.in_gb` keeps it). No warning, not even a count line.
- `dmg3.py v_flipall` (every VRP `W` read `E`): built; one source-wide count line "VRPs: 404,
  checked 368" (the Irish, Manx and Channel Island VRPs move into GB). Every western VRP is
  drawn in the wrong place.

Reproduce: `python3 build/scratch/review3/dmg3.py m_flip1 data/cache/nats/aip_html/2026-11-26-AIRAC/EG-ENR-2.2-en-GB.html m_flip1.html`, then
`fullbuild.py OUT enr22=m_flip1.html`, and read the `matz` layer of `OUT/aero.gpkg`.

The aerodrome of each MATZ is in the build (from the AIP), so a MATZ centre more than a few km
from it could be flagged; likewise a VRP far from its "Associated Aerodrome".

### 2. Obstacle heights in metres in under 1% of the file pass with no warning

Fix 4 stops the build when more than 1% of obstacles are under 300 ft above ground. Below that
share nothing is said, and there is no check for each obstacle, although the dataset's floor is
328 ft and no real obstacle is under it.

- `dmg3.py metres200` (every 200th obstacle, 50 in all, elevation and height in metres under a FT
  unit): **built, no warning beyond the usual two.** Each of the 50 prints at 30% of its height:
  a 351 ft line at 977 ft elevation prints "298 (107)".
- `metres20` (5%) and `metres2` (50%): BUILD STOPPED with the "heights in metres" message. Stopping
  the whole build for a whole-source fault is safe; only the small share is silent.

Reproduce: `dmg3.py metres200 <obstacles XML> o_metres200.xml`; `fullbuild.py OUT obs=o_metres200.xml`.

### 3. A site whose ring is on the sheet but whose centre is just off it prints no cable altitude: on the current Solent sheet

The placer labels a site, obstacle or aerodrome only when its point is on the page
(`page.on_page`). A hang-glider or glider site's 1 NM ring (7.4 mm) can be partly on the map
while its centre is off it. Then the ring shows and its symbol, elevation and cable altitude do
not, and nothing is warned.

The current `build/sheet/solent.pdf` (drawn from the tag; redrawn here, pixel for pixel the same)
has this at Limerstone Down: the map is now 171.7 mm high, 6.2 mm less than at `task-b-2`,
because the sheet has a new warning (finding 8). Limerstone Down's centre is 2.8 mm below the
bottom edge; the top 4.5 mm of its ring is on the map with no symbol and no "550 /2.6". At
`task-b-2` the site was 0.3 mm inside and labelled. See
`build/scratch/review3/crop_limerstone_b3.png` against `crop_limerstone_b2.png`. Isle of
Wight/Sandown's name went the same way (its symbol is off the map too).

This was possible before the fixes; the fixes made it happen here, because a sheet's map height
now changes with its warnings.

### 4. Cable altitudes that are not printed, or warned wrongly

`kinds.site_labels` prints figures only for glider, hang-glider, unknown and aerodrome-mark
sites. `sitelab.py` on builds from damaged ENR 5.5 pages:

| Copy (`dmg3.py`) | Site | Build | Printed | Warning |
|---|---|---|---|---|
| `s_microwinch` | EAST FORTUNE MICROLIGHT SITE (W) | `winch_label` "/2.2" | **nothing** | **none** |
| `s_microwinch` | COLEMORE COMMON MICROLIGHT SITE (W) | "/?" | nothing | "drawn with the cable altitude as '/?'" (it is not drawn) |
| `s_microwinch` | NETHERAVON PARACHUTE SITE (W) | "/?" | nothing | the same |
| `s_wordings` | LIMERSTONE DOWN HANG-GLIDING SITE | unknown, no winch | name only (was "550 /2.6") | "drawn as an unknown site" |
| `s_wordings` | DEVILS DYKE PARAGLIDING SITE | unknown, no winch | name only (was "666 /2.7") | "drawn as an unknown site" |
| `s_wordings` | LASHAM GLIDING CLUB (W AND T) | unknown, winch | "LASHAM GLIDING CLUB /3.7" | "drawn as an unknown site" |
| `s_unkwinch` | BOGNOR REGIS GLIDING SITE (W), no elevation | "/?" | "BOGNOR REGIS GLIDING SITE /?" | "/?" warned |

Fix 5's pattern accepts HANG GLIDER, HANG-GLIDER and PARAGLIDER, not HANG-GLIDING or PARAGLIDING.
A hang-glider site is always a winch site with a cable altitude of at least elevation + 2000 ft
(PLAN 2.4); as "unknown" it gets none, and the warning does not say a cable altitude is missing
(the sheet does start INCOMPLETE SHEET, from the site-count line). A winch marker on a microlight
or parachute site gives a cable altitude in the build that is never printed.

### 5. The shape check sees area only, and only for airspace it already knows

Fix 2b compares each drawn airspace's area with `reference/airspace_areas.json` by uuid. The file
is complete for the drawn rows (619; the undamaged build has no "not in the cycle" line). But:

- **Moves keep the area.** `dmg3.py atzmove` (LEE-ON-SOLENT and BLACKBUSHE ATZs 2 km east) and
  `ctrshift` (SOUTHAMPTON CTR 300 m north): built, no warning (194 and 193 regions). The file
  holds each airspace's `bbox`, which is not compared.
- **New uuids are not checked.** `dmg3.py arcpair_newuuid` (one arc reversed in LEE-ON-SOLENT ATZ
  and one in SOLENT CTA 2, both with new uuids; the arc count is unchanged): LEE-ON-SOLENT ATZ
  shrinks from 39.8 to 3.3 km² and the only sign is "2 airspaces not in the cycle checked on
  2026-11-26", effect "drawn; compare with the AIP": it names neither airspace, has no place,
  and does not make the sheet INCOMPLETE. (SOLENT CTA 2 is still warned, by its repair.) The same
  copy with the old uuids (`arcpair`) warns for both: the area check works where it applies.
- **A format change that also reissues uuids** (`arcnorm_newuuid`, run 2's arcnorm plus new
  uuids): 12 warnings. The 35 reshaped airspaces are reported by "619 airspaces not in the
  cycle checked" and the arc count "41, checked 33 … an item MAY BE MISSING" (INCOMPLETE SHEET on
  every sheet); only the 8 repaired rings are named. SOLENT CTA 1 (19 to 670 km²) and 26 others
  are unnamed. `allnewuuid` (uuids reissued, nothing else): one line, not INCOMPLETE.
- A missing or unreadable `airspace_areas.json` gives one line, "no record of the airspace areas
  checked", effect "drawn; compare with the AIP", not INCOMPLETE (by reading `build.airspace_layer`).

The AIXM identifiers carry a feature lifetime from 2018, so they are probably stable from cycle
to cycle; that has not been checked against a second cycle.

### 6. A base in feet that should be a flight level is printed with no warning

`dmg3.py base55` (PORTSMOUTH CTA 6: base `55 FL STD` written `55 FT MSL`): built, no warning;
labelled "A 55'+" (was "A FL55+"); 195 regions (a new level change). Fix 3 catches a top
written this way (under 500 ft) and a unit that does not fit its reference, not a base. The
error is on the cautious side (the airspace is shown lower than it is), but the printed limit is
wrong. A CAS base above the surface and under 500 ft MSL does not occur in 2026-11-26.

### 7. Offshore wind turbines are not grouped, so each carries figures

`farm3.py 54.04 -3.52` (Walney, A4): 60 turbines are not in any farm (offshore spacing is wider
than `WIND_LINK_M`), so 72 obstacle figures, 28 overlapping, 8 placed over a symbol; **36 placer
warnings**, many identical ("'640 (640)' may be hard to read"). All are printed and warned, so
nothing is silent, but the sheet is crowded and the warning list is long. Same at `task-b-2`.
Whitelee (onshore) is as PLAN says: 692 figures to 41, 522 warnings to 2. Rampion: 2 figures, no
warnings.

### 8. "Printed over a symbol" names no symbol and does not make the sheet incomplete

Fix 8's effect is "'<label>' printed over a symbol; the symbol may be hidden". It does not say
which symbol, and it does not contain the agreed words, so a sheet with only these warnings does
not start INCOMPLETE SHEET. On the Farnborough test sheet, "FARNBOROUGH CTA D 1500'-5500'" is set
over Odiham's aerodrome outline (`crop_farn_2.png`); the warning gives only the airspace's name.
The warnings take room: the Farnborough map is now 162.5 mm high (177.9 at `task-b-2`), Solent
171.7 (finding 3). "May be hard to read" (an overlap) is likewise not incomplete.

### 9. The web tiles show the placer's red "label dropped" layer

`tiles.draw` renders every layer of `sheet.sheet_layers`, including "label dropped", which the
sheet leaves out ("a review layer, never printed"). Solent tiles: red text "…3500'+ (cas_edge,
no position)" at zoom 12 (tile 12/2039/2725), "…no room" elsewhere (`build/scratch/review3/tiles_cmp.png`,
`task-b-2` left, `task-b-3` right). Same at `task-b-2`. It shows a name that was not placed, in
red, beside text the reader cannot interpret.

### 10. Minor

- A danger, restricted or prohibited area with no top (`dmg3.py nolimits`, BOSCOMBE DOWN):
  the build gives no warning (`limits_problem` ignores a missing limit; only CAS is checked for
  one), and the placer stops with a TypeError in `kinds.prd_text` on every sheet, square or tile
  set that reaches it. Nothing is printed wrong, but one bad record stops every sheet nearby, and
  the build said nothing.
- `Issues.add` counts places, not items: one airspace with two problems at different places is
  "SOLENT CTA 2 (2 items)" and "BIRMINGHAM CTA 8 (2 items)" (run3 `arcpair`, rerun `a_arcnorm`).
- Fix 11's check of the ENR pages is a substring test: a build whose ENR 2.2 is of the new cycle
  and ENR 5.5 of the old passes (`dates3.py`). `fetch` stops if a page fails, so this needs a hand
  edit. Every other case stops: manifest a cycle newer or older, newer obstacles or aerodrome
  list only, no `report.json`, a report from before fix 11, a newer file read than the manifest
  names, a report without an obstacles entry.
- One MATZ outside the box stops the whole build (1 in about 40 is over 1%), by reading; that is
  safe but contrary to "warn for an item".
- `check_pdf` matches a point label's line to any span that contains it (`item in t`), so a
  short text such as "CTA" or "1576" can match another label's span. The build does not run it.
- The review square's warning box is wrapped at 62 characters by the code, but QGIS wraps the
  6 pt bold text again at about 55; at the fullest box tried (27 warnings) everything was still
  printed (`clip3.py 27 iow_west`).
- Lighting flags in lower case (`lityes`, `littrue`): every obstacle drawn lit, 10,018 warnings,
  one per obstacle, as the organiser chose. A sheet then carries pages of identical lines.

## 1. Are the second run's findings closed?

| Run 2 finding | Now | What is left |
|---|---|---|
| 1 Arc directions, silent repairs | **Partly closed** | `a_arcnorm`: 38 warnings name the 35 airspaces, the repairs and the arc count. Moves, new uuids and uuid-reissuing format changes are not seen (finding 5) |
| 2 Every turbine labelled | **Closed** onshore | Offshore turbines not grouped (finding 7) |
| 3 QGIS drops a name silently | **Closed** | Cause fixed (Solent prints `CTA E 4500'-5500'`); `qgis_check` agrees with `audit` on both sheets and two squares (no dropped `label line`/`label point`); the new `check_pdf` finds the drop on the `task-b-2` sheet. An unplaced name is warned, not re-named inside (HANDOVER notes it) |
| 4 Swapped or misread limits | **Partly closed** | `a_limswap`, `a_ftfl`: drawn unclassified, warned, BRISTOL ATZ shown. A base FL written in feet passes (finding 6) |
| 5 Obstacle values | **Partly closed** | `o_metres`, `o_elevagl` stop; `o_lit` warned and lit. Under 1% in metres is silent (finding 2) |
| 6 Warnings lost | **Closed** | Sheet: 150 of 150 (4 pages), 400 of 400 (8 pages); 9 to 11 warnings at the foot all printed. Square: 150 of 150 (11 pages), 27 (box exactly full, no page 2) all printed with the notes |
| 7 AIRAC date | **Closed** | Except the mixed ENR pages (finding 10) |
| 8 Web warnings | **Closed** | `airmap-info.json` has `incomplete`, `others`, the placer's problems; status line and open panel by reading `index.html`. An info file from before fix 12 shows its old list (with its own "INCOMPLETE MAP" line) and no status flag. The bare address is gone from the viewer; TileJSON and tiles still carry no notices (organiser's choice). Finding 9 |
| 9 Site cable altitude | **Partly closed** | (W) on an unknown site prints it; HANG GLIDER is a hang-glider site. Other wordings and microlight or parachute winches (finding 4) |
| 10 Relaxed tier 1 placements | **Closed** | Whitelee 2 relaxed, 2 warned; Farnborough 3, Solent 1. Wording (finding 8) |
| 11 Map height | **Closed** | `map_mm` equals the map item: Solent 285 × 171.74, Farnborough 285 × 162.479 |
| 12 VRP positions | **Partly closed** | `v_swap` stops. Sign errors pass, for MATZ too (finding 1) |
| 13 INCOMPLETE SHEET | **Mostly closed** | One rule (`issues.incomplete`); NOT PRINTED, MAY BE MISSING and the hole say so. Not incomplete: over a symbol, unknown site, "not in the cycle checked", "no record of the airspace areas" (findings 4, 5, 8) |
| 14 Label checks | **Closed** | `check_pdf` checks `label_line`, every line, ligatures: 206 and 246 labels, 0 outside their box. Substring matching (finding 10) |
| 15 Minor | **Closed** | `chord_m` compared; missing terrain or landmarks warned; ELSE labelling rule; fifth-pass test. Item count wording (finding 10) |

### Every damaged copy of runs 1 and 2 through `fullbuild.py` (`rerun.txt`)

| Copy | Result | Warnings | Regions | Hidden ATZs |
|---|---|---|---|---|
| (undamaged) | built | 2 | 194 | 26 |
| review2/a_arcnorm | built | 38 | 191 | 28 |
| review2/a_ftfl | built | 3 | 193 | 25 |
| review2/a_limswap | built | 3 | 193 | 26 |
| review2/o_elevagl | **stopped**: median height 846 ft | | | |
| review2/o_lit | built | 1787 | 194 | 26 |
| review2/o_metres | **stopped**: 10000 of 10015 under 300 ft | | | |
| review2/s_hang | built | 2 | 194 | 26 |
| review2/v_swap | **stopped**: 404 of 404 VRPs outside | | | |
| review/a1 | built | 3 | 193 | 24 |
| review/a2 | built | 3 | 191 | 26 |
| review/a3 | built | 3 | 192 | 25 |
| review/a4 | built | 3 | 192 | 25 |
| review/a5 | built | 4 | 192 | 25 |
| review/a_nm | built | 343 | 108 | 0 |
| review/a_ns | **stopped**: 0 CAS | | | |
| review/c1 … c5 | built | 2 each | 194 | 26 |
| review/o_nil | built | 4 | 194 | 26 |
| review/o_ns | **stopped**: 0 obstacles | | | |
| review/o_swap | **stopped**: 10015 of 10015 outside | | | |
| review/s1 | built | 3 | 194 | 26 |
| review/s2 | built | 2 | 194 | 26 |
| review/s3 | built | 4 | 194 | 26 |

Each is what PLAN 7.5 recorded. Fewer hidden ATZs (a1, a3, a4, a5, a_ftfl) is the cautious
direction: the damaged CAS no longer hides them. a_arcnorm's two extra hidden ATZs come from
airspace that is itself warned.

## 2. Can each fix be got round? (`run3.txt`)

| Copy (`dmg3.py`) | Result |
|---|---|
| `arcpair` (one long arc made short, one short made long) | 4 warnings: LEE-ON-SOLENT ATZ 39.8 to 3.3 km², SOLENT CTA 2 repaired and area changed. Caught by area, not by the arc count |
| `arcpair_newuuid` | Only "2 airspaces not in the cycle checked" (finding 5) |
| `arcnorm_newuuid`, `allnewuuid` | Finding 5 |
| `atzmove`, `ctrshift` | No warning (finding 5) |
| `vertex` (SOLENT CTA 1 vertex 1 km) | Warned: 18.8 to 21.9 km² |
| `base55` | No warning (finding 6) |
| `agltop` (SOLENT CTA 1 top "550 FT SFC") | Warned: base above top, AGL in label |
| `b_nolimits` (BOSCOMBE DOWN, danger area D120, no top; SOLENT CTA 1 no base) | 3 warnings: SOLENT CTA 1 unclassified "? SOLENT CTA 1 -5500", warned. BOSCOMBE DOWN: drawn, **no warning**; the placer then raises a TypeError (`kinds.prd_text`, `None / 1000`) on any sheet, square or tile set that reaches it (finding 10) |
| `metres200` / `metres20` / `metres2` | Silent / stopped / stopped (finding 2) |
| `lityes`, `littrue` | All lit, warned per obstacle |
| `groupex` (80 obstacles, elevation and height exchanged) | 80 item warnings, drawn as published; under 1%, so no stop |
| `s_wordings`, `s_microwinch`, `s_unkwinch` | Finding 4 |
| `m_flip1`, `v_flip1`, `v_flip_in`, `v_flipall` | Finding 1 |

Values just inside each limit rule (top 500 ft, FL660, a base one foot under its top) pass by
construction; each is printed as given, so the reader sees the limit. Offshore obstacles near sea
level raise no warning (the invariant holds; the 5 real ones are within 50 ft).

Fix 7: the agreed words are used by every new effect except fix 8's and the two area-file lines
(finding 8, 5). Fixes 9 and 10: see the table in part 1. A turned name and a name beside its zone
with an arrow are `label point` features and were checked by `audit`, `qgis_check` and `check_pdf`
on the Farnborough sheet (all placed, inside their boxes). Curved names allow overlap at no cost
(`draw.style_lines`), so rendering only the placer's layers, as `qgis_check` does, cannot miss a
drop caused by other labels.

Fix 11: `dates3.py` (finding 10). `tiles.make` calls the same `sheet.data_dates` first.

Fix 12: Solent `airmap-info.json` has `incomplete: false`, `others` and no warnings (none concern
the area). A tile set with placer problems was not built; by reading, `tiles.draw` returns them
and `notices` adds them before writing.

## 3. What did the fixes break?

Drawn at both tags with the same data: Solent and Farnborough sheets (`resheet3.py`), the iow_west
and bristol squares, the Solent tiles (`--skip-build`).

- **Solent sheet**: a new warning (Farnborough CTA name over a symbol, finding 8); the map is 6.2 mm
  shorter, so names and figures within about 3 mm of the top and bottom edges are gone, including
  Limerstone Down's (finding 3); `CTA E 4500'-5500'` is now printed. Nothing else.
- **Farnborough sheet**: three new warnings, the map 15.4 mm shorter, figures near the edges gone
  with it (e.g. 448 (341), 695 (604) at the top). Two boundary names are now dropped by the
  placer (`D 2500'-3500'`, `D SFC-2500'`, from the stricter bend test); both airspaces are named
  elsewhere on the sheet (FARNBOROUGH CTA inside, LONDON CTR along another edge).
- **iow_west square**: one line of notes wraps differently. **bristol**: the wind-farm turbine
  figures and their four "may be hard to read" warnings are gone (fix 1).
- **Tiles**: 46 of 392 tiles differ: wind-farm figures removed (fix 1; the farm's top keeps its
  figures), boundary names placed in other places, and the "label dropped" text in new places
  (finding 9). `airmap-info.json` gains `incomplete` and `others`.
- `audit`: no dropped `label line` or `label point` on either sheet or square; `check_pdf`: 206
  (Solent) and 246 (Farnborough) labels, 0 outside their box, no ligature names unmatched.
- Tests: **296 pass**.

## 4. Claims that are untrue

- HOW_IT_WORKS 4, table: "Limits that make no sense (… FL written in feet …)": only a top, or a
  unit that does not fit its reference; a base FL written in feet passes (finding 6).
- HOW_IT_WORKS 4, table: "A site name matching two kinds (e.g. "HANG GLIDER SITE" is a
  hang-glider site, not a glider site) | Drawn as the first kind, warned": "HANG GLIDER SITE" no
  longer matches two kinds and is not warned (PLAN 7.5 says so correctly).
- HOW_IT_WORKS 4, table: "a figure printed over a symbol or cut by the frame are each a sheet
  warning ("NOT PRINTED")": over a symbol says "the symbol may be hidden", not NOT PRINTED, and is
  not incomplete (finding 8).
- HOW_IT_WORKS 4, table: an unknown site is drawn "with its cable altitude when it has one": only
  when its name carries a winch marker; a hang-glider site under another wording loses it
  (finding 4).
- HOW_IT_WORKS 4 and PLAN 5.6: "A changed shape warns": only an area change, and only for an
  airspace whose uuid is in the file (finding 5).
- PLAN 7.5, Safety fixes 2, item 4: "`o_lit.xml`: … every obstacle lit": only the obstacles whose
  flag was changed to `Y` (the lit ones) are lit; the `NO` ones are unlit, correctly.
- PLAN 7.5, Safety fixes, item 8: "The Farnborough test sheet has two [unnamed regions], now
  warned": it has none now.
- HANDOVER: "the review squares in `build/chart/` were redrawn with the placer on 2026-12-06" and
  (to do 5) "Not rebuilt after round 14: the eight review squares and the web tiles": both were
  redrawn on 2026-12-07 at 19:37 and 19:38 with the tag's code.
- `deploy/README.md`: "The safety review … found faults, which are fixed (PLAN 7.5); it has not
  been run again since the fixes": it has been run twice since; the second found faults that the
  second plan fixed, and this run finds more.

True as checked: PLAN 7.5 Safety fixes 2 items 1 to 3, 5 to 13 and the re-run paragraph; PLAN 5.6
"Warn or stop" otherwise; HOW_IT_WORKS 4 on pages, the INCOMPLETE rule, stops and the date check;
HANDOVER's 296 tests and organiser questions; `deploy/README.md` on the tile address.

## Looked at and found sound

- The invariant on the undamaged data: 2 warnings, 194 regions, 26 hidden ATZs; no new check
  fires on it.
- Fix 1 onshore; fix 2a and 2b where the uuid is known (`arcpair`, `vertex`, `a_arcnorm`); fix 2c
  warn-only; fix 3 for swaps, tops, mismatched references and AGL tops; fix 4's whole-source stops
  and item warnings; fix 5 for (W) markers on unknown sites; fix 6 for swaps; fix 7 pages on the
  sheet and the square, and the one INCOMPLETE rule; fix 8; fix 9; fix 10a's cause and 10b's
  agreement with `audit`; 10c on the run-2 sheet; fix 11 in every case but the mixed pages; fix 12
  by reading and on the Solent data; fix 13.
- A fresh draw of the Solent sheet at the tag is identical, pixel for pixel, to `build/sheet/solent.pdf`.
